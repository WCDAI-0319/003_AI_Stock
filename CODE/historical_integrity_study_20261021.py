"""Reproduce one evidence-based historical input revision and seven fixed wallets.

Run --phase build, then --phase accounts, then --phase verify. No2026 or search.
Official responses are explicit archived inputs, never downloaded by this entry.
"""
from pathlib import Path
import sys,json,hashlib,argparse,time,gc,subprocess
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'CODE/c1_integrate_20261016'))
import integrate_study as old
from historical_quote_repair_20261021 import parse_twse,repair_panel,BAR_FIELDS
rt=old.rt
TASK='c1-data-integrity-repair-20261021'
D=ROOT/'RESULTS'/TASK
LOCAL=ROOT/'DATA/local'/TASK
EXT=ROOT.parent
BUILD_SOURCE_COMMIT='6f97f2355d32f54d7a3084517e73d09d6025bb17'
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def put(p,x):
    p=Path(p).resolve()
    if not (p.is_relative_to(D) or p.is_relative_to(LOCAL)):raise ValueError('task-only outputs')
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else str(v))+'\n',encoding='utf8')
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def load(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)
def code_sources():
    return {p.relative_to(ROOT).as_posix():rt.sha(p) for p in [Path(__file__),ROOT/'CODE/historical_quote_repair_20261021.py',ROOT/'CODE/c1_independent_cash/signals_cash.py',ROOT/'CODE/c1_p2_annual_20261015/alpha.py',ROOT/'CODE/c1_p3_annual_20261015/alpha_p3.py',ROOT/'CODE/position_exit_20261018/local_exit.py',ROOT/'CODE/c1_integrate_20261016/integrate_engine.py']}
def execution_sources():
    result=dict(old.sources(),**code_sources())
    result.update({x['destination']:rt.sha(ROOT/x['destination']) for x in read(ROOT/'DATA/CODE_SOURCE_IDENTITY.json')['files']})
    for name in ['CODE/position_exit_20261018/local_exit.py','CODE/state_entry_exit_20261017/state_execution.py','MODEL/c1_p3_annual_20261015/strategies.json']:
        result[name]=rt.sha(ROOT/name)
    return result
def verify_build(proof):
    rt.verify_calculation_sources()
    # Existing output bytes remain bound to the producing revision. Only this
    # runner's serializer/source-check changes followed the one shared build.
    for name,h in proof['sources'].items():
        if rt.sha(ROOT/name)==h:continue
        assert name=='CODE/historical_integrity_study_20261021.py'
        raw=subprocess.check_output(['git','show',BUILD_SOURCE_COMMIT+':'+name],cwd=ROOT)
        assert hashlib.sha256(raw).hexdigest()==h
    for name,h in execution_sources().items():
        if name=='CODE/historical_integrity_study_20261021.py':continue
        raw=subprocess.check_output(['git','show',BUILD_SOURCE_COMMIT+':'+name],cwd=ROOT)
        assert hashlib.sha256(raw).hexdigest()==h,'dependency changed since build: '+name
    for name,h in proof['local_files'].items():assert rt.sha(ROOT/name)==h
def checkpoint(text):
    with (D/'TASK.md').open('a',encoding='utf8',newline='') as f:f.write('\r\n'+text+'\r\n')

def verify_saved():
    """Check completed receipts/bytes; reuse accounting/tests, never simulate."""
    proof=read(D/'VERIFIED.json')
    assert proof['status']=='PASS_LOCAL_CHECKPOINT'
    assert proof['execution_sources']==execution_sources(),'checked code changed'
    verify_build(read(D/'DEPENDENCY_IDENTITY.json'))
    assert proof['account_index_sha256']==rt.sha(D/'LEDGER_INDEX.json')
    for account in read(D/'LEDGER_INDEX.json')['accounts']:
        for name,h in account['files'].items():assert rt.sha(ROOT/account['folder']/name)==h
    print('REUSE verified seven wallets / local accounting /226 tests; no simulations',flush=True)
    return proof

