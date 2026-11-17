from pathlib import Path
import ast,importlib.util,unittest
def load_tests(loader,tests,pattern):
 root=Path(__file__).resolve().parents[1]/'RESULTS/tw-high-winrate-architecture-parameter-study-20261117'
 def readmod(name,file):
  s=importlib.util.spec_from_file_location(name,root/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
 policy=readmod('highwin_policy','policy.py');core=readmod('highwin_core','independent_core.py');audit=readmod('highwin_audit','audit_rules.py');suite=unittest.TestSuite()
 for name in ['test_training.py','test_core.py','test_audit.py']:
  tree=ast.parse((root/name).read_text(encoding='utf-8'));tree.body=[n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.module in ('policy','independent_core','audit_rules'))]
  env=dict(__name__='highwin_'+name,relative_at_decision=policy.relative_at_decision,Core=core.Core,inventory_over_budget=audit.inventory_over_budget)
  exec(compile(tree,str(root/name),'exec'),env)
  for cls in env.values():
   if isinstance(cls,type) and issubclass(cls,unittest.TestCase):suite.addTests(loader.loadTestsFromTestCase(cls))
 return suite
