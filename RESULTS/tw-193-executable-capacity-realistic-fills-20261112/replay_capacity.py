"""Pre-open historical-volume order cap and explicitly hypothetical partial fills."""
from pathlib import Path
import sys,importlib.util,inspect,json,numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112';L.mkdir(parents=True,exist_ok=True)
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
cost=module('study_cost',R/'RESULTS/tw-193-validation-and-trade-quality-20261112/replay_cost.py')
SCENARIOS={'L':dict(send=.01,fill=.01,odd=False,slip=.002),'M':dict(send=.05,fill=.05,odd=False,slip=.001),'H':dict(send=.10,fill=.10,odd=True,slip=0.),'D1':dict(send=.05,fill=.05,odd=True,slip=.001),'D2':dict(send=.05,fill=.05,odd=False,slip=0.)}

def past_volume(panel):
 volume=np.asarray(panel['volume'],float);close=np.asarray(panel['close'],float);valid=np.isfinite(volume)&(volume>0)&np.isfinite(close)&(close>0)
 avg=pd.DataFrame(np.where(valid,volume,np.nan)).rolling(20,min_periods=15).mean().shift(1).to_numpy();latest=np.vstack([np.zeros((1,valid.shape[1]),bool),valid[:-1]]);return np.where(latest,avg,np.nan)

class CapPlanner:
 def __init__(self,base,panel,scenario):
  self.base=base;self.codes=list(map(str,panel['codes']));self.axis={str(d):i for i,d in enumerate(panel['dates'])};self.average=past_volume(panel);self.rate=scenario['send'];self.rows=[];self.policy=getattr(base,'policy',{})
 def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
  if self.base is None:
   original=cost.tr.rt.simulate.__globals__['frozen_planner'].plan_orders(qty,marks,cash,weights,fee,cfg,budget)
  else:original=self.base.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
  t=self.axis[str(day)];used={};out=[]
  for o in original:
   i=int(o['index']);known=self.average[t,i];demand=float(o['quantity']);available=max(0.,np.floor(known*self.rate)-used.get(i,0.)) if np.isfinite(known) else 0.;q=min(demand,available);used[i]=used.get(i,0.)+q
   self.rows.append(dict(date=str(day),code=self.codes[i],side=o['side'],desired=demand,preopen_submitted=q,prior20_avg_volume=known,preopen_limit=np.floor(known*self.rate) if np.isfinite(known) else np.nan,status='UNKNOWN_PRIOR_VOLUME' if not np.isfinite(known) else 'CAPPED' if q+1e-9<demand else 'WITHIN_CAP'))
   if q>=1:
    v=dict(o);v['quantity']=v['qty']=q;v['reserved_cash']=q*v['limit_price']*(1+fee) if v['side']=='BUY' else 0.;out.append(v)
  return out

