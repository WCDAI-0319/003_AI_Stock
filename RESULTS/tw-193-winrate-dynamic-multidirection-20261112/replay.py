"""Fixed candidate-only research; original controller, planner and execution engine."""
from pathlib import Path
import sys, json, time, pickle, hashlib
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-winrate-dynamic-multidirection-20261112';L.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'CODE'))
import target_research_20261026 as tr
from strong_recycle_20261026 import StrongRecycleController

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def signal_matrix(panel):
 c=np.asarray(panel['close'],float);v=np.asarray(panel['volume'],float);a=np.asarray(panel['actions'],float);valid=np.isfinite(c)&(c>0)&np.isfinite(v)&(v>0)&np.isfinite(a)&(a>0)
 n,m=c.shape;e=list(map(str,panel['codes'])).index('0050');strength=np.full((n,m),np.nan);change=np.full((n,m),np.nan)
 for t in range(20,n):
  ok=valid[t-20:t+1].all(axis=0);r10=c[t]/c[t-10]-1;r20=c[t]/c[t-20]-1
  if ok[e]:strength[t]=np.where(ok,r20-r20[e],np.nan)
  change[t]=np.where(ok,r10-r20/2,np.nan)
 return strength,change

def run(mode,path='OHLC',fee=.0035):
 exp=tr.Experiment();panel,raw,cal,off,full,f,long,ids=tr.context(exp,'original_A_strong_recycle','historical');dates=panel['dates'].astype(str);codes=panel['codes'];assert dates[-1]=='2025-12-31'
 settings=exp.catalog['strategies']['preopen']['settings'];recipe=exp.baselines['preopen']['recipe'];e=list(codes).index('0050');mapping={'UNKNOWN':0,'STRONG':1,'WEAK':2,'MIXED':3}
 stock=np.zeros(panel['close'].shape,dtype=np.uint8)
 for t in range(len(dates)):
  _,labels=tr.classify(f,off+t-1,e);stock[t]=np.array([mapping[x] for x in labels],np.uint8)
 confirmed=np.array([tr.market_allowed(f,off+t-1,e) for t in range(len(dates))],bool)
 ctrl=exp.rules.Controller(tr.TargetController({k:v[off:] for k,v in f.items()},codes,recipe,long['targets'][off:],long['ready'][off:]),dict(kind='probe',destination='cash')) if hasattr(exp,'rules') else None
 if ctrl is None:
  import importlib.util
  sp=importlib.util.spec_from_file_location('baseline_rules',R/'CODE/c1_frcs_20261016/rules.py');mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);ctrl=mod.Controller(tr.TargetController({k:v[off:] for k,v in f.items()},codes,recipe,long['targets'][off:],long['ready'][off:]),dict(kind='probe',destination='cash'))
 ctrl=StrongRecycleController(ctrl,stock,confirmed,e)
 base=tr.IntegrationPlanner(codes,dict(settings['policy'],stable_gate=.05),'ranked_cash',dict(kind='ticket_quota',sell_tickets=6));planner=tr.frozen_quality()(base,stock,dates)
 if mode in ('A1','A2'):
  strength,change=signal_matrix(panel);axis={d:i for i,d in enumerate(dates)};old=planner.apply
  def apply(errors,qty,day):
   out=old(errors,qty,day);t=axis[str(day)];s=strength[t-1];ch=change[t-1];known=np.isfinite(s)&np.isfinite(ch)
   good=(s>0)&((ch>0) if mode=='A1' or confirmed[t] else (ch<=0));bad=known&~good;bad[e]=False
   return np.where((out>0)&bad,0.,out)
  planner.apply=apply
 if mode=='E1':
  close=panel['close'];vol=panel['volume'];acts=panel['actions'];n,m=close.shape;trigger=np.zeros((n,m),bool)
  for t in range(19,n):
   z=close[t-19:t+1];vv=vol[t-19:t+1];aa=acts[t-19:t+1];ok=(np.isfinite(z)&(z>0)&np.isfinite(vv)&(vv>0)&np.isfinite(aa)&(aa>0)).all(axis=0)
   trigger[t]=ok&(close[t]<z.mean(axis=0))&(close[t]<close[t-10]);trigger[t,e]=False
  original_ctrl=ctrl
  class ExitOverlay:
   def decide(self,t,weights,prior_nav,cfg):
    w,c,diag=original_ctrl.decide(t,weights,prior_nav,cfg);w=w.copy()
    if t:w[trigger[t-1]]=0.
    diag=dict(diag,exit_overlay_names=int(trigger[t-1].sum()) if t else 0,exit_overlay_exposure=float(w.sum()))
    return w,c,diag
  ctrl=ExitOverlay()
 t0=time.monotonic();result=tr.rt.simulate(panel,raw,fee,settings['cfg'],cal,path=path,funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=ctrl,planner=planner,record_ledgers=True,allow_forward=False)
 elapsed=time.monotonic()-t0;key=f'{mode}_{path}_{round(fee*10000)}bps';folder=L/key;folder.mkdir(exist_ok=True)
 # Store numerical result before serialization for reproducible recovery.
 (folder/'result.pkl').write_bytes(pickle.dumps(result,protocol=pickle.HIGHEST_PROTOCOL))
 tr.rt.ledger_storage.OUT=L.resolve();tr.rt.save_result(result,folder,{'mode':mode,'path':path,'fee_bps_per_side':round(fee*10000),'source_inputs':ids,'protocol':digest(O/'PROTOCOL.md'),'asof':'previous trading day close','historical_only':True},'historical')
 metric=tr.rt.ledger_storage.metric(result);annual=result['metrics']['annual_returns'];
 if mode=='passthrough' and path=='OHLC' and fee==.0035:
  original=pd.read_csv(R/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13/daily_account.csv');delta=np.max(np.abs(result['nav']-original.nav.to_numpy()));print('BASELINE_NAV_MAX_ABS_DIFF',delta,flush=True)
  if not np.allclose(result['nav'],original.nav.to_numpy(),rtol=1e-12,atol=1e-5):raise ValueError('baseline mismatch; candidate invalid')
 out={'key':key,'seconds':elapsed,'metrics':metric,'annual':annual,'files':{p.name:digest(p) for p in folder.iterdir() if p.is_file() and p.name!='result.pkl'}};(O/(key+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps({'key':key,'multiple':metric['asset_multiple'],'mdd':metric['max_drawdown'],'seconds':elapsed}),flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['passthrough','A1','A2','E1']);p.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC');p.add_argument('--fee',type=float,default=.0035);x=p.parse_args();run(x.mode,x.path,x.fee)
