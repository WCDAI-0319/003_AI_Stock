"""Bounded capital experiment; stable case identities never reopen completed work."""
from pathlib import Path
import sys,json,hashlib,time,pickle,gc
import numpy as np
import pandas as pd
from repaired_inputs_20261021 import Experiment,rt
import repaired_research_study_20261021 as prior
from repaired_baseline_20261021 import historical_rank,validate_cached_files
from capital_planner_20261021 import CapitalPlanner,GatePlanner
from local_exit import PositionController,PositionPlanner
ROOT=Path(__file__).resolve().parents[1]
TASK='c1-capital-utilization-20261021';D=ROOT/'RESULTS'/TASK;L=ROOT/'DATA/local'/TASK
PREV=ROOT/'RESULTS/c1-repaired-baseline-research-20261021'
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,x):
    p=Path(p).resolve()
    if not (p.is_relative_to(D) or p.is_relative_to(L)):raise ValueError('task output only')
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else str(v))+'\n',encoding='utf8')
def checkpoint(x):
    with (D/'TASK.md').open('a',encoding='utf8') as f:f.write('\n'+x+'\n')
def sources():
    out=prior.sources()
    for n in ['CODE/capital_utilization_20261021.py','CODE/capital_planner_20261021.py','CODE/capital_study_20261021.py']:
        out[n]=sha(ROOT/n)
    return out
def refs(period):
    out=[]
    for a in read(PREV/'LEDGER_INDEX.json')['accounts']:
        if a['period']==period and not a['mechanisms']:
            r=read(ROOT/a['folder']/'receipt.json')
            out.append(dict(r,**{k:a[k] for k in ['id','name','scenario','period','folder']},reused=True))
    return out
def case_identity(period,scenario,keep):
    return dict(task=TASK,period=period,name='risk_quota6',scenario=scenario,mechanism='capital_safe_trim_hold',keep_policy_cash=bool(keep))
def key_for(case):return hashlib.sha256(json.dumps(case,sort_keys=True).encode()).hexdigest()[:24]
def completed(case):
    folder=L/'wallets'/key_for(case)
    if not (folder/'receipt.json').exists():return None
    row=read(folder/'receipt.json');assert row['case']==case
    validate_cached_files(folder,row['files'])
    return row
