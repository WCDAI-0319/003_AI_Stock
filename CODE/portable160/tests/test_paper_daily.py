import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

PORTABLE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORTABLE))
import paper_daily


class PaperDailyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = paper_daily.build()

    def test_saved_model_and_settlement_conserve_value(self):
        item = self.payload
        self.assertEqual(len(item['fills']), 11)
        self.assertTrue(all(row['status'] == 'MODEL_FILLED' for row in item['fills']))
        self.assertEqual(item['actual_broker_fills'], 'UNKNOWN')
        cash = Decimal(item['bank_cash_twd'])
        payable = Decimal(item['trade_payable_twd'])
        self.assertEqual(cash - payable, Decimal(item['economic_cash_twd']))
        self.assertEqual(cash - payable + Decimal(item['market_value_twd']),
                         Decimal(item['nav_twd']))
        self.assertEqual(item['trade_payable_due'], '2026-11-10')
        self.assertEqual(Decimal(item['cumulative_pnl_twd']), Decimal('59628.550925'))

    def test_weekend_and_unknown_next_orders_are_not_fabricated(self):
        self.assertEqual(self.payload['date'], '2026-11-06')
        self.assertEqual(self.payload['next_session'], '2026-11-09')
        self.assertIsNone(self.payload['next_orders'])
        self.assertIsNone(self.payload['benchmark_0050_pnl_twd'])

    def test_changed_market_source_is_rejected(self):
        original = paper_daily.sha
        def tampered(path):
            if path.name == 'twse_daily.body':
                return 'changed'
            return original(path)
        with patch.object(paper_daily, 'sha', side_effect=tampered):
            with self.assertRaisesRegex(ValueError, 'quote source hash mismatch'):
                paper_daily.build()

    def test_plan_continues_frozen_account_and_controller(self):
        plan = paper_daily.include_saved_plan(paper_daily.build())
        self.assertEqual(plan['next_orders_status'], 'MODEL_PLANNED')
        self.assertEqual(len(plan['next_orders']), 4)
        self.assertTrue(all(row['status'] == 'PLANNED' for row in plan['next_orders']))
        self.assertEqual(plan['next_plan']['settlement_due_date'], '2026-11-11')
        self.assertLessEqual(Decimal(plan['next_plan']['reserved_cash_twd']),
                             Decimal(plan['next_plan']['confirmed_buying_power_twd']))

    def test_plan_rejects_unbound_model_account(self):
        bad = dict(self.payload, nav_twd='1')
        with self.assertRaisesRegex(ValueError, 'does not continue'):
            paper_daily.include_saved_plan(bad)

    def test_output_is_idempotent_and_refuses_replacement(self):
        allowed = paper_daily.ROOT / 'RESULTS/paper-daily-source-resume-20261108'
        with tempfile.TemporaryDirectory(dir=allowed) as folder:
            output = Path(folder) / 'latest.json'
            command = [sys.executable, str(PORTABLE / 'paper_daily.py'), '--output', str(output)]
            first = subprocess.run(command, capture_output=True, text=True, check=True)
            before = output.read_bytes()
            second = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertIn('CREATED', first.stdout)
            self.assertIn('UNCHANGED', second.stdout)
            self.assertEqual(before, output.read_bytes())
            output.write_text(json.dumps({'different': True}), encoding='utf-8')
            rejected = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertEqual(json.loads(output.read_text(encoding='utf-8')), {'different': True})


if __name__ == '__main__':
    unittest.main()
