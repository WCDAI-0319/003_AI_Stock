from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from verify_buy_diagnostic import verify
class BuyDiagnosticReceipts(unittest.TestCase):
    def test_bound_orders_shadow_budgets_and_no_strategy_replay(self):
        r=verify();self.assertEqual(r['status'],'PASS');self.assertEqual(r['batch_mismatches'],0);self.assertEqual(r['new_strategy_wallets'],0);self.assertEqual(r['simulations_run'],0)
