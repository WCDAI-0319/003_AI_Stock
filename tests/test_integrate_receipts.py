"""Published receipts only; no raw data, service request or stock simulation."""
from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from verify_integrate import verify
class IntegrationReceiptTests(unittest.TestCase):
    def test_sources_chronology_and_complete_accounts(self):
        r=verify();self.assertEqual(r['status'],'PASS');self.assertEqual(r['new_wallets'],13);self.assertEqual(r['simulations_run'],0)
