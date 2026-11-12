"""193 historical listed-fee counterfactual: scoped account identities, no 2026."""
from pathlib import Path
import importlib.util,inspect,hashlib,json,sys,time,pickle
import numpy as np,pandas as pd
from decimal import Decimal,ROUND_FLOOR,ROUND_CEILING
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-validation-and-trade-quality-20261112';L.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'CODE'))
import target_research_20261026 as tr
from strong_recycle_20261026 import StrongRecycleController

def source_module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=source_module('fubon_existing',R/'RESULTS/preopen-us-risk-research-20261110/fubon_cost_netting_replay.py')
previous=source_module('prior_193',R/'RESULTS/tw-193-winrate-dynamic-multidirection-20261112/replay.py')
def monetary(value,mode):
 if mode=='fractional':return float(value)
 return float(Decimal(str(value)).to_integral_value(rounding=ROUND_FLOOR if mode=='floor' else ROUND_CEILING))
def build_engine(mode,capacity=None):
 source=inspect.getsource(old.research_engine)
 source=source.replace('def research_engine(statutory_tax, topup=False):','def research_engine(statutory_tax, topup=False):',1)
 source=source.replace("charge=commission(o,quantity*price,fee) + quantity*price*tax(o['code'],o['side'])","charge=commission(o,quantity*price,fee) + tax_amount(o['code'],o['side'],quantity*price)")
 source=source.replace('return max(minimum, notional * fee)','return max(minimum, monetary(Decimal(str(notional)) * Decimal(str(fee)), rounding))')
 source=source.replace('    def reserve(order, fee):', '''    def tax_amount(code, side, notional):
        return monetary(Decimal(str(notional)) * Decimal(str(tax(code, side))), rounding)

    def reserve(order, fee):''')
 source=source.replace('scope = dict(__file__=str(path), tax=tax, commission=commission, reserve=reserve, append_extras=append_extras,','scope = dict(__file__=str(path), tax=tax, tax_amount=tax_amount, commission=commission, reserve=reserve, append_extras=append_extras,')
 if capacity is not None:
  inject='    if capacity is not None:\n        source=replace_once(source, \'fills=[]\\n    for time in sorted(times):\', \'fills=[]\\n    capacity_used=np.zeros(len(volume),float)\\n    for time in sorted(times):\')\n        source=replace_once(source, "quantity=float(o[\'quantity\'])\\n                charge=", "quantity=float(o[\'quantity\'])\\n                if quantity+capacity_used[o[\'index\']]>volume[o[\'index\']]*capacity+EPS:\\n                    o[\'status\']=\'CAPACITY_REJECT\';continue\\n                charge=")\n        source=replace_once(source, \'fills.append(record);changed=True\', "fills.append(record);capacity_used[o[\'index\']]+=quantity;changed=True")\n'
  source=source.replace('    scope = dict(__file__=str(path)',inject+'    scope = dict(__file__=str(path)',1)
  source=source.replace('scope = dict(__file__=str(path), tax=tax, tax_amount=tax_amount,','scope = dict(__file__=str(path), capacity=capacity, tax=tax, tax_amount=tax_amount,')
 env=dict(old.__dict__,monetary=monetary,rounding=mode,Decimal=Decimal,capacity=capacity);exec(compile(source,'<isolated-cost-adapter>','exec'),env);return env['research_engine'](True)

