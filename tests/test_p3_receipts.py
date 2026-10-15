from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from verify_p3_results import verify
class P3Receipts(unittest.TestCase):
    def test_financial_and_objective_evidence(self):
        proof=verify();self.assertEqual(proof['status'],'PASS');self.assertEqual(proof['full_wallets'],6)
