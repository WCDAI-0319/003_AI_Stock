"""Target-directed bounded cases; original engines, no forward-feedback selector."""
from pathlib import Path
import sys,json,hashlib,pickle,time,types,shutil,importlib.util,gc
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[1];D=R/'RESULTS/c1-target-research-20261026';L=R/'DATA/local/c1-target-research-20261026'
sys.dont_write_bytecode=True
sys.path.insert(0,str(R/'CODE/c1_integrate_20261016'));sys.path.insert(0,str(R/'CODE/c1_p3_annual_20261015'));sys.path.insert(0,str(R/'CODE/state_entry_exit_20261017'))
from repaired_inputs_20261021 import Experiment,rt
from alpha_p3 import Controller as TargetController
from integration_planner import IntegrationPlanner
from state_execution import classify,market_allowed
from rotation_economics_20261022 import core_shadow
from core_shrinkage_20261026 import symmetric_shrink,confirmed_allocation,strong_allocation
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,x):
 p=Path(p).resolve();assert p.is_relative_to(D) or p.is_relative_to(L)
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+'\n',encoding='utf8')
def note(x):
 with (D/'TASK.md').open('a',encoding='utf8',newline='\n') as f:f.write('\n'+x+'\n')
def keyfor(c):return hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()[:24]
def case(version,period,path='OHLC'):
 assert version in ['original_A','shrink50','shrink50_quality','confirmed_regime','confirmed_regime_quality','confirmed_regime_quality_buy_wait','confirmed_strong_quality','confirmed_regime_quality_strong_recycle','original_A_strong_recycle','confirmed_regime_quality_qualified_recycle','beta_residual_quality_strong_recycle','price_only_quality_strong_recycle','confirmed_regime_first_quality_strong_recycle','confirmed_regime_first_quality_market_probe','persistent_drift_first_quality_strong_recycle','observed_august_source_first_quality_strong_recycle'] and period in ['historical','2026']
 assert not(version=='original_A' and period=='historical'),'Original full historicalA must be reused'
 assert not(version.startswith('observed_august_source') and period!='2026'),'Approved source correction reuses frozen history only'
 assert path in ['OHLC','OLHC'] and not(period=='2026' and path!='OHLC'),'No additional forward path diagnostic'
 return dict(task=D.name,version=version,period=period,path=path,bps=35,initial_capital=1000000,funding='preopen',ticket_cap=15)
def completed(c):
 key=keyfor(c)
 for folder in [D/'ledgers'/key,L/'wallets'/key]:
  if (folder/'receipt.json').exists():
   row=read(folder/'receipt.json');assert row['case']==c
   for n,h in row['files'].items():assert sha(folder/n)==h
   return row
 index=D/'LEDGER_INDEX.json'
 if index.exists() and any(a['id']==key for a in read(index)['accounts']):raise RuntimeError('Published science missing receipt; restore bytes, do not rerun')
 return None

def frozen_quality(first_only=False):
 name,digest=('a02c7858f97c','a02c7858f97cc1f6af0d685d9a106c2827eb57b3c6322113cd4b447091a7acc9') if first_only else ('8ab7c2cdf655','8ab7c2cdf655efe793e92e68871dde4b839e2caa7036b0cf925c40212ed4544e')
 src=R/('RESULTS/c2-select-freshness-quality-20261022/PRODUCER_SOURCE/select_quality_planner_20261023_'+name+'.py');assert sha(src)==digest
 mod=types.ModuleType('target_fixed_original_quality');mod.__file__=str(src);sys.modules[mod.__name__]=mod;exec(compile(src.read_text(encoding='utf8'),str(src),'exec'),mod.__dict__);return mod.QualityPlanner

