"""Fixed wallet study entry. Existing identities are reused, never overwritten."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent;sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_buy_wallet_20261016'))
from study_wallet import main
if __name__=='__main__':main()
