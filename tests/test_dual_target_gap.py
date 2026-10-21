"""Accounting diagnostics on saved ledgers; no strategy or account execution."""
import sys
import unittest
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from dual_target_gap import stock_flows, relative_bridge, validate_cash


class GapAccountingTest(unittest.TestCase):
    def test_stock_flow_handles_roundtrip_and_split_value_without_replay(self):
        dates = ['2026-01-02', '2026-01-05', '2026-01-06']
        # Day2 has a synthetic 2:1 unit change: value is unchanged; no profit.
        holdings = pd.DataFrame([
            [dates[0], 'A', 10, 100], [dates[1], 'A', 20, 100]],
            columns=['date', 'code', 'quantity', 'value'])
        fills = pd.DataFrame([
            [dates[0], 'A', 'BUY', 90, 1],
            [dates[2], 'A', 'SELL', 110, 1],
            [dates[2], 'B', 'BUY', 10, 1],
            [dates[2], 'B', 'SELL', 12, 1]],
            columns=['date', 'code', 'side', 'notional', 'fee'])
        out = stock_flows(dates, holdings, fills)
        a = out[out.code == 'A'].set_index('date')
        self.assertEqual(a.gross_pnl.tolist(), [10, 0, 10])
        self.assertEqual(out.net_pnl.sum(), 18)
        self.assertEqual(out[out.code == 'B'].net_pnl.sum(), 0)

    def test_linked_gap_is_exact_when_cash_cost_and_compounding_interact(self):
        dates = ['2026-01-02', '2026-01-05']
        p = pd.DataFrame(dict(date=dates, nav=[109., 115.], cash=[49., 35.], fees=[1., 2.]))
        b = pd.DataFrame(dict(date=dates, nav=[119., 130.], cash=[0., 0.], fees=[1., 1.]))
        x = relative_bridge(p, b, 100.)
        self.assertAlmostEqual(x[['selection_trading', 'cash_reference', 'relative_cost']].sum().sum(), -.15)
        self.assertAlmostEqual(x.linked_gap.sum(), -.15)
        self.assertLess(x.cash_reference.sum(), 0)
        self.assertLess(x.relative_cost.sum(), 0)
        self.assertGreater(abs(x.selection_trading.sum()), 0)

    def test_bridge_requires_same_calendar_no_position_based_alignment(self):
        p = pd.DataFrame(dict(date=['2026-01-02'], nav=[100.], cash=[100.], fees=[0.]))
        b = p.copy(); b['date'] = ['2026-01-05']
        with self.assertRaisesRegex(ValueError, 'CALENDAR'):
            relative_bridge(p, b, 100.)

    def test_cash_identity_uses_receivables_less_payables(self):
        d = pd.DataFrame(dict(cash=[50.], bank_cash=[100.], receivables=[20.], payables=[70.]))
        self.assertEqual(validate_cash(d), 0)
        d.loc[0, 'cash'] = 120.
        with self.assertRaisesRegex(ValueError, 'CASH'):
            validate_cash(d)

    def test_external_dates_cannot_be_silently_dropped(self):
        h = pd.DataFrame([['2026-01-05', 'A', 2]], columns=['date', 'code', 'value'])
        f = pd.DataFrame(columns=['date', 'code', 'side', 'notional', 'fee'])
        with self.assertRaisesRegex(ValueError, 'CALENDAR'):
            stock_flows(['2026-01-02'], h, f)


if __name__ == '__main__':
    unittest.main()
