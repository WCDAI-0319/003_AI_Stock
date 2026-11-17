from pathlib import Path
import subprocess,sys,json
O=Path(__file__).resolve().parent;R=O.parents[1]
route=json.loads((O/'TRAINING_SELECTION.json').read_text(encoding='utf-8'))
for row in route['fine']:
 runner='train_fixed.py' if row['family']=='FIXED' else 'train_grid.py'
 args=row['args'] if runner=='train_fixed.py' else [row['family']]+row['args']
 subprocess.run([sys.executable,str(O/runner)]+args,cwd=R,check=True)
c=route['williams_core'];budgets=json.loads((O/'WILLIAMS_BUDGETS.json').read_text(encoding='utf-8'))
for risk in budgets['name_grid']:
 for gate in budgets['gate_grid']:
  subprocess.run([sys.executable,str(O/'train_grid.py'),c['family']]+c['args']+['--name-risk',str(risk),'--buy-gate',str(gate)],cwd=R,check=True)
for total in budgets['budgets']:
 subprocess.run([sys.executable,str(O/'train_grid.py'),c['family']]+c['args']+['--name-risk','.1','--total-risk',str(total)],cwd=R,check=True)