def run(exp,period,scenario,keep=True):
    case=case_identity(period,scenario,keep);key=key_for(case);folder=L/'wallets'/key
    row=completed(case)
    if row is not None:
        print('REUSE',case,'zero simulations',flush=True);return row
    reference=next(a for a in refs(period) if a['name']=='risk_quota6' and a['scenario']==scenario)
    ref=reference['fingerprint'];settings=exp.catalog['strategies']['preopen']['settings']
    assert settings==ref['settings']
    params=ref['params'];assert params==dict(risk='probe',capital='quota6')
    panel,w,_,cal,offset,ids,_=exp.data(period)
    fp=dict(case=case,inputs=ids,settings=settings,recipe=exp.baselines['preopen']['recipe'],params=params,
        declaration_sha256=sha(D/'DECLARATION.json'),reference_id=reference['id'],reference_receipt_sha256=sha(ROOT/reference['folder']/'receipt.json'),
        cost_bps=35,initial_capital=1000000,funding='preopen',path='OHLC',ticket_cap=15,producer_sources=sources())
    marker=L/'started'/(key+'.json');payload=L/'numerical'/(key+'.pkl')
    # Stable case key is checked before producer-source hashing can matter.
    # A partial start without saved numbers must fail closed, never auto-repeat.
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['fingerprint']['case']==case
        r=saved['result'];traces=saved['traces'];seconds=saved['seconds'];fp=saved['fingerprint']
        print('RECOVER NUMERICAL PAYLOAD',key,'zero simulations',flush=True)
    else:
        if marker.exists() or folder.exists():raise RuntimeError('Started/incomplete case preserved; no automatic simulation retry: '+key)
        full,f,off,_=exp.features(period)
        base=exp.make_controller('preopen','INTEGRATE',params,period)
        controller=PositionController(base,f,panel['codes'],full,exp.guard(period),offset)
        raw=CapitalPlanner(panel['codes'],settings['policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
        child=PositionPlanner(raw,controller) if scenario=='X_local' else raw
        planner=GatePlanner(raw,child,controller,keep)
        rt.ledger_storage.OUT=L.resolve()
        assert folder.resolve().is_relative_to(rt.ledger_storage.OUT)
        rt.ledger_storage.write(L/'SERIALIZER_PROBE.json',dict(status='PASS',task=TASK))
        put(marker,dict(status='STARTED_NO_RETRY',case=case,producer_sources=fp['producer_sources']))
        start=time.monotonic()
        r=rt.simulate(panel,w,.0035,settings['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,
            controller=controller,planner=planner,record_ledgers=True,allow_forward=period=='2026')
        if period=='2026':r=rt.trim_year(r)
        seconds=time.monotonic()-start
        traces=dict(controller=r['risk'],planner=raw.diagnostics,capital=planner.study_daily,events=getattr(child,'events',[]),state=getattr(child,'study_daily',[]))
        payload.parent.mkdir(parents=True,exist_ok=True)
        payload.write_bytes(pickle.dumps(dict(fingerprint=fp,result=r,traces=traces,seconds=seconds),protocol=pickle.HIGHEST_PROTOCOL))
    metrics=rt.ledger_storage.metric(r)
    assert metrics['max_daily_orders']<=15 and metrics['minimum_projected_balance']>=-1e-5
    assert abs(metrics['attribution_residual'])<max(1e-5,r['nav'][-1]*1e-10)
    rt.ledger_storage.OUT=L.resolve();folder.mkdir(parents=True,exist_ok=True)
    rt.save_result(r,folder,fp,period)
    for n,field in [('controller_daily.csv','controller'),('planner_daily.csv','planner'),('capital_daily.csv','capital'),('position_exit_events.csv.gz','events'),('study_daily.csv','state')]:
        if len(traces[field]):pd.DataFrame(traces[field]).to_csv(folder/n,index=False)
    completion=read(folder/'COMPLETE.json')
    completion['files']={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name not in ['COMPLETE.json','receipt.json']}
    completion['transient_payload_outside_manifest']=True
    put(folder/'COMPLETE.json',completion)
    row=dict(id=key,case=case,scenario=scenario,name='risk_quota6',period=period,mechanisms=['capital_safe_trim_hold'],keep_policy_cash=keep,
        folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=metrics,multiple=metrics['asset_multiple'],annual=r['metrics']['annual_returns'],
        seconds=seconds,files={p.name:sha(p) for p in folder.iterdir() if p.is_file()},reused=False)
    put(folder/'receipt.json',row)
    checkpoint(f"Completed unique {period}/{scenario}/keep_policy_cash={keep}: {row['multiple']:.9f}x, id{key}; one simulation, saved durable economic and diagnostic files, no transient manifest entries.")
    print('DONE',period,scenario,keep,round(row['multiple'],9),round(seconds,2),flush=True)
    del r;gc.collect();return row
def historical():
    if (D/'HISTORICAL_FREEZE.json').exists():
        f=read(D/'HISTORICAL_FREEZE.json')
        for row in f['singles']+f['robustness']:assert completed(row['case']) is not None
        print('REUSE frozen historical study; zero simulations');return
    declared=read(D/'DECLARATION.json');assert declared['declared_singles']==2
    exp=Experiment();bases=refs('historical');bm=next(a for a in bases if a['name']=='0050');rows=[]
    for scenario in ['F0','X_local']:
        r=run(exp,'historical',scenario,True)
        own=next(a for a in bases if a['name']=='risk_quota6' and a['scenario']==scenario)
        wins=sum(r['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
        bw=sum(own['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
        r['wins']=wins;r['positive_vs_same_base']=wins>bw or (wins==bw and r['multiple']>own['multiple']+1e-9)
        rows.append(r);put(D/'SINGLE_RESULTS.json',rows)
    positives=historical_rank([r for r in rows if r['positive_vs_same_base']],bm['annual']);robust=[]
    if positives:
        choice=positives[0]
        checkpoint('Robustness predeclared condition satisfied by historical-positive main '+choice['id']+'; one adjacent cash-buffer condition keep_policy_cash=False on same context, not used to replace main candidate. No other experiment.')
        rr=run(exp,'historical',choice['scenario'],False);rr['wins']=sum(rr['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual']);robust=[rr]
    put(D/'ROBUSTNESS_RESULTS.json',robust)
    frozen=dict(task=TASK,singles=rows,robustness=robust,selected_forward=positives[:2],sources=sources(),declaration_sha256=sha(D/'DECLARATION.json'),
        benchmark=bm['annual'],all_ranked=historical_rank([a for a in bases if a['name']!='0050']+rows,bm['annual']),selection='Main historical annual wins then wealth, positive vs own base; robustness not reselected',
        unique_historical_main_wallets=len(rows),unique_robustness_wallets=len(robust),interactions=0,retuning=False,exposed2026=True)
    put(D/'HISTORICAL_FREEZE.json',frozen)
    print('HISTORICAL FROZEN',[(r['scenario'],r['wins'],r['multiple']) for r in positives[:2]],flush=True)
def forward():
    frozen=read(D/'HISTORICAL_FREEZE.json');assert frozen['sources']==sources() and frozen['declaration_sha256']==sha(D/'DECLARATION.json')
    if (D/'FORWARD_RESULTS.json').exists():
        for row in read(D/'FORWARD_RESULTS.json'):assert completed(row['case']) is not None
        print('REUSE fixed forward diagnostics; zero simulations');return
    if not frozen['selected_forward']:
        put(D/'FORWARD_RESULTS.json',[]);print('NO positive main candidate; no new forward simulation');return
    exp=Experiment();rows=[]
    for r in frozen['selected_forward']:rows.append(run(exp,'2026',r['scenario'],True));put(D/'FORWARD_PARTIAL.json',rows)
    put(D/'FORWARD_RESULTS.json',rows)
    checkpoint('Historical-selected fixed forward diagnostics done; no post-forward rule/parameter changes, no new2026 sources; numerical study stops, proceed saved-ledger validation/readout only.')
def verify():
    frozen=read(D/'HISTORICAL_FREEZE.json')
    for r in frozen['singles']+frozen['robustness']+read(D/'FORWARD_RESULTS.json'):assert completed(r['case']) is not None
    print('PASS saved numerical receipts; zero strategy simulations')
if __name__=='__main__':
    import argparse
    sys.stdout.reconfigure(encoding='utf8');p=argparse.ArgumentParser();p.add_argument('--phase',choices=['historical','forward','verify'],required=True);a=p.parse_args()
    {'historical':historical,'forward':forward,'verify':verify}[a.phase]()
