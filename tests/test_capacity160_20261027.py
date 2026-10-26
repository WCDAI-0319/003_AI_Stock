"""Capacity bounds must not turn synthetic accounts into certified actual shares."""
import importlib.util
import math
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / 'tools/capacity160_saved_diagnostics_20261027.py'


class CapacityTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PATH.exists(), 'new saved-capacity diagnostic is not implemented')
        spec = importlib.util.spec_from_file_location('capacity160_test', PATH)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def test_nominal_cash_cannot_be_shrunk_by_a_dividend_factor(self):
        self.assertEqual(self.m.nominal_share_demand(10000, 100, 1000000), 10000)
        with self.assertRaises(ValueError):
            self.m.nominal_share_demand(5000, 100, 1000000)

    def test_buys_sells_board_odd_share_one_gross_budget(self):
        tickets = [dict(date='2026-01-02', code='0050', side='BUY', venue='BOARD', quantity=600),
                   dict(date='2026-01-02', code='0050', side='SELL', venue='ODD_INTRADAY', quantity=600)]
        result = self.m.gross_stockday(tickets)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['code'], '0050')
        self.assertEqual(result[0]['quantity'], 1200)
        self.assertAlmostEqual(self.m.volume_envelope(result[0]['quantity'], 1000, 20000000)['ratio'], 1.2)

    def test_fixed_current_capital_uses_prior_nav_not_initial_capital(self):
        result = self.m.volume_envelope(1000, 1000, 20000000, 1000000)
        self.assertEqual(result['quantity'], 50)
        self.assertEqual(result['ratio'], .05)
        self.assertEqual(result['limiting_current_capital'], 20000000)
        self.assertEqual(result['shortfall_quantity'], 0)
        self.assertEqual(self.m.volume_envelope(1000, 100, 20000000)['shortfall_quantity'], 900)

    def test_missing_zero_and_empty_tape_are_distinct(self):
        missing = self.m.volume_envelope(100, math.nan, 1000000)
        zero = self.m.volume_envelope(100, 0, 1000000)
        empty = self.m.volume_envelope(0, 100, 1000000)
        self.assertIsNone(missing['ratio'])
        self.assertIsNone(missing['limiting_current_capital'])
        infinite = self.m.volume_envelope(100, math.inf, 1000000)
        self.assertIsNone(infinite['ratio'])
        self.assertEqual(zero['shortfall_quantity'], 100)
        self.assertEqual(zero['limiting_current_capital'], 0)
        self.assertEqual(empty['ratio'], 0)
        self.assertIsNone(empty['limiting_current_capital'])

    def test_invalid_units_or_capital_fail_closed(self):
        for q, v, nav, cap in [(-1, 100, 1000, None), (1, -1, 1000, None),
                               (1, 100, 0, None), (1, 100, 1000, -1)]:
            with self.assertRaises(ValueError):
                self.m.volume_envelope(q, v, nav, cap)

    def test_exact_date_join_preserves_previous_completed_nav(self):
        rows = [dict(date='2025-12-31', nav=10), dict(date='2026-01-02', nav=30),
                dict(date='2026-01-05', nav=999)]
        prior = self.m.prior_nav_by_date(rows, 5)
        self.assertEqual(prior['2026-01-02'], 10)
        self.assertEqual(prior['2026-01-05'], 30)
        rows[-1]['nav'] = 2000
        self.assertEqual(self.m.prior_nav_by_date(rows, 5)['2026-01-02'], 10)
        with self.assertRaises(ValueError):
            self.m.prior_nav_by_date(rows + [rows[-1]], 5)

    def test_a_reference_ratio_does_not_identify_real_rights(self):
        # Cash-only and stock-only events share pre/ref=100/90.
        reference_cash = self.m.reference_price(100, cash=10, stock_rate=0)
        reference_stock = self.m.reference_price(100, cash=0, stock_rate=1/9)
        self.assertAlmostEqual(reference_cash, reference_stock)
        self.assertNotEqual(1000, 1000*(1+1/9))

    def test_zero_tape_positive_demand_counts_as_exceeded_without_infinity(self):
        zero = self.m.volume_envelope(100, 0, 1000000)
        unknown = self.m.volume_envelope(100, math.nan, 1000000)
        self.assertTrue(zero['exceeds_outer_tape'])
        counts = self.m.envelope_counts([zero, unknown])
        self.assertEqual(counts['above_full_tape'], 1)
        self.assertEqual(counts['known_volume_shortfall_quantity_sum'], 100)
        self.assertIsNone(self.m.envelope_counts([unknown])['known_volume_shortfall_quantity_sum'])

    def test_duplicate_axes_holdings_events_and_wrong_order_index_rejected(self):
        for keys in [['0050','0050'], ['2026-01-02','2026-01-02'],
                     [('2026-01-02','0050')]*2]:
            with self.assertRaises(ValueError):
                self.m.unique_index(keys, 'source')
        dates, codes = ['2026-01-02'], ['0050','2330']
        valid = [dict(date=dates[0],code='0050',index=0)]
        self.m.validate_ticket_keys(valid, dates, codes)
        for row in [dict(valid[0],index=1), dict(valid[0],index=-1),
                    dict(valid[0],date='2026-01-05')]:
            with self.assertRaises(ValueError):
                self.m.validate_ticket_keys([row], dates, codes)


if __name__ == '__main__':
    unittest.main()
