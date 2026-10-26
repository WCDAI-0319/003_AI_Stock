"""Only the authorized2026 tails; immutable saved2017-25 accounts are reused."""
import ast,copy,inspect,pickle,shutil,sys,time,importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
import target_research_20261026 as t
from continuation_state_20261027 import probe_state,p3_endpoint
from continuation_engine_20261027 import continue_account,patched_source
from strong_recycle_20261026 import StrongRecycleController
sys.path.insert(0,str(t.R/'tools'))
from baseline160_saved_audit_20261027 import load_saved

HISTORY='60ce875748ded23e26ec4d2b'
BENCHMARK='f0456eb562b3aedcd364d7d2'
VERSION='confirmed_regime_first_quality_strong_recycle'
STATE=t.L/'continuation/state160.npz'
PROOF=t.D/'BASELINE160_BOUNDARY_STATE_V2.json'


def source_bindings():
    names=['CODE/baseline160_continuation_20261027.py','CODE/continuation_state_20261027.py','CODE/continuation_engine_20261027.py','tools/baseline160_saved_audit_20261027.py','CODE/target_research_20261026.py','CODE/repaired_inputs_20261021.py','CODE/c1_execution_activation_20261014/engine_activation.py','CODE/c1_independent_cash/engine_cash.py','CODE/c1_independent_cash/contingent_cash.py','CODE/c1_corrected_20261013/run_c1.py','CODE/c1_integrate_20261016/integration_planner.py','CODE/c1_frcs_20261016/rules.py','CODE/c1_p3_annual_20261015/alpha_p3.py','CODE/state_entry_exit_20261017/state_execution.py','CODE/strong_recycle_20261026.py','RESULTS/c2-select-freshness-quality-20261022/PRODUCER_SOURCE/select_quality_planner_20261023_a02c7858f97c.py']
    return {n:t.sha(t.R/n) for n in names}


def benchmark_prefix(codes):
    folder,row=t.benchmark('historical');assert folder.name==BENCHMARK
    for n,h in row['files'].items():assert t.sha(folder/n)==h,n
    completed=t.read(folder/'COMPLETE.json')
    for n,h in completed['files'].items():assert t.sha(folder/n)==h,n
    daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
    node=next(n for n in ast.walk(ast.parse(inspect.getsource(t.rt.simulate))) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='series' for x in n.targets))
    series=ast.literal_eval(node.value)
    out=dict(dates=daily.date.to_numpy().astype(str),initial_nav=1000000.)
    for k in series:out[k]=daily['holding_count' if k=='count' else k].to_numpy()
    for key,name in [('orders','orders.csv.gz'),('fills','fills.csv.gz'),('holdings','holdings.csv.gz'),('settlements','settlements.csv'),('risk','risk_daily.csv')]:
        try:frame=pd.read_csv(folder/name,dtype={'code':str,'date':str,'signal_date':str,'last_observed_date':str},float_precision='round_trip');out[key]=frame.to_dict('records')
        except pd.errors.EmptyDataError:out[key]=[]
    with np.load(folder/'state.npz',allow_pickle=False) as z:state={k:z[k].copy() for k in z.files}
    for k in ['bank_cash','economic_cash']:state[k]=float(state[k])
    state['pending']=t.read(folder/'pending_obligations.json');out['state']=state
    attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip').set_index('code').net_pnl.to_dict()
    assert set(attr)==set(map(str,codes));out['stock_contribution']={str(c):float(attr[str(c)]) for c in codes}
    out['conventions']=t.read(folder/'assumptions.json')
    assert row['fingerprint']['initial_capital']==out['initial_nav'] and row['fingerprint']['bps']==35
    assert out['nav'][-1]/out['initial_nav']==row['metrics']['asset_multiple']
    return row,out


