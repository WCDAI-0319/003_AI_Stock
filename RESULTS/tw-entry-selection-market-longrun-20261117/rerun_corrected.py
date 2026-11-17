"""One bounded correction pass. Preserve every v1 wallet; never reuse defective returns."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import subprocess,sys,json
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
jobs=[('R',q,p) for q in [.8,.9,.95] for p in [1,2]]+[('S',q,p) for q in [.8,.9,.95] for p in [0,3]]+[('R',q,p) for q,p in [(.85,2),(.925,2),(.925,1)]]
def run(job):
 family,q,p=job;name=f'{family}_{q}_{p}_train_v2'
 if (O/(name+'.json')).exists():return name
 assert not (L/name).exists(),'partial immutable account requires inspection'
 with (L/(name+'.log')).open('w',encoding='utf-8') as log:subprocess.run([sys.executable,str(O/'run_selection.py'),family,str(q),str(p)],cwd=R,check=True,stdout=log,stderr=subprocess.STDOUT)
 return name
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=2) as pool:
  for future in as_completed([pool.submit(run,job) for job in jobs]):print(future.result(),'CORRECTED TRAIN SAVED',flush=True)
 for script,args in [('summarize_candidates.py',[]),('prepare_interactions.py',['--run']),('summarize_candidates.py',[]),('freeze_outer.py',[]),('run_outer.py',[])]:
  print('RUN',script,flush=True);subprocess.run([sys.executable,str(O/script)]+args,cwd=R,check=True)
