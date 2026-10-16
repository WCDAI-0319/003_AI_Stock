from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from verify_frcs import verify
class FRCSReceipts(unittest.TestCase):
    def test_frcs_accounts_and_chronology(self):self.assertEqual(verify()['status'],'PASS')