def prepare():
    audit=t.read(t.D/'BASELINE160_FIXED_IDENTITY.json');assert audit['status']=='PASS_SAVED_IDENTITY_NO_REPLAY'
    assert t.sha(t.R/'tools/baseline160_saved_audit_20261027.py')==audit['producer_sha256']
    row,prefix,_=load_saved(HISTORY);n=len(prefix['dates']);exp=t.Experiment()
    assert (t.L/'contexts/2026_confirmed_regime.npz').exists()
    _,_,calendar,off,full,f,long,ids=t.context(exp,VERSION,'2026')
    assert off==n-1 and n==2194 and str(full['dates'][n-1])=='2025-12-31' and str(full['dates'][-1])=='2026-10-12'
    with np.load(t.L/'contexts/2026_confirmed_regime.npz',allow_pickle=False) as z:targets=z['targets'].copy()
    assert ids==audit['inputs_forward'];np.testing.assert_array_equal(prefix['dates'],full['dates'][:n])
    fractions=np.asarray([x['long_fraction'] for x in prefix['risk']]);assert len(fractions)==n
    etf=list(full['codes']).index('0050');sources=source_bindings();_,patch=patched_source()
    if not PROOF.exists() and STATE.exists():
        previous=t.D/'BASELINE160_BOUNDARY_STATE.json'
        if not previous.exists():raise RuntimeError('Unbound partial endpoint state preserved')
        old=t.read(previous);assert old['state_sha256']==t.sha(STATE)
        assert old['parent_receipt_sha256']==t.sha(t.R/row['folder']/'receipt.json') and old['fixed_identity_sha256']==t.sha(t.D/'BASELINE160_FIXED_IDENTITY.json')
        for name,h in old['producer_sources'].items():
            if name not in ['CODE/continuation_engine_20261027.py','CODE/baseline160_continuation_20261027.py']:assert h==sources[name],name
        assert old['patch']['patched_function_sha256']==patch['patched_function_sha256']
        proof=dict(old,producer_sources=sources,patch=patch,previous_boundary_certificate_sha256=t.sha(previous),binding_repair='Runtime code/globalbindings and selectedpolicy/injectedstate guards added before economicexecution; original state/fraction certificate and patchedsimulationbody unchanged. No repeated endpoint reduction/accountsim.')
        t.put(PROOF,proof)
    if PROOF.exists():
        proof=t.read(PROOF);assert proof['producer_sources']==sources and proof['state_sha256']==t.sha(STATE)
        assert proof['parent_receipt_sha256']==t.sha(t.R/row['folder']/'receipt.json') and proof['fixed_identity_sha256']==t.sha(t.D/'BASELINE160_FIXED_IDENTITY.json')
    else:
        if STATE.exists():raise RuntimeError('Partial boundary state preserved; no blind rewrite')
        p3=p3_endpoint(f,long['ready'],fractions,etf,row['fingerprint']['recipe']);probe=probe_state(f,etf,n)
        assert p3['last_consumed_signal_index']==probe['last_consumed_signal_index']==n-2
        assert str(full['dates'][n-2])=='2025-12-30'
        STATE.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(STATE,**{k:probe[k] for k in ['restore','confirm','blocked','last_bad']})
        proof=dict(status='PASS_EXACT_BOUNDARY_CERTIFICATE_NO_HISTORICAL_ACCOUNT_REPLAY',parent_id=HISTORY,parent_receipt_sha256=t.sha(t.R/row['folder']/'receipt.json'),parent_payload_sha256=t.sha(t.L/'numerical'/(HISTORY+'.pkl')),fixed_identity_sha256=t.sha(t.D/'BASELINE160_FIXED_IDENTITY.json'),producer_sources=sources,state_sha256=t.sha(STATE),state_path=STATE.relative_to(t.R).as_posix(),prefix_rows=n,p3=p3,probe_restore_counts={str(v):int((probe['restore']==v).sum()) for v in np.unique(probe['restore'])},probe_confirm_counts={str(v):int((probe['confirm']==v).sum()) for v in np.unique(probe['confirm'])},last_consumed_signal_date=str(full['dates'][n-2]),last_completed_day=str(full['dates'][n-1]),first_new_day=str(full['dates'][n]),first_new_signal_day=str(full['dates'][n-1]),bank_cash=float(prefix['state']['bank_cash']),economic_cash=float(prefix['state']['economic_cash']),gross_pending=prefix['state']['pending'],historical_engine_calls=0,historical_planner_calls=0,historical_controller_decide_calls=0,prefix_feature_reductions='Probe lastbad/good-run closedform; P3 validates observed fraction transitions/counter including ready pauses; no portfolio/target replay',patch=patch,unsaved_inert_diagnostics='Planner ages/dailybuffers not claimedoriginal; aged_exit modes and changes forbidden; probe NAV reconstructed from savedpriorNAVs. Quality has no decision latch.',true_pit='UNKNOWN_UNCHANGED')
        t.put(PROOF,proof);t.note('B041 actualboundary certificate PASS: selected160x consumedj2192=2025-12-30, preservedlastday12/31; P3/probe state exactsource reduction,0historicalengine/Planner/controllerdecide calls. Book grosspending/now/contribution carried; no2026account run yet.')
    return dict(row=row,prefix=prefix,panel=full,targets=targets,f=f,long=long,calendar=calendar,proof=proof,ids=ids,etf=etf)