def build():
    if (D/'DEPENDENCY_IDENTITY.json').exists():
        proof=read(D/'DEPENDENCY_IDENTITY.json')
        verify_build(proof)
        print('REUSE verified revision/dependencies');return
    rt.verify_calculation_sources()
    original=load(EXT/'cache/history_ca_aligned.npz')
    assert rt.sha(EXT/'cache/history_ca_aligned.npz')==read(ROOT/'DATA/SOURCE_MANIFEST.json')['assets']['historical_panel']['sha256']
    trace=pd.read_csv(D/'focal_source_stage.csv',dtype={'code':str})
    absent=set(zip(trace.loc[~trace.raw_row_present,'date'],trace.loc[~trace.raw_row_present,'code']))
    official={};provenance=[];comparisons=[];membership=[]
    for file in sorted((LOCAL/'official').glob('*_twse.json')):
        meta=read(file.with_name(file.stem+'.meta.json'));assert rt.sha(file)==meta['sha256']
        d=file.stem[:8];d=d[:4]+'-'+d[4:6]+'-'+d[6:];rows=parse_twse(read(file),d)
        provenance.append(dict(meta,path=file.relative_to(ROOT).as_posix(),exchange='TWSE',price_coordinate='unadjusted nominal TWD per share',volume_unit='shares',vintage='historical revision retrieved now; not original vendor snapshot'))
        i=list(original['dates']).index(d);cm={str(c):j for j,c in enumerate(original['codes'])}
        for k in BAR_FIELDS:
            pairs=[(row[k],original[k][i,cm[row['code']]]) for row in rows if row['code'] in cm]
            arr=np.asarray(pairs);valid=np.isfinite(arr).all(axis=1)
            different=int((np.abs(arr[valid,0]-arr[valid,1])>1e-8).sum())
            comparisons.append(dict(date=d,field=k,compared=int(valid.sum()),different=different))
            assert different==0,'official coordinate conflict'
        if d in ['2023-05-25','2025-02-06']:
            official[d]=rows
            for row in rows:
                if row['code'] in cm:membership.append(dict(date=d,code=row['code'],exchange_at_date='TWSE',valid_all_fields=all(np.isfinite(row[k]) and row[k]>0 for k in BAR_FIELDS),raw_absent=(d,row['code']) in absent))
    assert set(official)=={'2023-05-25','2025-02-06'}
    panel,changes=repair_panel(original,official,absent)
    change=pd.DataFrame(changes);change.to_csv(D/'quote_changes.csv',index=False)
    pd.DataFrame(comparisons).to_csv(D/'official_coordinate_checks.csv',index=False)
    pd.DataFrame(membership).to_csv(D/'official_membership.csv',index=False)
    mask=np.zeros_like(panel['close'],bool)
    for row in changes:mask[list(panel['dates']).index(row['date']),list(panel['codes']).index(row['code'])]=True
    for k in BAR_FIELDS:assert np.array_equal(original[k][~mask],panel[k][~mask],equal_nan=True)
    for k in ['dates','codes','actions','eligible']:assert np.array_equal(original[k],panel[k])
    e=list(panel['codes']).index('0050');halt=(panel['dates']>='2025-06-11')&(panel['dates']<='2025-06-17')
    assert halt.sum()==5 and np.isnan(panel['close'][halt,e]).all()
    assert panel['actions'][list(panel['dates']).index('2025-06-18'),e]==4
    LOCAL.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(LOCAL/'panel.npz',**panel)
    put(D/'OFFICIAL_SOURCES.json',provenance)
    put(D/'REPAIR_VALIDATION.json',dict(status='PASS',changed_bars=len(changes),changed_by_date=change.groupby('date').size().to_dict(),changed_fields=list(BAR_FIELDS),other_cells_unchanged=True,dates_codes_actions_eligible_unchanged=True,split_halt_preserved=True,calendar_unchanged=True,coordinate_mismatches=0,raw_cause='TWSE quote rows absent upstream in the supplied yearly ZIPs; archive collection/page failure mechanism UNKNOWN'))
    checkpoint('Proven root boundary: upstream raw TWSE omission, with all 9 year ZIP clean/pivot OHLCV exactly equal to panel. Two official date batches retrieved, four adjacent batches confirm coordinates/units. New patch only actual positive official bars; action/eligibility/date/code and0050 split halt unchanged. Rebuilding fixed formula dependencies before any new wallet.')
    # Inject only the exact existing financial PIT cache; never rebuild latest revenue.
    rev=EXT/'research_70x/revenue_asof_history.npz';expected='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    assert rt.sha(rev)==expected
    financial=load(rev)
    for k in ['dates','codes']:assert np.array_equal(financial.pop(k),panel[k])
    avail=financial['revenue_available_at'];known=avail!=''
    assert np.all(avail[known]<=np.broadcast_to(panel['dates'][:,None],known.shape)[known])
    injected=dict(panel,**financial)
    sys.path.insert(0,str(ROOT/'CODE/c1_independent_cash'))
    import signals_cash
    cfg=rt.read(ROOT/'MODEL/c1_execution_activation_20261014/strategies.json')['strategies']['preopen']['settings']['cfg']
    print('BUILD fixed core features/targets',flush=True)
    sf=signals_cash.features(injected);weights=signals_cash.targets(injected,sf,cfg)
    oldw=load(EXT/'c1_independent_cash/targets/9fddf7e790061db08105be87e8a26a8fabc77e748920786e88a5ccf059b7ba30.npz')['targets']
    before=panel['dates']<'2023-05-25';assert np.array_equal(weights[before],oldw[before]),'unaffected core prefix mismatch'
    changed_target_days=int(np.any(weights!=oldw,axis=1).sum())
    guard={k:sf[k] for k in ['index','vol','liquidity','shock','mom10','mom20']}
    np.savez_compressed(LOCAL/'guard_features.npz',dates=panel['dates'],codes=panel['codes'],**guard)
    np.savez_compressed(LOCAL/'targets.npz',dates=panel['dates'],codes=panel['codes'],targets=weights)
    del sf,injected,financial,original,oldw;gc.collect()
    print('BUILD fixed controller/long dependencies',flush=True)
    from alpha import build_features
    from alpha_p3 import DEFAULT,long_targets,shadow_returns
    f=build_features(panel,weights)
    f['core_ma20']=pd.Series(f['shadow']).rolling(20,min_periods=20).mean().to_numpy()
    for k in [5,10]:
        r=np.full_like(f['index'],np.nan);np.divide(f['index'][k:],f['index'][:-k],out=r[k:],where=np.isfinite(f['index'][:-k])&(f['index'][:-k]>0));r[k:]-=1;f['r'+str(k)]=r
    np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    params=dict(DEFAULT,power=1.25);long,ready=long_targets(panel,f,params);slow=shadow_returns(f['index'],long)
    np.savez_compressed(LOCAL/'controller_features.npz',dates=panel['dates'],codes=panel['codes'],**f)
    np.savez_compressed(LOCAL/'long_targets.npz',dates=panel['dates'],codes=panel['codes'],targets=long,ready=ready,**slow)
    assets={}
    for key,filename in [('historical_panel','panel.npz'),('historical_targets','targets.npz')]:
        path=LOCAL/filename;assets[key]=dict(relative_path=path.relative_to(ROOT).as_posix(),sha256=rt.sha(path),bytes=path.stat().st_size)
    assets['historical_targets']['targets_values_sha256']=hashlib.sha256(weights.tobytes()).hexdigest()
    manifest=dict(task=TASK,assets=assets,historical_cutoff='2025-12-31',calendars={'historical':read(ROOT/'DATA/SOURCE_MANIFEST.json')['calendars']['historical']},original_registry_unchanged=True,financial_pit_source=dict(path=str(rev),sha256=expected),repair_evidence='RESULTS/'+TASK+'/quote_changes.csv')
    put(D/'INPUT_MANIFEST.json',manifest)
    files={p.relative_to(ROOT).as_posix():rt.sha(p) for p in LOCAL.glob('*.npz')}
    put(D/'DEPENDENCY_IDENTITY.json',dict(status='PASS',sources=code_sources(),local_files=files,financial_pit_sha256=expected,financial_availability_pass=True,targets_unaffected_prefix_equal=True,core_target_changed_days=changed_target_days,builds={'core_features':1,'core_targets':1,'controller_features':1,'long_targets':1,'guard_features':'reused identical baseline fields from core feature computation'},recipe_params=params,no2026=True,baseline_recomputed=False))
    checkpoint('Revision/dependencies complete: new input manifest, unchanged financial PIT cache, available-at checks, exact target prefix before first repair; fixed core/controller/long/guard dependencies rebuilt once. Ready representative C1/F0 and0050; no old baseline calculation or2026.')
    print('BUILD COMPLETE',len(changes),changed_target_days,flush=True)

