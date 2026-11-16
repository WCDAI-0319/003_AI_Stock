from pathlib import Path
import importlib.util,sys
def load_tests(loader,tests,pattern):
 p=Path(__file__).resolve().parents[1]/'RESULTS/tw-193-longrun-robustness-alpha-20261117'
 sys.path.insert(0,str(p))
 try:
  s=importlib.util.spec_from_file_location('longrun_policy_cases',p/'test_policy.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return loader.loadTestsFromModule(m)
 finally:sys.path.remove(str(p))
