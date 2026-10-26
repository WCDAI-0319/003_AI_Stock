"""Fixed independent 70/30 paired reproduction; glue around original algorithms only."""
from pathlib import Path
import sys,json,hashlib,time,datetime,types,csv,pickle,shutil,importlib.util,gc
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'DATA/local'/D.name
sys.dont_write_bytecode=True
sys.path.insert(0,str(R/'CODE'))
import repository_runtime as rt
sys.path.insert(0,str(R/'CODE/c1_integrate_20261016'))
from integration_planner import IntegrationPlanner
sys.path.insert(0,str(R/'CODE/c1_p3_annual_20261015'))
from alpha_p3 import Controller as TargetController

def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,x):
 p=Path(p).resolve();assert p.is_relative_to(D) or p.is_relative_to(L)
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+'\n',encoding='utf8')
def note(s):
 with (D/'TASK.md').open('a',encoding='utf8',newline='\n') as f:f.write('\n'+s+'\n')
def budget():
 t=read(L/'timer.json');e=time.time()-t['started_epoch']
 if e>=10800:raise RuntimeError('180 minute total limit reached; no further computation')
 return e

def refs():
 a=R/'RESULTS/c2-select-freshness-quality-20261022/ledgers/a6a751acb76aa81e048802d0';b=R/'RESULTS/c1-autonomous-roadmap-20261021/ledgers/5e605028fedda8858d743c5e'
 ar=read(a/'receipt.json');br=read(b/'receipt.json')
 assert sha(a/'receipt.json')=='f577e73ac938746edb01b10436f8eec4f7ff1ba275b28db25066d361cc7a84a4'
 assert sha(b/'receipt.json')=='85f5b99d8f6dfd12b773ab7e2ae9efa808be3734c15f08e032113820817e13c3'
 assert ar['fingerprint']['parent_id']==br['id'] and ar['fingerprint']['parent_receipt_sha256']==sha(b/'receipt.json')
 return [(a,ar),(b,br)]

def archived_modules():
 ar=refs()[0][1];versions=ar['fingerprint']['producer_sources'];base=R/'RESULTS/c2-select-freshness-quality-20261022/PRODUCER_SOURCE'
 modules=[]
 for canonical in ['CODE/select_quality_study_20261023.py','CODE/select_quality_planner_20261023.py']:
  expected=versions[canonical];p=base/(Path(canonical).stem+'_'+expected[:12]+'.py');assert sha(p)==expected
  # Execute original saved bytes with their original canonical __file__ for portable ROOT resolution.
  m=types.ModuleType('fixed_original_'+Path(canonical).stem);m.__file__=str(R/canonical);sys.modules[m.__name__]=m
  exec(compile(p.read_text(encoding='utf8'),str(R/canonical),'exec'),m.__dict__);modules.append((m,p,expected))
 return modules

def shared():
 budget();mods=archived_modules();s=mods[0][0].Shared();raw,f,ids=s.context('drift_deadband_F0');return s,raw,f,ids,mods[1][0].QualityPlanner

def slice_axis(d,lo,hi,N):
 return {k:v[lo:hi] if isinstance(v,np.ndarray) and v.ndim and len(v)==N else v for k,v in d.items()}