def run(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):
 exp=tr.Experiment();panel,raw,cal,off,full,f,long,ids=tr.context(exp,'original_A_strong_recycle','historical');dates=panel['dates'].astype(str);codes=panel['codes'];assert dates[-1]=='2025-12-31' and off==0
 settings=exp.catalog['strategies']['preopen']['settings'];recipe=exp.baselines['preopen']['recipe'];e=list(codes).index('0050');ctrl=planner=None;weights=raw;cfg=settings['cfg']
 if mode=='benchmark':
  receipt=json.loads((R/'RESULTS/c1-data-integrity-repair-20261021/ledgers/f0456eb562b3aedcd364d7d2/receipt.json').read_bytes());cfg=receipt['fingerprint']['settings']['cfg'];weights=np.zeros_like(raw);weights[:,e]=1.
 else:
  mapping={'UNKNOWN':0,'STRONG':1,'WEAK':2,'MIXED':3};stock=np.zeros(panel['close'].shape,dtype=np.uint8)
  for t in range(len(dates)):
   _,labels=tr.classify(f,off+t-1,e);stock[t]=np.array([mapping[x] for x in labels],np.uint8)
  confirmed=np.array([tr.market_allowed(f,off+t-1,e) for t in range(len(dates))],bool)
  rules=source_module('rules_cost',R/'CODE/c1_frcs_20261016/rules.py');ctrl=rules.Controller(tr.TargetController({k:v[off:] for k,v in f.items()},codes,recipe,long['targets'][off:],long['ready'][off:]),dict(kind='probe',destination='cash'));ctrl=StrongRecycleController(ctrl,stock,confirmed,e)
  base=tr.IntegrationPlanner(codes,dict(settings['policy'],stable_gate=.05),'ranked_cash',dict(kind='ticket_quota',sell_tickets=6));planner=tr.frozen_quality()(base,stock,dates)
  if mode=='A2':
   strength,change=previous.signal_matrix(panel);axis={d:i for i,d in enumerate(dates)};old_apply=planner.apply
   def apply(errors,qty,day):
    out=old_apply(errors,qty,day);t=axis[str(day)];s=strength[t-1];ch=change[t-1];known=np.isfinite(s)&np.isfinite(ch);good=(s>0)&((ch>0) if confirmed[t] else (ch<=0));bad=known&~good;bad[e]=False;return np.where((out>0)&bad,0.,out)
   planner.apply=apply
  if mode=='E1':
   close=panel['close'];vol=panel['volume'];acts=panel['actions'];n,m=close.shape;trigger=np.zeros((n,m),bool)
   for t in range(19,n):
    z=close[t-19:t+1];vv=vol[t-19:t+1];aa=acts[t-19:t+1];ok=(np.isfinite(z)&(z>0)&np.isfinite(vv)&(vv>0)&np.isfinite(aa)&(aa>0)).all(axis=0);trigger[t]=ok&(close[t]<z.mean(axis=0))&(close[t]<close[t-10]);trigger[t,e]=False
   prior=ctrl
   class ExitOverlay:
    def decide(self,t,weights,prior_nav,cfg):
     w,c,diag=prior.decide(t,weights,prior_nav,cfg);w=w.copy()
     if t:w[trigger[t-1]]=0.
     diag=dict(diag,exit_overlay_names=int(trigger[t-1].sum()) if t else 0,exit_overlay_exposure=float(w.sum()));return w,c,diag
   ctrl=ExitOverlay()

 if cost_type=='flat35_buffer':
  assert capacity is None and rounding=='fractional';simulate,tax,commission,reserve=old.research_engine(False);simulate.__globals__['reserve_buffer']=300.;fee=.0035
 else:simulate,tax,commission,reserve=build_engine(rounding,capacity);fee=.001425
 tick=time.monotonic();result=simulate(panel,weights,fee,cfg,cal,path=path,funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=ctrl,planner=planner,record_ledgers=True,allow_forward=False)
 assert len(result['dates'])==2194 and result['minimum_projected_balance'].min()>=-1e-5 and result['order_count'].max()<=15
 for x in result['fills']:
  expected=commission(x,x['notional'],fee)+monetary(Decimal(str(x['notional']))*Decimal(str(tax(x['code'],x['side']))),rounding)
  if not np.isclose(x['fee'],expected,rtol=1e-12,atol=1e-7):raise ValueError('fee mismatch')
 key=f'{mode}_{path}_{rounding}'+(f'_cap{int(capacity*100)}' if capacity is not None else '')+('_flat35buffer' if cost_type=='flat35_buffer' else '');folder=L/key
 if folder.exists() and any(folder.iterdir()):raise ValueError('existing account must not be overwritten')
 folder.mkdir();(folder/'result.pkl').write_bytes(pickle.dumps(result,protocol=pickle.HIGHEST_PROTOCOL));tr.rt.ledger_storage.OUT=L.resolve();fingerprint={'account_id':key,'period':'2017-2025','currency':'TWD','fee_rate':fee,'minimum_board':20 if cost_type=='listed' else 0,'minimum_odd':1 if cost_type=='listed' else 0,'stock_sale_tax':.003 if cost_type=='listed' else 0,'etf_sale_tax':.001 if cost_type=='listed' else 0,'rounding':rounding,'capacity_share':capacity,'capacity_semantics':'ex-post daily volume all-or-none stress only' if capacity is not None else None,'cost_basis':'LISTED_PUBLIC_FEE_CURRENT_APPLIED_AS_RESEARCH_SCENARIO_HISTORICAL' if cost_type=='listed' else 'FLAT35_WITH_300_BUFFER','sources':ids,'funding':'preopen','corporate_actions':'SYNTHETIC_RETURN_UNITS_NOT_CERTIFIED','not_actual_broker_statement':True}
 tr.rt.save_result(result,folder,fingerprint,'historical');metric=tr.rt.ledger_storage.metric(result);out={'account_id':key,'seconds':time.monotonic()-tick,'fingerprint':fingerprint,'metrics':metric,'annual':result['metrics']['annual_returns'],'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file() and p.name!='result.pkl'}};(O/(key+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps({'account':key,'multiple':metric['asset_multiple'],'mdd':metric['max_drawdown'],'fills':metric['trade_count']}),flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['base','A2','E1','benchmark']);p.add_argument('--rounding',choices=['fractional','floor','ceil'],default='fractional');p.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC');p.add_argument('--capacity',type=float,choices=[.05,.10]);p.add_argument('--cost-type',choices=['listed','flat35_buffer'],default='listed');x=p.parse_args();run(x.mode,x.rounding,x.path,x.capacity,x.cost_type)
