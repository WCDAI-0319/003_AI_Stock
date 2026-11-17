from pathlib import Path
import subprocess,sys,json,hashlib
import pandas as pd,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
registry=json.loads((O/'FROZEN_OUTER_REGISTRY.json').read_text(encoding='utf-8'));mapping={};proofs=[]
def basename(row):
 opts=row['extras'];tag=''
 def val(flag,default=None):return opts[opts.index(flag)+1] if flag in opts else default
 if '--name-risk' in opts:tag=f"_nr{float(val('--name-risk'))}_tr{float(val('--total-risk')) if val('--total-risk') is not None else None}_g{float(val('--buy-gate',.02))}"
 if '--extra-g' in opts:
  i=opts.index('--extra-g');tag+=f'_G{opts[i+1]}c{opts[i+2]}'
 if '--extra-us' in opts:
  i=opts.index('--extra-us');tag+=f'_US{opts[i+1]}q{opts[i+2]}'
 return row['family']+'_'+row['args'][0]+'_'+row['args'][1]+tag
for row in registry['cases']:
 stem=basename(row);base=[sys.executable,str(O/'train_grid.py'),row['family']]+row['args']+row['extras']
 verify=stem+'_verify_train_v1'
 if not (O/(verify+'.json')).exists():subprocess.run(base+['--verify'],cwd=R,check=True)
 trained=pd.read_csv(L/verify/'daily_account.csv')
 if row['parent'] is not None:
  parent=pd.read_csv(L/row['parent']/'daily_account.csv');np.testing.assert_array_equal(trained.nav,parent.nav);np.testing.assert_array_equal(trained.fees,parent.fees)
 for profile in registry['profiles']:
  name=stem+'_full_'+profile+'_v1'
  if not (O/(name+'.json')).exists():subprocess.run(base+['--period','full','--profile',profile],cwd=R,check=True)
  if profile=='000':
   d=pd.read_csv(L/name/'daily_account.csv');prefix=d[d.date<='2021-12-31'];np.testing.assert_array_equal(prefix.nav,trained.nav);np.testing.assert_array_equal(prefix.fees,trained.fees)
   proofs.append(dict(case=row['label'],parent_training=row['parent'],verified_training=verify,full=name,NAV_FEES_EXACT=True))
  mapping[row['label']+'_'+profile]=dict(path=str((L/name).relative_to(R)).replace('\\','/'),result_sha256=hashlib.sha256((L/name/'result.pkl').read_bytes()).hexdigest(),training_verify=verify,params=row)
  (O/'OUTER_ACCOUNT_MAP.json').write_text(json.dumps(mapping,indent=2)+'\n',encoding='utf-8',newline='\n')
  pd.DataFrame(proofs).to_csv(O/'TRAINING_PREFIX_EQUIVALENCE.csv',index=False,lineterminator='\n')
  (L/'outer_progress.json').write_text(json.dumps(dict(status='RUNNING',completed_accounts=len(mapping),last=name),indent=2)+'\n',encoding='utf-8')
print('OUTER BATCH COMPLETE',len(mapping))
