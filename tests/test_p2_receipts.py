import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from verify_p2_results import verify

class P2ReceiptTests(unittest.TestCase):
    def test_published_accounts_and_annual_constraints(self):
        proof=verify();self.assertEqual(proof['status'],'PASS');self.assertEqual(proof['full_wallets'],14)
