"""Point-in-time Williams sizing research on candidate-owned completed episodes."""
from pathlib import Path
import math,numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2]
class Episodes:
 def __init__(self,n):self.n=n;self.open={};self.completed=[]
 def stats(self,day):
  rows=[x for x in self.completed if x['day']<str(day)];losses=[x['loss'] for x in rows if np.isfinite(x['loss']) and x['loss']>0];loss=max(losses) if losses else None
  return {'status':'READY' if len(rows)>=20 and loss is not None and loss>0 else 'WARMUP','closed':len(rows),'loss':loss}
 def advance(self,day,factors,fills):
  for i,e in self.open.items():e['qty']*=float(factors[i])
  for f in fills:
   i=int(f['index']);q=float(f['quantity']);notional=float(f['notional']);fee=float(f['fee'])
   if f['side']=='BUY':
    if i not in self.open:self.open[i]={'start':str(day),'qty':0.,'buy':0.,'sell':0.,'buys':0,'sells':0}
    e=self.open[i];e['qty']+=q;e['buy']+=notional+fee;e['buys']+=1
   else:
    if i not in self.open:raise AssertionError(('sale without episode',day,i))
    e=self.open[i];e['qty']-=q;e['sell']+=notional-fee;e['sells']+=1
    if e['qty'] < -max(1e-6,q*1e-10):raise AssertionError(('negative episode units',day,i,e['qty']))
    if e['qty']<=1e-10:
     if e['buy']<=0:raise AssertionError('zero episode cost')
     ret=e['sell']/e['buy']-1.;self.completed.append(dict(day=str(day),start=e['start'],index=i,buy=e['buy'],sell=e['sell'],return_pct=ret,loss=max(0.,-ret),buys=e['buys'],sells=e['sells']));del self.open[i]

def target_weights(raw,marks,nav,risk,loss,buffer):
 raw=np.asarray(raw,float);marks=np.asarray(marks,float);out=raw.copy();positive=raw>1e-12;info={'status':'WARMUP','name_capped':0,'total_scaled':False,'increased_names':0,'decreased_names':0,'loss':loss}
 if not positive.any() or not np.isfinite(nav) or nav<=0 or loss is None or not np.isfinite(loss) or loss<=0 or not np.isfinite(buffer) or buffer<=0:return out,info
 valid=positive&np.isfinite(marks)&(marks>0);cap=float(raw[positive].max());budget=float(raw[positive].sum());out[valid]=np.floor(nav*risk/(marks[valid]*loss*buffer))*marks[valid]/nav;info['name_capped']=int(np.count_nonzero(out[valid]>cap));out[valid]=np.minimum(out[valid],cap);unavailable=float(out[positive&~valid].sum());room=max(0.,budget-unavailable);total=float(out[valid].sum())
 if total>room and total>0:out[valid]*=room/total;info['total_scaled']=True
 out[valid]=np.floor(out[valid]*nav/marks[valid]+1e-10)*marks[valid]/nav
 info.update(status='READY',increased_names=int((out>raw+1e-10).sum()),decreased_names=int((out<raw-1e-10).sum()),original_total=budget,final_total=float(out.sum()),single_cap=cap);return out,info

class SizingPlanner:
 def __init__(self,base,tracker,codes,risk,buffer):self.base=base;self.tracker=tracker;self.codes=codes;self.risk=risk;self.buffer=buffer;self.policy=base.policy;self.rows=[];self.targets=[]
 def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
  q=np.asarray(qty,float);m=np.asarray(marks,float);raw=np.asarray(weights,float);nav=float(cash+np.sum(q*np.where(np.isfinite(m),m,0.)));st=self.tracker.stats(day)
  if st['status']=='READY':new,info=target_weights(raw,m,nav,self.risk,st['loss'],self.buffer)
  else:new=raw.copy();info=dict(status='WARMUP',name_capped=0,total_scaled=False,increased_names=0,decreased_names=0,single_cap=float(raw.max(initial=0.)))
  current_risk=float(np.sum(q*np.where(np.isfinite(m),m,0.))*st['loss']/nav) if st['loss'] is not None and nav>0 else None
  self.rows.append(dict(date=str(day),risk_fraction=self.risk,buffer=self.buffer,nav_preopen=nav,closed_before=st['closed'],loss_pct_asof=st['loss'],phase=info['status'],max_complete_date=max((x['day'] for x in self.tracker.completed),default=''),portfolio_risk_proxy=current_risk,original_exposure=float(raw.sum()),sized_exposure=float(new.sum()),single_cap=info['single_cap'],name_capped=info['name_capped'],total_scaled=info['total_scaled'],increased_names=info['increased_names'],decreased_names=info['decreased_names']))
  indices=np.flatnonzero((q>1e-8)|(raw>1e-12)|(new>1e-12))
  self.targets.extend(dict(date=str(day),code=str(self.codes[i]),qty=q[i],mark=m[i],original_weight=raw[i],sized_weight=new[i],loss_per_share=m[i]*st['loss']*self.buffer if st['status']=='READY' and np.isfinite(m[i]) else None,phase=info['status']) for i in indices)
  return self.base.plan(qty,marks,cash,new,fee,cfg,budget,confirmed,day)

