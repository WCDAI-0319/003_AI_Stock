from pathlib import Path
import ast,importlib.util,unittest

def load_tests(loader,tests,pattern):
 root=Path(__file__).resolve().parents[1]/'RESULTS/tw-entry-selection-market-longrun-20261117'
 def readmod(name,file):
  s=importlib.util.spec_from_file_location(name,root/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
 rules=readmod('selection_panel_rules','panel_rules.py');core=readmod('selection_core_new','selection_core.py');suite=unittest.TestSuite()
 for name in ['test_panel.py','test_selection.py']:
  tree=ast.parse((root/name).read_text(encoding='utf-8'));tree.body=[n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.module in ('panel_rules','selection_core'))]
  env=dict(__name__='selection_'+name,Core=core.Core,**{k:getattr(rules,k) for k in ['lag_difference','admit_training_label','open_reference_return','activate_model']})
  exec(compile(tree,str(root/name),'exec'),env)
  for cls in env.values():
   if isinstance(cls,type) and issubclass(cls,unittest.TestCase):suite.addTests(loader.loadTestsFromTestCase(cls))
 return suite