def patched_execution(simulate,scenario):
 path=Path(cost.tr.rt.simulate.__code__.co_filename);source=path.read_text(encoding='utf-8');start=source.index('def execute_batch(');end=source.index('\n\ndef simulate(',start);source=source[start:end];replace=cost.old.replace_once
 source=replace(source,'    fills=[]\n    for time in sorted(times):','    fills=[]\n    used=np.zeros(len(volume),float)\n    for time in sorted(times):')
 source=replace(source,'price=_quote(points[key],time)',"price=_quote(points[key],time)*(1.+slippage if o['side']=='BUY' else 1.-slippage)")
 old="quantity=float(o['quantity']);charge=quantity*price*fee"
 new="""quantity=float(o['quantity']); requested=quantity
                if not allow_odd and o.get('venue','BOARD')!='BOARD':
                    o['status']='ODD_VOLUME_UNKNOWN';continue
                room=max(0.,np.floor(volume[o['index']]*fill_fraction-used[o['index']]))
                if o.get('venue','BOARD')=='BOARD':room=np.floor(room/1000)*1000
                quantity=min(quantity,room)
                if quantity<1:
                    o['status']='INSUFFICIENT_DAILY_VOLUME_PROXY';continue
                o['submitted_quantity']=requested;o['quantity']=o['qty']=quantity;o['_partial']=quantity+EPS<requested
                charge=commission(o,quantity*price,fee)+tax_amount(o['code'],o['side'],quantity*price)
                rate=charge/(quantity*price)"""
 source=replace(source,old,new);source=replace(source,"quantity=float(o['quantity']); requested=quantity","if price>ohlc[o['index'],1]+EPS or price<ohlc[o['index'],2]-EPS:continue\n                quantity=float(o['quantity']); requested=quantity");source=replace(source,"requirement=float(o['quantity']*o['limit_price']*(1+fee))","requirement=reserve(o,fee)");source=replace(source,"requirement=quantity*o['limit_price']*(1+fee)","requirement=reserve(o,fee)");source=replace(source,'settlement_date=due,fee_rate=fee)','settlement_date=due,fee_rate=rate)');source=replace(source,'fills.append(record);changed=True',"fills.append(record);used[o['index']]+=quantity;changed=True")
 source=replace(source,"    for o in batch:\n        if o['status']=='UNFILLED'", "    for o in batch:\n        if o.get('_partial') and o['status']=='FILLED':o['status']='PARTIAL'\n        if o['status']=='UNFILLED'")
 env=simulate.__globals__;env.update(fill_fraction=scenario['fill'],allow_odd=scenario['odd'],slippage=scenario['slip']);exec(compile(source,'<research-partial-fill-proxy>','exec'),env);return env['execute_batch']

def run(mode,case,capital,funding):
 params=SCENARIOS[case];source=inspect.getsource(cost.run);source=source.replace("def run(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):","def inner(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):",1)
 marker="\n if cost_type=='flat35_buffer':"
 source=source.replace(marker,"\n planner=CapPlanner(planner,panel,params)\n"+marker,1)
 needle=" tick=time.monotonic();result=simulate(panel,weights,fee,settings"
 assert needle not in source
 needle=" tick=time.monotonic();result=simulate(panel,weights,fee,cfg,cal,path=path,funding='preopen',integer=True,initial_capital=1e6"
 replacement=" simulate.__globals__['execute_batch']=patched_execution(simulate,params)\n tick=time.monotonic();result=simulate(panel,weights,fee,cfg,cal,path=path,funding=funding,integer=True,initial_capital=capital"
 assert needle in source;source=source.replace(needle,replacement,1)
 oldkey="key=f'{mode}_{path}_{rounding}'+(f'_cap{int(capacity*100)}' if capacity is not None else '')+('_flat35buffer' if cost_type=='flat35_buffer' else '')"
 assert oldkey in source;source=source.replace(oldkey,"key=f'{mode}_{case}_{int(capital)}_{funding}_v2'",1)
 source=source.replace("'funding':'preopen'","'funding':funding,'initial_capital':capital,'scenario':case,'scenario_settings':params")
 source=source.replace("tr.rt.save_result(result,folder,fingerprint,'historical');metric=", "tr.rt.save_result(result,folder,fingerprint,'historical');pd.DataFrame(planner.rows).to_csv(folder/'preopen_capacity.csv.gz',index=False,lineterminator='\\n',compression={'method':'gzip','mtime':0});metric=",1)
 env=dict(cost.__dict__,L=L,O=O,params=params,case=case,capital=capital,funding=funding,CapPlanner=CapPlanner,patched_execution=patched_execution);exec(compile(source,'<research-capacity-account>','exec'),env);env['inner'](mode)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['base','A2','E1','benchmark']);p.add_argument('case',choices=['L','M','H','D1','D2']);p.add_argument('--capital',type=float,default=1e6);p.add_argument('--funding',choices=['preopen','settled'],default='preopen');x=p.parse_args();run(x.mode,x.case,x.capital,x.funding)
