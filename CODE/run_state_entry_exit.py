"""Resume exact study receipts; historical rules must freeze before2026."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent/'state_entry_exit_20261017'))
from study_state import main
if __name__=='__main__':main()
