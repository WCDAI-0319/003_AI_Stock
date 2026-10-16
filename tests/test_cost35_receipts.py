from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from verify_cost35 import verify
class Cost35ReceiptTests(unittest.TestCase):
    def test_fixed_cost_accounts_and_disclosed_failure(self):
        r=verify();self.assertEqual(r['status'],'PASS');self.assertEqual(r['new_wallets'],12);self.assertEqual(r['qualified_candidates_vs35'],0);self.assertEqual(r['simulations_run'],0)