def controller_and_planner(bundle):
    b=bundle;row=b['row'];f=b['f'];panel=b['panel'];n=len(b['prefix']['dates'])
    base=t.TargetController(f,panel['codes'],row['fingerprint']['recipe'],b['long']['targets'],b['long']['ready'])
    base.current=b['proof']['p3']['current'];base.good=b['proof']['p3']['good']
    spec=importlib.util.spec_from_file_location('continuation_original_probe',t.R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
    probe=rules.Controller(base,dict(kind='probe',destination='cash'))
    with np.load(STATE,allow_pickle=False) as z:
        for key in ['restore','confirm','blocked']:setattr(probe,key,z[key].copy())
    probe.nav=list(np.r_[b['prefix']['initial_nav'],b['prefix']['nav'][:-1]])
    assert len(probe.nav)==n
    stock=np.zeros(panel['close'].shape,np.uint8);market=np.zeros(len(stock),bool)
    for day in range(len(stock)):
        _,labels=t.classify(f,day-1,b['etf']);stock[day]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0);market[day]=t.market_allowed(f,day-1,b['etf'])
    ctrl=StrongRecycleController(probe,stock,market,b['etf'])
    original=t.IntegrationPlanner(panel['codes'],row['fingerprint']['applied_policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
    assert original.modes=={'ranked_cash'} and original.changes==dict(kind='ticket_quota',sell_tickets=6)
    assert 'aged_exit' not in original.modes and original.changes.get('kind')!='aged_exit'
    planner=t.frozen_quality(True)(original,stock,panel['dates'],first_only=True)
    return ctrl,planner


def case(which):
    if which not in ['strategy','benchmark']:raise ValueError('Declared pair only')
    return dict(task=t.D.name,version=VERSION if which=='strategy' else 'same_engine_0050_buy_hold',period='continuous2026',path='OHLC',bps=35,initial_capital=1000000,funding='preopen',ticket_cap=15,continued_from=HISTORY if which=='strategy' else BENCHMARK)


def year_view(r,n,prefix):
    out={k:v[n:] if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(r['dates']) else v for k,v in r.items()}
    out['initial_nav']=float(prefix['nav'][-1])
    for key in ['orders','fills','holdings','settlements','risk']:out[key]=[x for x in r[key] if x['date']>str(prefix['dates'][-1])]
    out['stock_contribution']={k:r['stock_contribution'][k]-prefix['stock_contribution'][k] for k in r['stock_contribution']}
    out['attribution_residual']=float(out['nav'][-1]-out['initial_nav']-sum(out['stock_contribution'].values()))
    out['metrics']=t.rt.performance(out['dates'],out['nav'],out['initial_nav'],initial_date=str(prefix['dates'][-1]))
    return out


def run_one(which,b):
    declaration=t.read(t.D/'BATCH_042.json');assert declaration['max_new_strategy_continuations']==declaration['max_new_benchmark_continuations']==1
    assert declaration['producer_sources']==source_bindings() and declaration['boundary_sha256']==t.sha(PROOF)
    c=case(which);prior=t.completed(c)
    if prior is not None:print('REUSE',prior['id'],flush=True);return prior
    if which=='strategy':parent,prefix=b['row'],b['prefix'];raw=b['targets'];cfg=parent['fingerprint']['settings']['cfg']
    else:
        parent,prefix=benchmark_prefix(b['panel']['codes']);raw=np.zeros_like(b['targets']);raw[:,b['etf']]=1.;cfg=parent['fingerprint']['settings']['cfg']
    n=len(prefix['dates']);np.testing.assert_array_equal(prefix['dates'],b['panel']['dates'][:n]);assert n==2194
    key=t.keyfor(c);payload=t.L/'numerical'/(key+'.pkl');started=t.L/'started'/(key+'.json');folder=t.L/'wallets'/key
    fp=dict(case=c,producer_sources=source_bindings(),parent_receipt_sha256=t.sha(t.R/parent['folder']/'receipt.json'),parent_fingerprint=parent['fingerprint'],inputs=b['ids'],fixed_identity_sha256=t.sha(t.D/'BASELINE160_FIXED_IDENTITY.json'),boundary_sha256=t.sha(PROOF),declaration_sha256=t.sha(t.D/'BATCH_042.json'),year_start_nav=float(prefix['nav'][-1]),cutoff='2026-10-12',initial_capital=1000000,actual_fee=.0035,settings=parent['fingerprint']['settings'],state_mode='Exactsavedaccountstate pluscertifieddecisionstate; immutablehistoryprefix reused, only1862026rows simulated',historical_rows_simulated=0,financial_source='ORIGINAL_UNCHANGED_NO_SOURCE_EXCEPTION_REUSE',source_bias='Exposed2026/path-continuation explicitlyauthorized; not newOOS')
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['case']==c and saved['fingerprint']==fp;r=saved['result'];seconds=saved['seconds']
    else:
        if started.exists() or folder.exists():raise RuntimeError('Existing continuation attempt without durablepayload; preserve/no blind retry')
        ctrl,planner=controller_and_planner(b) if which=='strategy' else (None,None)
        for name,h in source_bindings().items():
            if name in ['CODE/baseline160_continuation_20261027.py','CODE/continuation_state_20261027.py','CODE/continuation_engine_20261027.py']:
                q=t.D/'PRODUCER_SOURCE'/(Path(name).stem+'_'+h[:12]+'.py')
                if not q.exists():q.write_bytes((t.R/name).read_bytes())
        t.put(started,dict(status='STARTED_NO_RETRY',case=c,fingerprint=fp,started_at=time.time()));t.note('STARTED B042 '+which+' continuation id'+key+'; saved2194historicalrows reused, only186newyearrows, nofresh/sourcecorrection replay.')
        certificate=None
        if which=='strategy':
            with np.load(STATE,allow_pickle=False) as z:certificate=dict(b['proof'],**{k:z[k].copy() for k in ['restore','confirm','blocked']})
        tick=time.monotonic();r=continue_account(b['panel'],raw,.0035,cfg,b['calendar'],prefix,controller=ctrl,planner=planner,state_certificate=certificate);seconds=time.monotonic()-tick
        if ctrl is not None:assert len(ctrl.daily)==len(b['panel']['dates'])-n
        payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(case=c,result=r,seconds=seconds,fingerprint=fp),protocol=pickle.HIGHEST_PROTOCOL))
    t.rt.ledger_storage.OUT=t.L.resolve()
    if not (folder/'COMPLETE.json').exists():folder.mkdir(parents=True,exist_ok=True);t.rt.save_result(r,folder,fp,'continuous2026')
    y=year_view(r,n,prefix);metrics=t.rt.ledger_storage.metric(r);ym=t.rt.ledger_storage.metric(y)
    t.rt.write(folder/'metrics_continuous2026.json',ym);t.rt.write(folder/'CONTINUATION_EXECUTION.json',r['continuation_execution'])
    complete=t.read(folder/'COMPLETE.json');complete['files']={p.name:t.sha(p) for p in folder.iterdir() if p.is_file() and p.name not in ['COMPLETE.json','receipt.json']};t.rt.write(folder/'COMPLETE.json',complete)
    dest=t.D/'ledgers'/key;dest.mkdir(parents=True,exist_ok=True)
    row=dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),fingerprint=fp,metrics=metrics,metrics_continuous2026=ym,annual=r['metrics']['annual_returns'],wins=9 if which=='strategy' else None,seconds=seconds,parent_id=parent['id'],target_met=False,goal_result='USER_SELECTED_NEXT_STAGE_CONTINUATION_NOT_FRESH_DIAGNOSTIC',files={p.name:t.sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'})
    for year in map(str,range(2017,2026)):assert row['annual'][year]==parent['annual'][year]
    assert ym['total_return']==row['annual']['2026']
    t.put(folder/'receipt.json',row)
    for p in folder.iterdir():
        if p.is_file():
            q=dest/p.name
            if q.exists():assert t.sha(q)==t.sha(p)
            else:shutil.copyfile(p,q)
    idx=t.read(t.D/'LEDGER_INDEX.json');assert not any(x['id']==key for x in idx['accounts']);idx['accounts'].append(dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),receipt_sha256=t.sha(dest/'receipt.json')));t.put(t.D/'LEDGER_INDEX.json',idx)
    t.put(t.D/('CONTINUATION_RESULT_'+which.upper()+'.json'),row);t.note('DONE B042 '+which+' id'+key+' truecumulative'+str(metrics['asset_multiple'])+' continuous2026return'+str(ym['total_return'])+' historicalreplay0; fresh/sourcecorrectedmetrics separate.')
    print(dict(which=which,id=key,cumulative_multiple=metrics['asset_multiple'],continuous2026_return=ym['total_return'],seconds=seconds),flush=True);return row


if __name__=='__main__':
    b=prepare()
    if '--prepare' not in sys.argv:
        for which in ['strategy','benchmark']:run_one(which,b)
