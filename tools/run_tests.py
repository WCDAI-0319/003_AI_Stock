"""Run only synthetic/unit checks; never rerun a completed stock study."""
import os,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PYTHONPYCACHEPREFIX',str(ROOT/'DATA/local/pycache'))
sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
_TMP=ROOT/'DATA/local/tmp';_TMP.mkdir(parents=True,exist_ok=True)
os.environ['TEMP']=os.environ['TMP']=str(_TMP)
sys.path.insert(0,str(ROOT/'CODE'))
sys.path.insert(0,str(ROOT/'CODE/c1_execution_activation_20261014'))
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test*.py')
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)
