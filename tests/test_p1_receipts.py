"""CI verifies new exported financial receipts without private inputs or keys."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from verify_p1_results import verify

class P1ReceiptTests(unittest.TestCase):
    def test_exported_accounts_and_funding_reconcile(self):
        r=verify();self.assertEqual(r['status'],'PASS');self.assertEqual(r['full_wallets'],6)