def freeze():
 budget();assert not (D/'FREEZE.json').exists(),'Preserve immutable freeze; do not overwrite'
 pairs=refs();(ap,a),(bp,b)=pairs;af=a['fingerprint'];bf=b['fingerprint']
 assert af['settings']==bf['settings'] and af['recipe']==bf['recipe']
 for x in [af,bf]:assert x['case']['bps']==35 and x['case']['path']=='OHLC' and x['initial_capital']==1000000 and x['funding']=='preopen' and x['ticket_cap']==15
 s,raw,f,ids,Q=shared();axis=s.panel['dates'].astype(str).tolist();N=len(axis);n=(70*N)//100
 assert N>n>=2 and N-n>=2 and all(x<y for x,y in zip(axis,axis[1:])) and all(x<'2026-01-01' for x in axis)
 accounts=[]
 for p,r in pairs:
  with (p/'daily_account.csv').open(encoding='utf8',newline='') as stream:dates=[row['date'] for row in csv.DictReader(stream)]
  assert dates==axis,'Date gap/version mismatch; no intersection deletion'
  assert sha(p/'daily_account.csv')==r['files']['daily_account.csv']
  accounts.append(dict(id=r['id'],folder=p.relative_to(R).as_posix(),receipt_sha256=sha(p/'receipt.json'),daily_sha256=r['files']['daily_account.csv']))
 old=read(R/'RESULTS/c2-prefix70-paired-20261026/FREEZE.json');assert (N,n,axis[0],axis[n-1])==(old['N'],old['n'],old['prefix_start'],old['prefix_end'])
 assert af['inputs']['saved_historical_drift_context']==bf['inputs']['generated_context_sha256']==ids['saved_historical_drift_context']
 for k in ['historical_panel','historical_targets','calendar']:assert ids[k]==af['inputs'][k]==bf['inputs']['parent_inputs'][k]
 assert all(d in s.cal for d in axis) and len([d for d in s.cal if d>axis[-1]])>=2
 for key in ['CODE/c1_execution_activation_20261014/engine_activation.py','CODE/c1_independent_cash/engine_cash.py','CODE/c1_integrate_20261016/integration_planner.py','CODE/c1_frcs_20261016/rules.py','CODE/c1_p3_annual_20261015/alpha_p3.py']:
  assert sha(R/key)==bf['producer_sources'][key]
  if key in af['producer_sources']:assert sha(R/key)==af['producer_sources'][key]
 segments=[dict(round=1,name='prefix70',score_lo=0,engine_lo=0,hi=n,score_start=axis[0],score_end=axis[n-1],score_days=n,anchor=axis[0],initial_date=axis[0],signal_warmup='Original cold-start/no pre2017 backfill; first day original no-order anchor counts as original score day'),dict(round=2,name='remainder30',score_lo=n,engine_lo=n-1,hi=N,score_start=axis[n],score_end=axis[-1],score_days=N-n,anchor=axis[n-1],initial_date=axis[n-1],signal_warmup='Original cached past-only exogenous signals built from2017-01-03 through prior-close anchor; no future read by t-1 decision; one prior-close price anchor unscored')]
 contract=dict(initial_cash=1000000,initial_qty=0,initial_receivables=0,initial_payables=0,initial_pending={},marks='Original unknown marks at initialization, filled at unscored price anchor for remainder',controller_state='Fresh original TargetController(current=recipe.low,good=0); fresh probe current1,good0,nav[],blockedfalse,confirm0,restore1,bridge0; no prior segment controller/holdings/pending inherited',signal_cache='Full original as-of historical raw/feature/long/core-shadow caches retained; slicing does not recompute rolling windows or reset absolute signal cadence',internal_warmup='No synthetic controller/portfolio warmup simulation; original constructors define independent reset; only past exogenous signal histories are warm',cagr_clock='Original initial_date=engine anchor, 365.25/calendar days; remainder score excludes anchor while original economic account includes it')
 source=dict(source_commit='332ebe985b527800a156263fb1e5b274c1b7d183',accounts=accounts,input_manifest=dict(path='RESULTS/c1-data-integrity-repair-20261021/INPUT_MANIFEST.json',sha256=sha(R/'RESULTS/c1-data-integrity-repair-20261021/INPUT_MANIFEST.json')),historical_inputs=ids,original_archived_sources=[dict(path=p.relative_to(R).as_posix(),canonical=m.__file__.replace(str(R)+'\\',''),sha256=h) for m,p,h in archived_modules()],engine_sha256=sha(R/'CODE/c1_execution_activation_20261014/engine_activation.py'),performance_sha256=sha(R/'CODE/c1_independent_cash/engine_cash.py'),validator_sha256=sha(R/'CODE/c1_risk_2341_20261014/verify_ledgers.py'),shared_recipe=af['recipe'],shared_settings=af['settings'],applied_policy=af['applied_policy'],parent_params=bf['params'],warmup_contract=contract)
 put(D/'SOURCES.json',source)
 with (D/'COMMON_DATES.csv').open('w',encoding='utf8',newline='') as stream:
  w=csv.writer(stream);w.writerow(['ordinal','date','segment']);w.writerows((i+1,d,'prefix70' if i<n else 'remainder30') for i,d in enumerate(axis))
 frozen=dict(task=D.name,frozen_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),N=N,n=n,rule='n=(70*N)//100; prefix[0:n],remainder[n:N], no overlap or omissions',segments=segments,initialization=contract,case_cost_bps=35,inherited_catalog_bps=10,cost_resolution='Actual case/call fee.0035, inherited catalog10 is not applied',path='OHLC',source_sha256=sha(D/'SOURCES.json'),date_axis_sha256=sha(D/'COMMON_DATES.csv'),historical_already_exposed=True,round1_match_tolerance=dict(nav_rtol=1e-12,nav_atol=1e-6,metric_atol=1e-10),decision='Record paired cost-net directions/annual data and MDD tradeoffs. Two positive segments support conditional historical retention, mixed directions mean limited/inconsistent robustness, two negatives reject general paired gain. None proves fullSPEC/2026 or promotesChampion. MDD not hardgate.',round2_condition='After verified exact independent prefix reproduction, remainder independent-reset effect is an unresolved decision-relevant gap. If sources/budget valid, run fixed remainder pair withoutGO; mismatch/sourcefailure/budget stops affected work, never tune to match.',limits=read(L/'timer.json'))
 put(D/'FREEZE.json',frozen);note('## Single predeclared two-segment freeze before new performance\n\n'+json.dumps(frozen,ensure_ascii=False,indent=2)+'\n\nFresh same initialization for both roles in each segment; remainder anchor only is unscored. Warm exogenous signals and cold portfolio/controller states explicitly distinct.53 was NAV-derived and does not satisfy this independent reproduction. No new simulation yet.')
 print('FROZEN',json.dumps(dict(N=N,n=n,segments=segments),ensure_ascii=False),flush=True)