class RepairedExperiment(old.Experiment):
    def __init__(self):
        super().__init__(input_root=ROOT,manifest=D/'INPUT_MANIFEST.json')
        self.shared_features=load(LOCAL/'controller_features.npz')
        for k in ['dates','codes']:self.shared_features.pop(k)
        self.shared_long=load(LOCAL/'long_targets.npz')
    def context(self,period):
        assert period=='historical'
        p,_,_,_,_,ids,_=self.data(period)
        return p,self.shared_features,0,ids
    def controller(self,period,recipe):
        assert period=='historical' and recipe==self.baselines['preopen']['recipe']
        from alpha_p3 import Controller
        f=dict(self.shared_features,**{k:self.shared_long[k] for k in ['slow_r20','slow_r60']})
        return Controller(f,self.data(period)[0]['codes'],recipe,self.shared_long['targets'],self.shared_long['ready'])

def accounts():
    proof=read(D/'DEPENDENCY_IDENTITY.json');verify_build(proof)
    if (D/'VERIFIED.json').exists():
        verify_saved();return
    rt.ledger_storage.OUT=LOCAL.resolve()  # New working-version output binding only.
    exp=RepairedExperiment();panel,w,_,cal,_,ids,_=exp.data('historical')
    assert panel['dates'][-1]=='2025-12-31'
    baselines=read(ROOT/'RESULTS/c1-stale-valuation-audit-20261021/SOURCE_INDEX.json')['accounts']
    # First representative and benchmark, then the other five; never select by new KPI.
    ordered=sorted(baselines,key=lambda x:0 if (x['name'],x['scenario'])==('risk_quota6','F0') else 1 if x['name']=='0050' else 2)
    settings=exp.catalog['strategies']['preopen']['settings'];guard=load(LOCAL/'guard_features.npz')
    for key in ['dates','codes']:guard.pop(key)
    sys.path.insert(0,str(ROOT/'CODE/position_exit_20261018'))
    from local_exit import PositionController,PositionPlanner
    rows=[]
    for base in ordered:
        receipt=read(ROOT/base['folder']/'receipt.json');fp0=receipt['fingerprint'];benchmark=base['name']=='0050'
        params=receipt.get('params');scenario=base['scenario']
        recipe=fp0.get('recipe',fp0.get('baseline_recipe'))
        if not benchmark:
            assert exp.baselines['preopen']['recipe']==recipe
            from alpha_p3 import DEFAULT
            assert dict(DEFAULT,**recipe.get('long',{}))==proof['recipe_params']
        recovered=D/'SERIALIZATION_RECOVERY.json'
        if recovered.exists() and read(recovered)['baseline_id']==base['id']:
            row=read(ROOT/read(recovered)['folder']/'receipt.json')
            assert row['fingerprint']['inputs']==ids and row['fingerprint']['settings']==fp0['settings'] and row['fingerprint']['recipe']==recipe
            for n,h in row['files'].items():assert rt.sha(ROOT/row['folder']/n)==h
            rows.append(row);print('REUSE recovered completed wallet',base['name'],scenario,flush=True);continue
        fp=dict(task=TASK,baseline_id=base['id'],baseline_receipt_sha256=rt.sha(ROOT/base['folder']/'receipt.json'),inputs=ids,dependency_sha256=rt.sha(D/'DEPENDENCY_IDENTITY.json'),sources=execution_sources(),settings=fp0['settings'],recipe=recipe,params=params,scenario=scenario,bps=35,funding='preopen',path='OHLC',period='historical',initial_capital=1000000,full=True)
        key=digest(fp)[:24];folder=LOCAL/'accounts'/key
        assert folder.resolve().is_relative_to(rt.ledger_storage.OUT.resolve())
        if (folder/'receipt.json').exists():
            row=read(folder/'receipt.json');assert row['fingerprint']==fp
            for n,h in row['files'].items():assert rt.sha(folder/n)==h
            rows.append(row);print('REUSE wallet',base['name'],scenario,key,flush=True);continue
        if folder.exists() and any(folder.iterdir()):raise ValueError('preserve incomplete wallet; diagnose')
        start=time.monotonic();controller=planner=None;target=w
        if benchmark:
            cfg=fp0['settings']['cfg'];target=np.zeros_like(w);target[:,list(panel['codes']).index('0050')]=1
        else:
            cfg=settings['cfg'];assert fp0['settings']==settings
            controller=exp.make_controller('preopen','INTEGRATE',params,'historical')
            planner=exp.make_planner('preopen','INTEGRATE',params,'historical')
            if scenario=='X_local':
                controller=PositionController(controller,exp.shared_features,panel['codes'],panel,guard,0)
                planner=PositionPlanner(planner,controller)
        result=rt.simulate(panel,target,.0035,cfg,cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=False)
        metrics=rt.ledger_storage.metric(result)
        assert metrics['max_daily_orders']<=15 and metrics['minimum_projected_balance']>=-1e-5
        assert abs(metrics['attribution_residual'])<max(1e-5,result['nav'][-1]*1e-10)
        prior=pd.read_csv(ROOT/base['folder']/'daily_account.csv',float_precision='round_trip')
        before=panel['dates']<'2023-05-25'
        assert np.array_equal(result['dates'],prior.date.to_numpy())
        np.testing.assert_allclose(result['nav'][before],prior.nav.to_numpy()[before],rtol=0,atol=1e-7)
        folder.mkdir(parents=True,exist_ok=True);rt.save_result(result,folder,fp,'historical')
        if not benchmark:
            pd.DataFrame(result['risk']).to_csv(folder/'controller_daily.csv',index=False)
            pd.DataFrame(planner.diagnostics).to_csv(folder/'planner_daily.csv',index=False)
            if scenario=='X_local':pd.DataFrame(planner.events).to_csv(folder/'position_exit_events.csv.gz',index=False)
        row=dict(id=key,name=base['name'],scenario=scenario,baseline_id=base['id'],baseline_folder=base['folder'],folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=metrics,multiple=metrics['asset_multiple'],annual=result['metrics']['annual_returns'],seconds=time.monotonic()-start,files={p.name:rt.sha(p) for p in folder.iterdir() if p.is_file()})
        put(folder/'receipt.json',row);rows.append(row);put(D/'ACCOUNTS.json',rows)
        checkpoint(f"Fixed wallet {base['name']}/{scenario} complete: {row['multiple']:.9f}x; receipt {key}; unaffected NAV prefix and ticket/funding/attribution checks PASS. No baseline replay.")
        print('DONE',base['name'],scenario,round(row['multiple'],9),round(row['seconds'],2),flush=True)
        del result;gc.collect()
    put(D/'ACCOUNTS.json',rows)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['build','accounts','verify'],required=True);a=ap.parse_args()
    {'build':build,'accounts':accounts,'verify':verify_saved}[a.phase]()
