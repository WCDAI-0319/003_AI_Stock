import importlib
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))


class ContractTests(unittest.TestCase):
    @staticmethod
    def panel(rows=5, columns=2):
        return {'dates': np.array(['2020-01-%02d' % (2+i) for i in range(rows)]),
                'codes': np.array(['S%02d' % i for i in range(columns)]),
                **{key: np.ones((rows, columns)) * value for key, value in
                   [('open', 10.), ('high', 10.1), ('low', 9.9),
                    ('close', 10.), ('volume', 10000.), ('actions', 1.)]}}

    def module(self):
        try:
            return importlib.import_module('engine')
        except ModuleNotFoundError:
            self.fail('Shared causal portfolio engine has not been implemented')

    def test_buy_quantity_reserved_from_previous_cash_not_today_open(self):
        e = self.module()
        orders = e.plan_orders(np.zeros(2), np.array([10., 20.]), 1000.,
                               np.array([.5, .5]), .001, max_orders=15)
        self.assertLessEqual(sum(o['reserved_cash'] for o in orders), 1000. + 1e-8)
        self.assertAlmostEqual(orders[0]['quantity'], 500 / 10)
        self.assertEqual(orders[0]['limit_price'], 11.)

    def test_fifteen_orders_does_not_limit_holdings(self):
        e = self.module()
        orders = e.plan_orders(np.ones(25), np.ones(25) * 10, 10000.,
                               np.ones(25) / 25, .001, max_orders=15)
        self.assertEqual(len(orders), 15)

    def test_missing_quote_and_locked_limit_cannot_fill(self):
        e = self.module()
        order = {'side': 'BUY', 'limit_price': 11., 'quantity': 2.}
        self.assertIsNone(e.fill_price(order, np.nan, np.nan, np.nan, 100))
        self.assertIsNone(e.fill_price(order, 11., 11., 11., 100))
        self.assertEqual(e.fill_price(order, 10., 10.5, 9.5, 100), 10.)
        self.assertEqual(e.fill_price(order, 11.2, 11.5, 10.8, 100), 11.)

    def test_fee_and_cash_reconcile(self):
        e = self.module()
        qty, cash, fee = e.settle(5., 1000., 'BUY', 3., 10., .001)
        self.assertAlmostEqual(qty, 8.)
        self.assertAlmostEqual(cash, 969.97)
        self.assertAlmostEqual(fee, .03)
        qty, cash, fee = e.settle(qty, cash, 'SELL', 4., 11., .001)
        self.assertAlmostEqual(qty, 4.)
        self.assertAlmostEqual(cash, 1013.926)

    def test_daily_metrics_include_initial_capital_drawdown(self):
        e = self.module()
        result = e.performance(['2020-01-02', '2020-01-03', '2020-01-06'],
                               np.array([900., 800., 1000.]), 1000.)
        self.assertAlmostEqual(result['max_drawdown'], -.2)
        self.assertAlmostEqual(result['asset_multiple'], 1.)

    def test_portfolio_has_no_today_signal_access(self):
        e = self.module()
        p = {'dates': np.array(['2020-01-02','2020-01-03','2020-01-06']),
             'codes': np.array(['1101', '1102']),
             'open': np.ones((3,2))*10, 'high': np.ones((3,2))*10.1,
             'low': np.ones((3,2))*9.9, 'close': np.ones((3,2))*10,
             'volume': np.ones((3,2))*10000, 'actions': np.ones((3,2))}
        targets = np.array([[.5,.5], [0.,1.], [1.,0.]])
        r = e.simulate(p, targets, .001, start=0, stop=3, detailed=True)
        changed = targets.copy(); changed[2] = [0.,0.]
        r2 = e.simulate(p, changed, .001, start=0, stop=3, detailed=True)
        self.assertEqual(r['orders'], r2['orders'])
        self.assertTrue(all(o['signal_date'] < o['date'] for o in r['orders']))
        self.assertGreaterEqual(min(r['cash']), -1e-7)

    def test_today_quotes_never_change_fixed_orders(self):
        e = self.module(); p = self.panel(3)
        targets = np.ones((3, 2)) * .5
        r = e.simulate(p, targets, .001, stop=2, detailed=True)
        for key in ['open', 'high', 'low', 'close']:
            p[key][1] *= 1.05
        changed = e.simulate(p, targets, .001, stop=2, detailed=True)
        fields = ['date', 'signal_date', 'code', 'side', 'quantity',
                  'limit_price', 'reserved_cash']
        self.assertEqual([{k:o[k] for k in fields} for o in r['orders']],
                         [{k:o[k] for k in fields} for o in changed['orders']])

    def test_sell_cash_does_not_fund_same_day_buy(self):
        e = self.module()
        orders = e.plan_orders(np.array([100., 0.]), np.array([10., 10.]),
                               0., np.array([0., 1.]), .001)
        self.assertEqual([o['side'] for o in orders], ['SELL'])
        with self.assertRaises(ValueError):
            e.settle(0., 10., 'BUY', 2., 10., .001)
        with self.assertRaises(ValueError):
            e.settle(1., 10., 'SELL', 2., 10., .001)

    def test_action_is_neutral_and_rejects_stale_order(self):
        e = self.module(); p = self.panel(3, 1)
        p['actions'][1, 0] = 2.
        for key in ['open', 'high', 'low', 'close']:
            p[key][1:] /= 2.
        state = {'qty': np.array([100.]), 'cash': 0., 'marks': np.array([10.])}
        r = e.simulate(p, np.zeros((3, 1)), .001, start=1, stop=2,
                       state=state, detailed=True)
        self.assertAlmostEqual(r['nav'][0], 1000.)
        self.assertEqual(r['orders'][0]['status'], 'STALE_ACTION')
        self.assertEqual(r['state']['qty'][0], 200.)
        self.assertAlmostEqual(sum(r['stock_contribution'].values()), 0.)

    def test_missing_marks_ffill_but_missing_quote_does_not_execute(self):
        e = self.module(); p = self.panel(3, 1)
        for key in ['open', 'high', 'low', 'close']:
            p[key][1, 0] = np.nan
        state = {'qty': np.array([100.]), 'cash': 0., 'marks': np.array([10.])}
        r = e.simulate(p, np.zeros((3, 1)), .001, start=1, stop=2,
                       state=state, detailed=True)
        self.assertEqual(r['nav'][0], 1000.)
        self.assertEqual(r['fills'], [])
        self.assertEqual(r['state']['qty'][0], 100.)

    def test_holding_count_can_exceed_daily_order_cap(self):
        e = self.module(); p = self.panel(5, 25)
        r = e.simulate(p, np.ones((5,25)) / 25, .001, detailed=True)
        self.assertLessEqual(max(r['order_count']), 15)
        self.assertGreater(max(r['count']), 15)
        self.assertGreaterEqual(min(r['cash']), -1e-7)

    def test_zero_volume_and_incomplete_close_cannot_execute(self):
        e = self.module(); p = self.panel(3)
        p['volume'][1, 0] = 0.
        p['close'][1, 1] = np.nan
        r = e.simulate(p, np.ones((3,2)) * .5, .001, stop=2, detailed=True)
        self.assertEqual(r['fills'], [])
        self.assertEqual(r['cash'][-1], 1_000_000.)

    def test_reset_uses_own_capital_and_action_cannot_change_plan(self):
        e = self.module(); p = self.panel(3, 1)
        target = np.ones((3,1))
        baseline = e.simulate(p, target, .001, start=1, stop=2, detailed=True)
        p['actions'][1, 0] = 2.
        event = e.simulate(p, target, .001, start=1, stop=2, detailed=True)
        self.assertEqual(baseline['initial_nav'], 1_000_000.)
        for key in ['quantity', 'limit_price', 'reserved_cash']:
            self.assertEqual(baseline['orders'][0][key], event['orders'][0][key])
        self.assertEqual(event['fills'], [])

    def test_flat_interior_price_is_not_a_limit_lock(self):
        e = self.module()
        order = {'side': 'SELL', 'limit_price': 9., 'lower_limit': 9.,
                 'upper_limit': 11., 'quantity': 2.}
        self.assertEqual(e.fill_price(order, 10., 10., 10., 100), 10.)
        self.assertIsNone(e.fill_price(order, 11., 11., 11., 100))

    def test_continuation_and_attribution_reconcile(self):
        e = self.module(); p = self.panel(5)
        for key in ['open', 'high', 'low', 'close']:
            p[key] *= np.array([1., 1.02, 1.01, 1.03, 1.04])[:, None]
        targets = np.array([[.5,.5], [1.,0.], [0.,1.], [.5,.5], [0.,0.]])
        whole = e.simulate(p, targets, .001, detailed=True)
        first = e.simulate(p, targets, .001, stop=3, detailed=True)
        last = e.simulate(p, targets, .001, start=3, state=first['state'], detailed=True)
        np.testing.assert_allclose(whole['nav'], np.r_[first['nav'], last['nav']])
        self.assertAlmostEqual(sum(whole['stock_contribution'].values()),
                               whole['nav'][-1] - 1_000_000., places=7)
        self.assertAlmostEqual(sum(last['stock_contribution'].values()),
                               last['nav'][-1] - first['nav'][-1], places=7)

    def test_performance_reports_calendar_time_recovery_and_na(self):
        e = self.module()
        r = e.performance(['2020-01-02','2020-12-31','2021-01-04'],
                          [900., 800., 1100.], 1000., initial_date='2020-01-01')
        self.assertEqual(r['recovery_days'], 369)
        self.assertFalse(r['unrecovered'])
        self.assertAlmostEqual(r['annual_returns']['2020'], -.2)
        self.assertAlmostEqual(r['annual_returns']['2021'], .375)
        self.assertAlmostEqual(r['cagr'], 1.1 ** (365.25 / 369) - 1)
        loss = e.performance(['2020-01-02'], [900.], 1000.)
        self.assertTrue(loss['unrecovered'])
        self.assertIsNone(loss['sharpe'])


if __name__ == '__main__':
    unittest.main()
