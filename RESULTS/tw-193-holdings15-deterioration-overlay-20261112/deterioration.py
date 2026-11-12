"""Causal self-holdings and 0050 deterioration signals; historical research only."""
from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2]

class Features:
 def __init__(self,p):
  close=np.asarray(p['close'],float);actions=np.asarray(p['actions'],float);assert close.shape==actions.shape
  self.codes=list(map(str,p['codes']));self.etf=self.codes.index('0050');valid=np.isfinite(close)&(close>0)&np.isfinite(actions)&(actions>0)
  factor=np.cumprod(np.where(np.isfinite(actions)&(actions>0),actions,1.),axis=0);self.adj=np.where(valid,close*factor,np.nan)
  self.ma20=pd.DataFrame(self.adj).rolling(20,min_periods=20).mean().to_numpy()
 def measure(self,t,qty,marks,threshold):
  out={'hold_trigger':None,'market_trigger':None,'basket5':None,'basket5_prior':None,'acceleration':None,'breadth':None,'breadth_weighted':None,'breadth_previous':None,'breadth_weighted_previous':None,'coverage':0.,'valid_names':0,'market5':None}
  if t<21:return out
  i=t-1;p=self.adj;ma=self.ma20;e=self.etf
  if np.isfinite([p[i,e],p[i-5,e],ma[i,e]]).all() and p[i-5,e]>0:
   mr=p[i,e]/p[i-5,e]-1;out['market5']=float(mr);out['market_trigger']=bool(p[i,e]<ma[i,e] and mr<threshold)
  q=np.asarray(qty,float);m=np.asarray(marks,float);holding=(q>=1)&np.isfinite(m)&(m>0);value=np.where(holding,q*m,0.);total=float(value.sum())
  if total<=0:return out
  good=holding&np.isfinite(p[i])&np.isfinite(p[i-1])&np.isfinite(p[i-5])&np.isfinite(p[i-10])&np.isfinite(ma[i])&np.isfinite(ma[i-1])&(p[i-5]>0)&(p[i-10]>0)
  n=int(good.sum());coverage=float(value[good].sum()/total);out.update(coverage=coverage,valid_names=n)
  if n<3 or coverage<.8:return out
  w=value[good]/value[good].sum();c=p[:,good];under=c[i]<ma[i,good];prior=c[i-1]<ma[i-1,good];r5=c[i]/c[i-5]-1;last=c[i-5]/c[i-10]-1
  a=float(np.dot(w,r5));b=float(np.dot(w,last));broad=float(under.mean());weighted=float(np.dot(w,under));out.update(basket5=a,basket5_prior=b,acceleration=a-b,breadth=broad,breadth_weighted=weighted,breadth_previous=float(prior.mean()),breadth_weighted_previous=float(np.dot(w,prior)))
  out['hold_trigger']=bool(broad>=.60 and weighted>=.55 and a<threshold and a<b);return out

class Alarm:
 def __init__(self):self.on=False;self.calm=0
 def step(self,x):
  if x is True:self.on=True;self.calm=0
  elif x is False:
   if self.on:
    self.calm+=1
    if self.calm>=2:self.on=False;self.calm=0
  else:self.calm=0
  return self.on

def filter_buys(rows,on):return [x for x in rows if x['side']!='BUY'] if on else rows

def select_signal(mode,h,m,active):
 if mode=='hold':signal=h
 elif mode=='market':signal=m
 elif h is True or m is True:signal=True
 elif h is False and m is False:signal=False
 else:signal=None
 # Preserve UNKNOWN; only for recovery of an existing holdings alarm use a
 # valid non-triggering market signal when the basket is insufficient.
 if active and mode!='market' and h is None and m is False:return False
 return signal

