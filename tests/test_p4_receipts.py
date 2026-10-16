from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from verify_p4_results import verify
class P4Receipts(unittest.TestCase):
    def test_published_p4_evidence(self):self.assertEqual(verify()['status'],'PASS')