def context(exp,version,period):
 panel,native,_,cal,off,ids,manifest=exp.data(period);full,f,_,_=exp.context(period)
 exp.controller(period,exp.baselines['preopen']['recipe']);long=exp.lcache[period]
 dep=read(R/'RESULTS/c1-autonomous-roadmap-20261021/INPUT_DEPENDENCIES.json')[period+' / core_membership_drift'];path=R/dep['generated_context_path'];assert sha(path)==dep['generated_context_sha256']
 with np.load(path,allow_pickle=False) as z:drift=dict(z)
 assert np.array_equal(drift['dates'],full['dates']) and np.array_equal(drift['codes'],full['codes'])
 ff=dict(f,**{k:long[k] for k in ['slow_r20','slow_r60']})
 if version.startswith('observed_august_source'):
  from observed_source_20261026 import validate_authority,build_context
  validate_authority(read(D/'SOURCE_CORRECTION_AUTHORIZATION.json'));assert read(D/'BATCH_015.json')['max_new_forward_accounts']==1
  p=L/'contexts/2026_observed_august.npz';proofpath=D/'SOURCE_CORRECTION_INPUT_VALIDATION.json'
  if p.exists():
   proof=read(proofpath);assert sha(p)==proof['context_sha256'] and sha(D/'SOURCE_CORRECTION_AUTHORIZATION.json')==proof['authority_sha256']
   with np.load(p,allow_pickle=False) as z:
    assert np.array_equal(z['dates'],full['dates']) and np.array_equal(z['codes'],full['codes'])
    raw=z['targets'];ff.update({k:z[k] for k in ['shadow','shadow_r20','shadow_r60','core_ma20']})
  else:
   raw,shadow,proof=build_context(exp,full,ff,L,D);ff.update(shadow)
  ids=dict(ids,observed_source_context=sha(p),observed_source_validation=sha(proofpath),explicit_source_authority=sha(D/'SOURCE_CORRECTION_AUTHORIZATION.json'),corrected_dependency=sha(R/'RESULTS/c1-repaired-baseline-research-20261021/INPUT_DEPENDENCY.json'))
  return panel,raw[off:],cal,off,full,ff,long,ids
 if version.startswith(('beta_residual','price_only')):
  family='beta_residual' if version.startswith('beta_residual') else 'price_only'
  p=L/'contexts'/(period+'_'+family+'.npz');meta=L/'contexts'/(period+'_'+family+'.json')
  if p.exists():
   with np.load(p,allow_pickle=False) as z:out=dict(z)
   assert np.array_equal(out['dates'],full['dates']) and np.array_equal(out['codes'],full['codes'])
   raw=out['targets'];ff.update({k:out[k] for k in ['shadow','shadow_r20','shadow_r60','core_ma20']});assert meta.exists()
  else:
   if family=='beta_residual':from beta_context_20261026 import build_native
   else:from price_only_context_20261026 import build_native
   from rotation_economics_20261022 import anchor_targets
   whole,details=build_native(exp,period,full,ff,L)
   newdrift=anchor_targets(whole,ff['index'],drift=True)
   e=list(full['codes']).index('0050');confirmed=np.asarray([market_allowed(ff,j,e) for j in range(len(full['dates']))],bool)
   raw=confirmed_allocation(whole,newdrift,confirmed);shadow=core_shadow(ff['index'],raw)
   np.savez_compressed(p,dates=full['dates'],codes=full['codes'],targets=raw,**shadow);put(meta,details);ff.update(shadow)
  ids=dict(ids,beta_core_context=sha(p),beta_source_binding=sha(meta))
  return panel,raw[off:],cal,off,full,ff,long,ids
 if version.startswith('original_A'):
  raw=drift['targets'];ff.update({k:drift[k] for k in ['shadow','shadow_r20','shadow_r60','core_ma20']})
 else:
  family='persistent_drift' if version.startswith('persistent_drift') else ('confirmed_strong' if version=='confirmed_strong_quality' else ('confirmed_regime' if version.startswith('confirmed_regime') else 'shrink50'))
  p=L/'contexts'/(period+'_'+family+'.npz')
  if p.exists():
   with np.load(p,allow_pickle=False) as z:out=dict(z)
   raw=out['targets'];ff.update({k:out[k] for k in ['shadow','shadow_r20','shadow_r60','core_ma20']})
   if family=='persistent_drift' and period=='historical':assert sha(p)==read(D/'BATCH_014_RESET_DIAGNOSIS.json')['context_sha256']
  else:
   if period=='historical':whole=native
   else:
    with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_targets.npz',allow_pickle=False) as z:whole=z['targets']
   if version.startswith('persistent_drift'):
    from persistent_core_drift_20261026 import persistent_drift
    newdrift=persistent_drift(whole,ff['index']);e=list(full['codes']).index('0050');confirmed=np.asarray([market_allowed(ff,j,e) for j in range(len(full['dates']))],bool)
    raw=confirmed_allocation(whole,newdrift,confirmed)
    if period=='2026':
     with np.load(L/'contexts/historical_persistent_drift.npz',allow_pickle=False) as z:assert np.array_equal(raw[:2194],z['targets'])
     put(D/'PERSISTENT_PREFIX_CAUSAL_CHECK.json',dict(status='PASS',historical_prefix_rows=2194,targets_exact_equal=True,newdata=0))
   elif version.startswith('confirmed_'):
    e=list(full['codes']).index('0050');confirmed=np.asarray([market_allowed(ff,j,e) for j in range(len(full['dates']))],bool)
    if version=='confirmed_strong_quality':
     strong=np.asarray([classify(ff,j,e)[1]=='STRONG' for j in range(len(full['dates']))],bool);raw=strong_allocation(whole,drift['targets'],confirmed,strong)
    else:raw=confirmed_allocation(whole,drift['targets'],confirmed)
   else:raw=symmetric_shrink(whole,drift['targets'])
   shadow=core_shadow(ff['index'],raw)
   p.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(p,dates=full['dates'],codes=full['codes'],targets=raw,**shadow);ff.update(shadow)
  ids=dict(ids,working_shrink_context=sha(p))
 ids=dict(ids,original_drift_context=sha(path),corrected_dependency=sha(R/'RESULTS/c1-repaired-baseline-research-20261021/INPUT_DEPENDENCY.json'))
 return panel,raw[off:],cal,off,full,ff,long,ids