# IDs use fixed economic case identity before mutable producer metadata; completed/started guard never opens a renamed retry.
def case_for(seg,role):
 return dict(task=D.name,segment=seg['name'],role=role,score_start=seg['score_start'],score_end=seg['score_end'],anchor=seg['anchor'],initial_capital=1000000,init='FRESH_ORIGINAL_CONSTRUCTORS',bps=35,path='OHLC')
def key_for(c):return hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()[:24]
def result_metric(r,seg):
 lo=seg['score_lo']-seg['engine_lo'];dates=r['dates'][lo:];nav=r['nav'][lo:]
 return rt.performance(dates,nav,1e6,initial_date=seg['initial_date'])

def run_account(s,raw,f,ids,Q,seg,role):
 budget();case=case_for(seg,role);key=key_for(case);folder=L/'wallets'/key;payload=L/'numerical'/(key+'.pkl');startfile=L/'started'/(key+'.json')
 if (folder/'receipt.json').exists():
  row=read(folder/'receipt.json');assert row['case']==case
  for n,h in row['files'].items():assert sha(folder/n)==h
  print('REUSE completed independent account',key,flush=True);return row
 if payload.exists():
  saved=pickle.loads(payload.read_bytes());assert saved['case']==case;r=saved['result'];seconds=saved['seconds'];print('Reuse durable numerical payload, zero new simulations',key,flush=True)
 else:
  if startfile.exists() or folder.exists():raise RuntimeError('Previously started without payload: no blind rerun')
  started=list((L/'started').glob('*.json'));assert len(started)<4 and sum(read(p)['segment']==seg['name'] for p in started)<2,'Wallet cap includes failures'
  N=len(s.panel['dates']);lo,hi=seg['engine_lo'],seg['hi'];panel=slice_axis(s.panel,lo,hi,N);features=slice_axis(dict(f),lo,hi,N)
  assert str(panel['dates'][0])==seg['anchor'] and str(panel['dates'][-1])==seg['score_end']
  base=TargetController(features,panel['codes'],s.recipe,s.long['targets'][lo:hi],s.long['ready'][lo:hi]);controller=s.rules.Controller(base,dict(kind='probe',destination='cash'))
  assert base.current==s.recipe['low'] and base.good==0 and controller.nav==[] and np.all(controller.restore==1) and np.all(controller.confirm==0)
  policy=dict(s.catalog['strategies']['preopen']['settings']['policy']);policy['stable_gate']=.05
  planner=IntegrationPlanner(panel['codes'],policy,'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
  if role=='A':planner=Q(planner,s.stock[lo:hi],panel['dates'])
  assert role in ['A','parent']
  put(startfile,dict(case,started_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='STARTED_NO_RETRY'))
  note('New independent historical attempt '+key+' '+seg['name']+'/'+role+'; counted immediately including failure; no oldaccount rerun.')
  tick=time.monotonic();r=rt.simulate(panel,raw[lo:hi],.0035,s.catalog['strategies']['preopen']['settings']['cfg'],s.cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=False);seconds=time.monotonic()-tick
  payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(case=case,result=r,seconds=seconds),protocol=pickle.HIGHEST_PROTOCOL));budget()
 # Original engine initial anchor invariants; no new portfolio/state can be inherited.
 assert r['nav'][0]==1e6 and r['bank_cash'][0]==1e6 and r['receivables'][0]==r['payables'][0]==r['count'][0]==r['order_count'][0]==0
 m=result_metric(r,seg);assert m['asset_multiple']>0
 assert max(r['order_count'])<=15 and min(r['minimum_projected_balance'])>=-1e-5
 assert abs(r['attribution_residual'])<max(1e-5,r['nav'][-1]*1e-10)
 fp=dict(case=case,frozen_sha256=sha(D/'FREEZE.json'),sources_sha256=sha(D/'SOURCES.json'),initialization=read(D/'FREEZE.json')['initialization'],source_account='a6a751acb76aa81e048802d0' if role=='A' else '5e605028fedda8858d743c5e')
 if not folder.exists():
  rt.ledger_storage.OUT=L.resolve();folder.mkdir(parents=True);rt.save_result(r,folder,fp,'historical');put(folder/'SCORED_METRICS.json',m)
  comp=read(folder/'COMPLETE.json');comp['files']={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name not in ['COMPLETE.json','receipt.json']};put(folder/'COMPLETE.json',comp)
 files={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'}
 row=dict(id=key,case=case,segment=seg,folder=folder.relative_to(R).as_posix(),metrics=m,seconds=seconds,files=files,new_account=True,raw_engine_days=len(r['dates']),scored_days=seg['score_days'],freeze_sha256=sha(D/'FREEZE.json'))
 put(folder/'receipt.json',row)
 dest=D/'ledgers'/key;dest.mkdir(parents=True,exist_ok=True)
 for p in folder.iterdir():
  if p.is_file():
   q=dest/p.name
   if q.exists():assert sha(q)==sha(p)
   else:shutil.copyfile(p,q)
 # Independent original saved-fill validator, using exact sliced panel and common original settlement calendar.
 validator=R/'CODE/c1_risk_2341_20261014/verify_ledgers.py';sp=importlib.util.spec_from_file_location('paired_saved_fill_validator',validator);v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
 panel=slice_axis(s.panel,seg['engine_lo'],seg['hi'],len(s.panel['dates']))
 validation=v.verify_case(dict(name=key,cap=15,cost_bps=35,path='OHLC',funding='preopen',integer=True),panel,s.cal,folder)
 vr=dict(id=key,status='PASS',result=validation,validator_sha256=sha(validator),files=files,saved_fill_replay_only=True,strategy_simulations_in_validation=0)
 put(D/'validation'/(key+'.json'),vr)
 note('Independent account '+key+' COMPLETE, saved-fill accounting PASS; '+str(seconds)+' simulationseconds; scoredmultiple '+str(m['asset_multiple']))
 print('DONE',seg['name'],role,key,m['asset_multiple'],m['cagr'],m['max_drawdown'],flush=True)
 del r;gc.collect();return row

def run_round(number):
 budget();freeze=read(D/'FREEZE.json');assert sha(D/'SOURCES.json')==freeze['source_sha256'] and sha(D/'COMMON_DATES.csv')==freeze['date_axis_sha256']
 out=D/('ROUND'+str(number)+'.json')
 if out.exists():print('REUSE ROUND',number,flush=True);return
 if number==2:
  prev=read(D/'ROUND1.json');assert prev['prefix_reproduction_match'],'Round1 mismatch: no onward run'
 seg=freeze['segments'][number-1];s,raw,f,ids,Q=shared();rows=[]
 for role in ['A','parent']:rows.append(run_account(s,raw,f,ids,Q,seg,role))
 A,B=[r['metrics'] for r in rows];delta={k:A[k]-B[k] for k in ['asset_multiple','total_return','cagr','max_drawdown']}
 proof=dict(round=number,segment=seg,accounts=rows,delta_A_minus_parent=delta,new_accounts=len(rows),prefix_reproduction_match=None,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsed_seconds=budget())
 if number==1:
  old=read(R/'RESULTS/c2-prefix70-paired-20261026/COMPARISON.json');comp=[]
  for row,(oldfolder,_) in zip(rows,refs()):
   got=pd.read_csv(R/row['folder']/'daily_account.csv',float_precision='round_trip')['nav'].to_numpy()
   expected=pd.read_csv(oldfolder/'daily_account.csv',usecols=['nav'],nrows=seg['score_days'],float_precision='round_trip')['nav'].to_numpy()
   assert len(got)==len(expected)
   match=bool(np.allclose(got,expected,rtol=1e-12,atol=1e-6));o=next(x for x in old['rows'] if x['role']==('candidate_A' if row['case']['role']=='A' else 'matched_parent'))
   metric_match=all(abs(row['metrics'][k]-o[ok])<1e-10 for k,ok in [('asset_multiple','cost_net_multiple'),('total_return','cost_net_return'),('cagr','cagr'),('max_drawdown','mdd_signed')])
   comp.append(dict(role=row['case']['role'],daily_nav_match=match,max_abs_nav_difference=float(np.max(np.abs(got-expected))),metric_match=metric_match,old53_method='NAV_DERIVATION_NOT_SIMULATION',this_method='NEW_INDEPENDENT_ENGINE_SIMULATION'))
  proof['prefix_reproduction_checks']=comp;proof['prefix_reproduction_match']=all(c['daily_nav_match'] and c['metric_match'] for c in comp)
  put(out,proof)
  if not proof['prefix_reproduction_match']:raise RuntimeError('Prefix independent reproduction mismatch; stop and inspect, no tune/rerun')
 else:put(out,proof)
 note('ROUND'+str(number)+' saved; '+('prefix engine matches53, remainder independent-reset gap remains decision-relevant; proceed within frozen scope withoutGO' if number==1 else 'remainder independent pair complete; stop computation and assess fixed two-segment directions'))
 print('ROUND_RESULT',json.dumps(dict(round=number,delta=delta,match=proof['prefix_reproduction_match']),ensure_ascii=False),flush=True)

if __name__=='__main__':
 import argparse
 sys.stdout.reconfigure(encoding='utf8');p=argparse.ArgumentParser();p.add_argument('action',choices=['freeze','round1','round2']);a=p.parse_args()
 if a.action=='freeze':freeze()
 else:run_round(int(a.action[-1]))
