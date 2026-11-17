from pathlib import Path
import re,json,hashlib
import pandas as pd
O=Path(__file__).resolve().parent;d=pd.read_csv(O/'PARAMETER_SURFACE.csv');cases=[]
def params(row):
 z=row.account.split('_');family=row.family
 if family=='FIXED':return family,[str(int(z[1][1:])),str(float(z[2][1:]))],[]
 if family=='US':return family,[z[1],z[2]+'_'+z[3]],[]
 if family=='WILLIAMS':
  meta=json.loads((O/(row.account+'.json')).read_text(encoding='utf-8'))['fingerprint'];args=['--name-risk',str(meta['name_risk']),'--buy-gate',str(meta['buy_gate'])]
  if meta['total_risk'] is not None:args+=['--total-risk',str(meta['total_risk'])]
  return meta['grid_family'],[str(meta['grid_p1']),str(meta['grid_p2'])],args
 return family,[z[1],z[2]],[]
for family,g in d.groupby('family'):
 q=g[(g.closed>=30)&(g.mean_return>0)&g.valid_experiment]
 if q.empty:q=g[g.closed>=30]
 row=q.sort_values(['winrate','mean_return','cagr'],ascending=False).iloc[0];f,a,extra=params(row)
 cases.append(dict(label=family,parent=row.account,family=f,args=a,extras=extra,reason='training max win, then expectancy, then CAGR; diagnostic if no joint improvement'))
core=next(x for x in cases if x['label']=='COREB');market=next(x for x in cases if x['label']=='G');us=next(x for x in cases if x['label']=='US')
cases.append(dict(label='COREB_NAME5',parent=core['parent'],family=core['family'],args=core['args'],extras=['--name-risk','.05'],reason='training nonbinding name5 cannot prove future nonbinding; extreme outer sensitivity; 0/2 gate structurally redundant for first6.67% targets'))
for label,extra in [('COREB_G',['--extra-g']+market['args']),('COREB_US',['--extra-us']+us['args'])]:cases.append(dict(label=label,parent=None,family=core['family'],args=core['args'],extras=extra,reason='preregistered entry-architecture x G/US 2x2 with B0 and module-only controls'))
assert len(cases)==11
record=dict(training_cutoff='2021-12-31',outer_diagnostic='2022-2023',outer_sensitivity='2024-2025',no_outer_seen=True,selection='only training; no re-selection after outer',cases=cases,profiles=['000','001','011'],source_hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in O.glob('*.py')})
(O/'FROZEN_OUTER_REGISTRY.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n');print('FROZEN',len(cases),'x3')
