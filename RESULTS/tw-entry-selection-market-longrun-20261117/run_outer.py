from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import subprocess,sys,json,hashlib
import numpy as np,pandas as pd
from case_utils import basename
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
registry=json.loads((O/'FROZEN_OUTER_REGISTRY.json').read_text(encoding='utf-8'));mapping={};proofs=[]
def run(job):
 row,profile=job;stem=basename(row);name=stem+'_full_'+profile+'_v2';folder=L/name
 if not (O/(name+'.json')).exists():
  assert not folder.exists(),'partial account must be inspected, never overwritten'
  with (L/(name+'.log')).open('w',encoding='utf-8') as log:subprocess.run([sys.executable,str(O/'run_selection.py'),row['family']]+row['args']+row['extras']+['--period','full','--profile',profile],cwd=R,stdout=log,stderr=subprocess.STDOUT,check=True)
 assert hashlib.sha256((L/row['parent']/'result.pkl').read_bytes()).hexdigest()==row['training_result_sha256']
 proof=None
 if profile=='000':
  d=pd.read_csv(folder/'daily_account.csv');prefix=d[d.date<='2021-12-31'];trained=pd.read_csv(L/row['parent']/'daily_account.csv');np.testing.assert_array_equal(prefix.nav,trained.nav);np.testing.assert_array_equal(prefix.fees,trained.fees);proof=dict(case=row['label'],parent_training=row['parent'],full=name,NAV_FEES_EXACT=True)
 return row['label']+'_'+profile,dict(path=str(folder.relative_to(R)).replace('\\','/'),result_sha256=hashlib.sha256((folder/'result.pkl').read_bytes()).hexdigest(),params=row),proof
if __name__=='__main__':
 jobs=[(row,profile) for row in registry['cases'] for profile in registry['profiles']]
 with ThreadPoolExecutor(max_workers=2) as pool:
  for future in as_completed([pool.submit(run,job) for job in jobs]):
   key,record,proof=future.result();mapping[key]=record
   if proof:proofs.append(proof)
   (O/'OUTER_ACCOUNT_MAP.json').write_text(json.dumps(dict(sorted(mapping.items())),indent=2)+'\n',encoding='utf-8',newline='\n');pd.DataFrame(proofs).to_csv(O/'TRAINING_PREFIX_EQUIVALENCE.csv',index=False,lineterminator='\n');(L/'outer_progress.json').write_text(json.dumps(dict(status='RUNNING',completed_accounts=len(mapping),last=key),indent=2)+'\n',encoding='utf-8');print(key,'SAVED',len(mapping),'/'+str(len(jobs)),flush=True)
 print('OUTER BATCH COMPLETE',len(mapping))