class OverlayPlanner:
 def __init__(self,base,features,mode):
  self.base=base;self.features=features;self.mode=mode;self.policy=base.policy;self.alarm=Alarm();self.rows=[];self.previous_breadth=None;self.previous_codes=None
 def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
  threshold=-.03 if self.mode=='both_adjacent' else -.04;t=self.axis[str(day)];z=self.features.measure(t,qty,marks,threshold);h=z['hold_trigger'];m=z['market_trigger'];n=int(np.count_nonzero(np.asarray(qty)>=1))
  signal=select_signal(self.mode,h,m,self.alarm.on)
  on=self.alarm.step(signal);w=np.asarray(weights,float)*(.85 if on and self.mode=='both_trim' else 1.);orders=self.base.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day);filtered=filter_buys(orders,on)
  codes=tuple(np.flatnonzero(np.asarray(qty)>=1).tolist());breadth=z['breadth'];prev=z['breadth_previous'];component=None if self.previous_breadth is None or prev is None else float(prev-self.previous_breadth)
  self.rows.append(dict(date=str(day),mode=self.mode,signal=signal,alert=on,calm=self.alarm.calm,held_names=n,held_indices='|'.join(map(str,codes)),holding_composition_changed=self.previous_codes is not None and codes!=self.previous_codes,composition_breadth_effect=component,**z,blocked_buy_intents=len(orders)-len(filtered),blocked_buy_reserved=sum(float(o.get('reserved_cash',0.)) for o in orders if o['side']=='BUY') if on else 0.,requested_sell_intents=sum(o['side']=='SELL' for o in filtered),target_scale=.85 if on and self.mode=='both_trim' else 1.))
  self.previous_breadth=breadth;self.previous_codes=codes;return filtered


def run(mode,case):
 import importlib.util,types,sys,hashlib,json
 if mode not in ('hold','market','both','both_trim','both_adjacent'):raise ValueError('unknown scenario')
 if case not in ('plain','M'):raise ValueError('unknown execution case')
 prev=R/'RESULTS/tw-193-uncapped-actions-holdings-policy-20261112/uncapped.py';source=prev.read_text(encoding='utf-8');start=source.index('def limit_new_positions(');end=source.index('\nclass SlotPlanner:',start);source=source[:start]+'''def limit_new_positions(orders,qty,limit):
    return subshare_filter(orders,qty,limit)
'''+source[end:]
 source=source.replace('RESULTS/tw-193-uncapped-actions-holdings-policy-20261112','RESULTS/tw-193-holdings15-deterioration-overlay-20261112').replace('DATA/local/tw-193-uncapped-actions-holdings-policy-20261112','DATA/local/tw-193-holdings15-deterioration-overlay-20261112');assert "key='uncapped_'+case" in source;source=source.replace("key='uncapped_'+case",f"key='recoveryv2_{mode}_'+case")
 sp=importlib.util.spec_from_file_location('subshare_overlay_helper',R/'RESULTS/tw-193-ignore-subshare-position-cap-20261112/subshare.py');sm=importlib.util.module_from_spec(sp);sys.modules[sp.name]=sm;sp.loader.exec_module(sm)
 mod=types.ModuleType('overlay_replay');mod.__file__=str(Path(__file__).resolve());mod.subshare_filter=sm.filter_orders;sys.modules[mod.__name__]=mod;exec(compile(source,str(prev),'exec'),mod.__dict__)
 with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:panel={k:z[k].copy() for k in ['dates','codes','close','actions']}
 features=Features(panel);instances=[];original=mod.TracePlanner
 class Instrumented(original):
  def __init__(self,base,codes):
   super().__init__(base,codes);self.overlay=OverlayPlanner(base,features,mode);self.overlay.axis={str(v):i for i,v in enumerate(panel['dates'])};instances.append(self)
  def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
   active=np.flatnonzero((np.asarray(qty)>1e-8)|(np.asarray(weights)>1e-12));self.snapshots.extend(dict(date=str(day),code=str(self.codes[i]),prior_units=float(qty[i]),prior_mark=float(marks[i]),target_weight=float(weights[i])) for i in active)
   return self.overlay.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
 mod.TracePlanner=Instrumented;mod.run(case,15)
 name=f'recoveryv2_{mode}_{case}_slots15_v2';folder=R/'DATA/local/tw-193-holdings15-deterioration-overlay-20261112'/name;assert len(instances)==1
 pd.DataFrame(instances[0].overlay.rows).to_csv(folder/'alerts.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
 dest=R/'RESULTS/tw-193-holdings15-deterioration-overlay-20261112'/(name+'.json');d=json.loads(dest.read_bytes());d['scenario_signal']=mode;d['files']['alerts.csv.gz']=hashlib.sha256((folder/'alerts.csv.gz').read_bytes()).hexdigest();dest.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['hold','market','both','both_trim','both_adjacent']);p.add_argument('case',choices=['plain','M']);a=p.parse_args();run(a.mode,a.case)