def run(risk,buffer,case):
 import importlib.util,types,sys,hashlib,json
 prev=R/'RESULTS/tw-193-uncapped-actions-holdings-policy-20261112/uncapped.py';source=prev.read_text(encoding='utf-8');start=source.index('def limit_new_positions(');end=source.index('\nclass SlotPlanner:',start);source=source[:start]+'''def limit_new_positions(orders,qty,limit):
    return subshare_filter(orders,qty,limit)
'''+source[end:]
 source=source.replace('RESULTS/tw-193-uncapped-actions-holdings-policy-20261112','RESULTS/tw-193-williams-position-sizing-20261112').replace('DATA/local/tw-193-uncapped-actions-holdings-policy-20261112','DATA/local/tw-193-williams-position-sizing-20261112');tag=f'r{int(round(risk*10000)):03d}_b{int(round(buffer*10)):02d}';assert "key='uncapped_'+case" in source;source=source.replace("key='uncapped_'+case",f"key='williams_{tag}_'+case")
 needle="if case!='plain':simulate.__globals__['execute_batch']=patched_execution(simulate,SCENARIOS[case])\\n\"+needle,1)";replacement="if case!='plain':simulate.__globals__['execute_batch']=patched_execution(simulate,SCENARIOS[case])\\n simulate.__globals__['execute_batch']=execution_hook(simulate.__globals__['execute_batch'])\\n\"+needle,1)";assert source.count(needle)==1;source=source.replace(needle,replacement,1);needle='patched_execution=mod.patched_execution)';assert source.count(needle)==1;source=source.replace(needle,'patched_execution=mod.patched_execution,execution_hook=execution_hook)',1)
 sp=importlib.util.spec_from_file_location('subshare_williams_helper',R/'RESULTS/tw-193-ignore-subshare-position-cap-20261112/subshare.py');sm=importlib.util.module_from_spec(sp);sys.modules[sp.name]=sm;sp.loader.exec_module(sm)
 with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:panel={k:z[k].copy() for k in ['dates','codes','actions']}
 axis={str(v):i for i,v in enumerate(panel['dates'])};tracker=Episodes(len(panel['codes']));instances=[]
 def execution_hook(original):
  def hooked(batch,ohlc,volume,qty,book,day,fee,path,funding):
   fills=original(batch,ohlc,volume,qty,book,day,fee,path,funding);tracker.advance(day,panel['actions'][axis[str(day)]],fills)
   for i,e in tracker.open.items():
    if abs(e['qty']-qty[i])>max(1e-5,abs(qty[i])*1e-10):raise AssertionError(('episode/ledger mismatch',day,i,e['qty'],qty[i]))
   return fills
  return hooked
 mod=types.ModuleType('williams_replay');mod.__file__=str(Path(__file__).resolve());mod.subshare_filter=sm.filter_orders;mod.execution_hook=execution_hook;sys.modules[mod.__name__]=mod;exec(compile(source,str(prev),'exec'),mod.__dict__);original=mod.TracePlanner
 class Instrumented(original):
  def __init__(self,base,codes):
   super().__init__(base,codes);self.sizing=SizingPlanner(base,tracker,codes,risk,buffer);instances.append(self)
  def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
   active=np.flatnonzero((np.asarray(qty)>1e-8)|(np.asarray(weights)>1e-12));self.snapshots.extend(dict(date=str(day),code=str(self.codes[i]),prior_units=float(qty[i]),prior_mark=float(marks[i]),target_weight=float(weights[i])) for i in active)
   return self.sizing.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
 mod.TracePlanner=Instrumented;mod.run(case,15)
 name=f'williams_{tag}_{case}_slots15_v2';folder=R/'DATA/local/tw-193-williams-position-sizing-20261112'/name;assert len(instances)==1
 for filename,data in [('sizing_daily.csv.gz',instances[0].sizing.rows),('sizing_targets.csv.gz',instances[0].sizing.targets),('own_completed_episodes.csv.gz',tracker.completed)]:pd.DataFrame(data).to_csv(folder/filename,index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
 dest=R/'RESULTS/tw-193-williams-position-sizing-20261112'/(name+'.json');d=json.loads(dest.read_bytes());d['williams']={'risk':risk,'buffer':buffer,'warmup_closes':20,'own_loss_pool':True};
 for filename in ['sizing_daily.csv.gz','sizing_targets.csv.gz','own_completed_episodes.csv.gz']:d['files'][filename]=hashlib.sha256((folder/filename).read_bytes()).hexdigest()
 dest.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('risk',type=float,choices=[.0025,.005,.01]);p.add_argument('buffer',type=float,choices=[1.,1.5]);p.add_argument('case',choices=['plain','M']);a=p.parse_args();run(a.risk,a.buffer,a.case)