def benchmark(period):
 if period=='historical':p=R/'RESULTS/c1-data-integrity-repair-20261021/ledgers/f0456eb562b3aedcd364d7d2'
 else:p=R/'RESULTS/c1-preopen-35bps-candidates-20261016/ledgers/e26e1dc8757125320ff74376'
 r=read(p/'receipt.json');return p,r

def run(version,period,path='OHLC'):
 c=case(version,period,path);old=completed(c)
 if old is not None:print('REUSE',version,period,old['id'],flush=True);return old
 key=keyfor(c);payload=L/'numerical'/(key+'.pkl');started=L/'started'/(key+'.json');folder=L/'wallets'/key
 if started.exists() and not payload.exists():raise RuntimeError('STARTED without numerical payload; no blind retry or identity reset')
 if folder.exists() and not payload.exists():raise RuntimeError('Existing folder without durable numerical payload; preserve')
 if period=='2026':
  if version=='original_A':assert read(D/'BATCH_000.json')['version']==version
  else:
   frozen=read(D/('HISTORICAL_FREEZE_'+version+'.json'));assert frozen['version']==version and frozen['historical_wins']==9 and frozen['historical_multiple']>=70
 exp=Experiment();panel,raw,cal,off,full,f,long,ids=context(exp,version,period)
 if version.startswith('observed_august_source') and read(D/'SOURCE_CORRECTION_INPUT_VALIDATION.json')['target_changed_rows']==0:
  prior=completed(case('confirmed_regime_first_quality_strong_recycle','2026'));assert prior is not None
  put(D/'SOURCE_CORRECTION_NOOP_REUSE.json',dict(status='EXACT_ECONOMIC_INPUT_REUSE',new_accounts=0,new_forward=0,reused_id=prior['id'],reason='Newsource didnotchange targetmatrix ordownstreamfeatures; no accountreplay'))
  print('SOURCE NOOP: REUSE oldaccount, zero simulation',prior['id'],flush=True);return prior
 settings=exp.catalog['strategies']['preopen']['settings'];recipe=exp.baselines['preopen']['recipe']
 producer={n:sha(R/n) for n in ['CODE/target_research_20261026.py','CODE/core_shrinkage_20261026.py','CODE/repaired_inputs_20261021.py','CODE/rotation_economics_20261022.py','CODE/c1_execution_activation_20261014/engine_activation.py','CODE/c1_independent_cash/engine_cash.py','CODE/c1_integrate_20261016/integration_planner.py','CODE/c1_frcs_20261016/rules.py','CODE/c1_p3_annual_20261015/alpha_p3.py','CODE/state_entry_exit_20261017/state_execution.py']}
 if version.endswith('_buy_wait'):producer['CODE/buy_wait_20261026.py']=sha(R/'CODE/buy_wait_20261026.py')
 if version.endswith(('_strong_recycle','_qualified_recycle')):producer['CODE/strong_recycle_20261026.py']=sha(R/'CODE/strong_recycle_20261026.py')
 if version.startswith('beta_residual'):
  for n in ['CODE/beta_momentum_20261026.py','CODE/beta_context_20261026.py']:producer[n]=sha(R/n)
 if version.startswith('price_only'):
  for n in ['CODE/beta_momentum_20261026.py','CODE/price_only_context_20261026.py']:producer[n]=sha(R/n)
 if '_first_quality_' in version:
  n='RESULTS/c2-select-freshness-quality-20261022/PRODUCER_SOURCE/select_quality_planner_20261023_a02c7858f97c.py';producer[n]=sha(R/n)
 if version.endswith('_market_probe'):producer['CODE/market_probe_20261026.py']=sha(R/'CODE/market_probe_20261026.py')
 if version.startswith('persistent_drift'):producer['CODE/persistent_core_drift_20261026.py']=sha(R/'CODE/persistent_core_drift_20261026.py')
 if version.startswith('observed_august_source'):producer['CODE/observed_source_20261026.py']=sha(R/'CODE/observed_source_20261026.py')
 fp=dict(case=c,inputs=ids,settings=settings,recipe=recipe,applied_policy=dict(settings['policy'],stable_gate=.05),producer_sources=producer,cutoff=str(panel['dates'][-1]),score_start=str(panel['dates'][1] if period=='2026' else panel['dates'][0]),anchor=str(panel['dates'][0]),historical_identity='a6a751acb76aa81e048802d0' if version=='original_A' else None,financial_vintage='UNKNOWN_PIT_PROXY_UNCHANGED')
 if version.startswith('observed_august_source'):
  prior=completed(case('confirmed_regime_first_quality_strong_recycle','2026'));assert prior is not None
  for k in ['settings','recipe','applied_policy']:assert fp[k]==prior['fingerprint'][k]
  fp['historical_identity']='60ce875748ded23e26ec4d2b'
  fp['source_correction']=dict(kind='HUMAN_AUTHORIZED_ONE_NEW_SOURCE_DIAGNOSTIC',existing_forward_id=prior['id'],authority_sha256=sha(D/'SOURCE_CORRECTION_AUTHORIZATION.json'),input_validation_sha256=sha(D/'SOURCE_CORRECTION_INPUT_VALIDATION.json'),frozen_strategy='confirmed_regime_first_quality_strong_recycle',source_first_vintage='UNKNOWN_CAPTURE_OBSERVATION_ONLY')
 if payload.exists():
  saved=pickle.loads(payload.read_bytes());assert saved['case']==c;r=saved['result'];seconds=saved['seconds'];fp=saved['fingerprint'];print('Reuse durable numerical payload, no simulation',key,flush=True)
 else:
  sourcecopy=D/'PRODUCER_SOURCE';sourcecopy.mkdir(exist_ok=True)
  for n,h in producer.items():
   if n in ['CODE/target_research_20261026.py','CODE/core_shrinkage_20261026.py','CODE/buy_wait_20261026.py','CODE/strong_recycle_20261026.py','CODE/beta_momentum_20261026.py','CODE/beta_context_20261026.py','CODE/price_only_context_20261026.py','CODE/market_probe_20261026.py','CODE/persistent_core_drift_20261026.py','CODE/observed_source_20261026.py']:
    q=sourcecopy/(Path(n).stem+'_'+h[:12]+'.py')
    if not q.exists():q.write_bytes((R/n).read_bytes())
  controller=exp.rules.Controller(TargetController({k:v[off:] for k,v in f.items()},panel['codes'],recipe,long['targets'][off:],long['ready'][off:]),dict(kind='probe',destination='cash')) if hasattr(exp,'rules') else None
  if controller is None:
   sp=importlib.util.spec_from_file_location('target_original_probe',R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(sp);sp.loader.exec_module(rules)
   controller=rules.Controller(TargetController({k:v[off:] for k,v in f.items()},panel['codes'],recipe,long['targets'][off:],long['ready'][off:]),dict(kind='probe',destination='cash'))
  planner=IntegrationPlanner(panel['codes'],dict(settings['policy'],stable_gate=.05),'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
  if version in ['original_A','shrink50_quality','confirmed_regime_quality','confirmed_regime_quality_buy_wait','confirmed_strong_quality','confirmed_regime_quality_strong_recycle','original_A_strong_recycle','confirmed_regime_quality_qualified_recycle','beta_residual_quality_strong_recycle','price_only_quality_strong_recycle','confirmed_regime_first_quality_strong_recycle','confirmed_regime_first_quality_market_probe','persistent_drift_first_quality_strong_recycle','observed_august_source_first_quality_strong_recycle']:
   stock=np.zeros(panel['close'].shape,dtype=np.uint8);e=list(panel['codes']).index('0050');mapping={'UNKNOWN':0,'STRONG':1,'WEAK':2,'MIXED':3}
   for t in range(len(panel['dates'])):
    _,labels=classify(f,off+t-1,e);stock[t]=np.asarray([mapping[x] for x in labels],np.uint8)
   if version.endswith('_buy_wait'):
    from buy_wait_20261026 import BuyWaitPlanner
    planner=BuyWaitPlanner(planner,stock,panel['dates'],frozen_quality().apply.__globals__['qualify_errors'])
   elif '_first_quality_' in version:planner=frozen_quality(True)(planner,stock,panel['dates'],first_only=True)
   else:planner=frozen_quality()(planner,stock,panel['dates'])
   if version.endswith(('_strong_recycle','_qualified_recycle')):
    from strong_recycle_20261026 import StrongRecycleController
    confirmed=np.asarray([market_allowed(f,off+t-1,e) for t in range(len(panel['dates']))],bool)
    controller=StrongRecycleController(controller,stock,confirmed,e,recipient_mode='qualified' if version.endswith('_qualified_recycle') else 'strong')
   elif version.endswith('_market_probe'):
    from market_probe_20261026 import MarketProbeController
    confirmed=np.asarray([market_allowed(f,off+t-1,e) for t in range(len(panel['dates']))],bool)
    controller=MarketProbeController(controller,confirmed)
  rt.ledger_storage.OUT=L.resolve();rt.ledger_storage.write(L/'SERIALIZER_PROBE.json',dict(task=D.name,status='PASS'))
  put(started,dict(case=c,fingerprint=fp,started_at=time.time(),status='STARTED_NO_RETRY'))
  note('STARTED '+period+' '+version+' id'+key+'; attempt counted even iffailure, no automaticreplay.')
  tick=time.monotonic();r=rt.simulate(panel,raw,.0035,settings['cfg'],cal,path=path,funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=period=='2026');seconds=time.monotonic()-tick
  if version.endswith('_buy_wait'):r['buy_wait_daily']=planner.wait_daily
  payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(case=c,result=r,seconds=seconds,fingerprint=fp),protocol=pickle.HIGHEST_PROTOCOL))
 rt.ledger_storage.OUT=L.resolve()
 if not (folder/'COMPLETE.json').exists():folder.mkdir(parents=True,exist_ok=True);rt.save_result(r,folder,fp,period)
 if 'buy_wait_daily' in r and not (folder/'buy_wait_daily.csv').exists():pd.DataFrame(r['buy_wait_daily']).to_csv(folder/'buy_wait_daily.csv',index=False)
 metrics=rt.ledger_storage.metric(r if period=='historical' else rt.trim_year(r));annual=(r if period=='historical' else rt.trim_year(r))['metrics']['annual_returns']
 bp,bm=benchmark(period)
 bmetrics=read(bp/'metrics_2026.json') if period=='2026' else bm['metrics'];by=bm['annual'] if 'annual' in bm else read(bp/'annual_returns.json')
 wins=sum(annual[y]>by[y]+1e-12 for y in [str(y) for y in range(2017,2026)]) if period=='historical' else None
 dest=D/'ledgers'/key;dest.mkdir(parents=True,exist_ok=True)
 row=dict(id=key,case=c,folder=dest.relative_to(R).as_posix(),fingerprint=fp,metrics=metrics,annual=annual,wins=wins,seconds=seconds,benchmark_id=bm.get('id',bp.name),benchmark_return=bmetrics['total_return'],target_met=bool(wins==9 and metrics['asset_multiple']>=70) if period=='historical' else bool(metrics['total_return']>bmetrics['total_return']),files={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'})
 put(folder/'receipt.json',row)
 for p in folder.iterdir():
  if p.is_file():
   q=dest/p.name
   if q.exists():assert sha(q)==sha(p)
   else:shutil.copyfile(p,q)
 index=read(D/'LEDGER_INDEX.json') if (D/'LEDGER_INDEX.json').exists() else dict(task=D.name,accounts=[])
 index['accounts'].append(dict(id=key,case=c,folder=dest.relative_to(R).as_posix(),receipt_sha256=sha(dest/'receipt.json')));put(D/'LEDGER_INDEX.json',index)
 if period=='historical':
  suffix='' if path=='OHLC' else '_'+path
  put(D/('HISTORICAL_RESULT_'+version+suffix+'.json'),row)
  if row['target_met'] and path=='OHLC':put(D/('HISTORICAL_FREEZE_'+version+'.json'),dict(version=version,historical_id=key,historical_receipt_sha256=sha(dest/'receipt.json'),historical_wins=wins,historical_multiple=metrics['asset_multiple'],rule='Frozen before ownonce2026diagnostic',sources=producer))
 else:put(D/('FORWARD_RESULT_'+version+'.json'),row)
 note('DONE '+period+' '+version+' id'+key+' multiple'+str(metrics['asset_multiple'])+' wins'+str(wins)+' return'+str(metrics['total_return'])+' target_met'+str(row['target_met'])+'; next historical research must remain independentof2026 feedback.')
 print(json.dumps(dict(id=key,version=version,period=period,multiple=metrics['asset_multiple'],return_=metrics['total_return'],wins=wins,benchmark_return=bmetrics['total_return'],target_met=row['target_met'],seconds=seconds),ensure_ascii=False),flush=True)
 return row
if __name__=='__main__':
 import argparse
 sys.stdout.reconfigure(encoding='utf8');p=argparse.ArgumentParser();p.add_argument('version');p.add_argument('period');p.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC');a=p.parse_args();run(a.version,a.period,a.path)
