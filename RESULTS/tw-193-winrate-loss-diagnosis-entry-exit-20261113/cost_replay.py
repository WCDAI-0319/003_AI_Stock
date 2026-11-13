"""Causal self-holdings and 0050 deterioration signals; historical research only."""
from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2]

class Features:
 def __init__(self,p):
  c=np.asarray(p['close'],float);v=np.asarray(p['volume'],float);a=np.asarray(p['actions'],float);n,m=c.shape;self.codes=list(map(str,p['codes']));self.etf=self.codes.index('0050');self.entry=np.zeros((n,m),bool);self.exit=np.zeros((n,m),bool);self.known=np.zeros((n,m),bool)
  valid=np.isfinite(c)&(c>0)&np.isfinite(v)&(v>0)&np.isfinite(a)&(a>0)&np.isclose(a,1.,atol=1e-12)
  for t in range(21,n):
   window=c[t-21:t];ok=valid[t-21:t].all(axis=0);market=ok[self.etf] and c[t-1,self.etf]/c[t-21,self.etf]-1<0
   self.known[t]=ok;self.entry[t]=ok & market & (c[t-1]>=.98*np.max(window,axis=0));self.exit[t]=ok & (c[t-1]<np.min(c[t-11:t-1],axis=0)) & (c[t-1]/c[t-6]-1<-.05)
   self.entry[t,self.etf]=False;self.exit[t,self.etf]=False
class OverlayPlanner:
 def __init__(self,base,features,mode):self.base=base;self.features=features;self.mode=mode;self.policy=base.policy;self.rows=[];self.blocked=[]
 def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
  t=self.axis[str(day)];q=np.asarray(qty,float);w=np.asarray(weights,float).copy();exitmask=self.features.exit[t] & (q>=1) if self.mode in ('X','C') else np.zeros(len(q),bool);w[exitmask]=0.
  orders=self.base.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day);out=[]
  for o in orders:
   i=int(o['index']);block=self.mode in ('E','C') and o['side']=='BUY' and q[i]<=1e-10 and self.features.entry[t,i]
   if block:self.blocked.append(dict(date=str(day),code=str(o['code']),quantity=o['quantity'],reserved=o.get('reserved_cash',0.)))
   else:out.append(o)
  self.rows.append(dict(date=str(day),exit_names=int(exitmask.sum()),entry_blocked=len(orders)-len(out),exit_indices='|'.join(map(str,np.flatnonzero(exitmask))),known_count=int(self.features.known[t].sum())))
  return out

def run(mode,case):
 import importlib.util,types,sys,hashlib,json
 if mode not in ('B','E','X'):raise ValueError('unknown scenario')
 if case not in ('plain','M'):raise ValueError('unknown execution case')
 prev=R/'RESULTS/tw-193-winrate-loss-diagnosis-entry-exit-20261113/uncapped_50.py';source=prev.read_text(encoding='utf-8');start=source.index('def limit_new_positions(');end=source.index('\nclass SlotPlanner:',start);source=source[:start]+'''def limit_new_positions(orders,qty,limit):
    return subshare_filter(orders,qty,limit)
'''+source[end:]
 source=source.replace('RESULTS/tw-193-uncapped-actions-holdings-policy-20261112','RESULTS/tw-193-winrate-loss-diagnosis-entry-exit-20261113').replace('DATA/local/tw-193-uncapped-actions-holdings-policy-20261112','DATA/local/tw-193-winrate-loss-diagnosis-entry-exit-20261113');assert "key='uncapped_'+case" in source;source=source.replace("key='uncapped_'+case",f"key='tradequality50_{mode}_'+case")
 sp=importlib.util.spec_from_file_location('subshare_overlay_helper',R/'RESULTS/tw-193-ignore-subshare-position-cap-20261112/subshare.py');sm=importlib.util.module_from_spec(sp);sys.modules[sp.name]=sm;sp.loader.exec_module(sm)
 mod=types.ModuleType('overlay_replay');mod.__file__=str(Path(__file__).resolve());mod.subshare_filter=sm.filter_orders;sys.modules[mod.__name__]=mod;exec(compile(source,str(prev),'exec'),mod.__dict__)
 with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:panel={k:z[k].copy() for k in ['dates','codes','close','volume','actions']}
 features=Features(panel);instances=[];original=mod.TracePlanner
 class Instrumented(original):
  def __init__(self,base,codes):
   super().__init__(base,codes);self.overlay=OverlayPlanner(base,features,mode);self.overlay.axis={str(v):i for i,v in enumerate(panel['dates'])};instances.append(self)
  def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
   active=np.flatnonzero((np.asarray(qty)>1e-8)|(np.asarray(weights)>1e-12));self.snapshots.extend(dict(date=str(day),code=str(self.codes[i]),prior_units=float(qty[i]),prior_mark=float(marks[i]),target_weight=float(weights[i])) for i in active)
   return self.overlay.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
 mod.TracePlanner=Instrumented;mod.run(case,15)
 name=f'tradequality50_{mode}_{case}_slots15_v2';folder=R/'DATA/local/tw-193-winrate-loss-diagnosis-entry-exit-20261113'/name;assert len(instances)==1
 pd.DataFrame(instances[0].overlay.rows).to_csv(folder/'alerts.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});pd.DataFrame(instances[0].overlay.blocked,columns=['date','code','quantity','reserved']).to_csv(folder/'blocked_entry.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
 dest=R/'RESULTS/tw-193-winrate-loss-diagnosis-entry-exit-20261113'/(name+'.json');d=json.loads(dest.read_bytes());d['scenario_signal']=mode;d['files']['alerts.csv.gz']=hashlib.sha256((folder/'alerts.csv.gz').read_bytes()).hexdigest();dest.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['B','E','X']);p.add_argument('case',choices=['plain','M']);a=p.parse_args();run(a.mode,a.case)
