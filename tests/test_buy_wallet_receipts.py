"""Offline new-wallet audit; original stock panels and API credentials absent in CI."""
from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from verify_buy_wallet import verify
class BuyWalletReceipts(unittest.TestCase):
    def test_twenty_fixed_wallets_independent_accounts_and_source_identity(self):
        r=verify();self.assertEqual(r['status'],'PASS');self.assertEqual(r['new_wallets'],20);self.assertEqual(r['daily_rows'],23800);self.assertEqual(r['simulations_in_verifier'],0)
