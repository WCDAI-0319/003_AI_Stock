"""Same-TASK bounded allocation study; stable cases cannot reopen from metadata."""
from pathlib import Path
import sys,json,hashlib,time,pickle,gc
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
from rotation_economics_20261022 import anchor_targets,core_shadow
from repaired_inputs_20261021 import Experiment,rt,old
import repaired_research_study_20261021 as prior
from repaired_baseline_20261021 import validate_cached_files,historical_rank,research_policy
from local_exit import PositionController,PositionPlanner
from alpha_p3 import Controller as TargetController
TASK='c1-autonomous-roadmap-20261021';D=ROOT/'RESULTS'/TASK;L=ROOT/'DATA/local'/TASK
P=ROOT/'RESULTS/c1-capital-utilization-20261021'
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,x):
    p=Path(p).resolve()
    if not (p.is_relative_to(D) or p.is_relative_to(L)):raise ValueError('same task output only')
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else str(v))+'\n',encoding='utf8')
def checkpoint(x):
    with (D/'TASK.md').open('a',encoding='utf8') as f:f.write('\n'+x+'\n')
def sources():
    out=prior.sources()
    for n in ['CODE/rotation_economics_20261022.py','CODE/rotation_study_20261022.py'] :out[n]=sha(ROOT/n)
    return out
def refs(period):
    out=[]
    for a in read(P/'LEDGER_INDEX.json')['accounts']:
        if a['period']==period and not a['mechanisms']:
            row=read(ROOT/a['folder']/'receipt.json')
            out.append(dict(row,**{k:a[k] for k in ['id','name','scenario','period','folder']},reused=True))
    return out
def science_case(period,scenario,mechanism,path='OHLC',bps=35,name='risk_quota6'):
    return dict(task=TASK,period=period,scenario=scenario,mechanism=mechanism,path=path,bps=bps,name=name)
def casekey(case):return hashlib.sha256(json.dumps(case,sort_keys=True).encode()).hexdigest()[:24]
def completed(case):
    key=casekey(case)
    for folder in [L/'wallets'/key,D/'ledgers'/key]:
        if not (folder/'receipt.json').exists():continue
        row=read(folder/'receipt.json');assert row['case']==case
        validate_cached_files(folder,row['files']);return row
    # A published scientific identity cannot be recreated just because its
    # ignored working cache or even the receipt copy was removed.
    index=D/'LEDGER_INDEX.json'
    if index.exists() and any(a['id']==key and not a.get('reused',False) for a in read(index)['accounts']):
        raise RuntimeError('Missing receipt for published completed case; restore exact bytes, no simulation: '+key)
    return None
def may_start(case):
    """Science identity precedes fingerprint/source/version processing."""
    if completed(case) is not None:return False
    key=casekey(case)
    if (L/'numerical'/(key+'.pkl')).exists():return False
    if (L/'started'/(key+'.json')).exists() or (L/'wallets'/key).exists():
        raise RuntimeError('Started case without durable numerical payload; preserve, no automatic retry: '+key)
    return True

class Shared:
    def __init__(self):self.exp=Experiment();self.contexts={}
    def context(self,period,mode):
        key=(period,mode)
        if key in self.contexts:return self.contexts[key]
        exp=self.exp;panel,raw,_,cal,off,ids,_=exp.data(period);full,f,_,_=exp.features(period)
        exp.controller(period,exp.baselines['preopen']['recipe']);long=exp.lcache[period]
        whole=raw if period=='historical' else np.concatenate([exp.data('historical')[1],raw[1:]])
        for n,v in core_shadow(f['index'],whole).items():np.testing.assert_allclose(v,f[n],rtol=1e-12,atol=1e-12,equal_nan=True)
        changed=whole.copy() if mode=='native_baseline' else anchor_targets(whole,f['index'],mode=='core_membership_drift')
        newf=dict(f,**core_shadow(f['index'],changed))
        # Prefix invariance is checked at two predetermined cuts, no retuning.
        for cut in [min(700,len(whole)),min(1700,len(whole))]:
            prefix=whole[:cut] if mode=='native_baseline' else anchor_targets(whole[:cut],f['index'][:cut],mode=='core_membership_drift')
            assert np.array_equal(changed[:cut],prefix)
        folder=L/'contexts';folder.mkdir(parents=True,exist_ok=True)
        path=folder/(period+'_'+mode+'.npz')
        if path.exists():
            with np.load(path,allow_pickle=False) as z:
                assert np.array_equal(changed,z['targets'])
                for n,v in core_shadow(f['index'],changed).items():np.testing.assert_array_equal(v,z[n])
        else:np.savez_compressed(path,dates=full['dates'],codes=full['codes'],targets=changed,**core_shadow(f['index'],changed))
        identity=dict(parent_inputs=ids,dependency_proof=sha(ROOT/'RESULTS/c1-repaired-baseline-research-20261021/INPUT_DEPENDENCY.json'),
            generated_context_path=path.relative_to(ROOT).as_posix(),generated_context_sha256=sha(path),mode=mode,
            raw_membership_exact=True,raw_exposure_exact=True,prefix_causal=True,shadow_dependency_updated=True)
        self.contexts[key]=(panel,changed[off:],cal,off,full,newf,long,identity)
        catalog=read(D/'INPUT_DEPENDENCIES.json') if (D/'INPUT_DEPENDENCIES.json').exists() else {}
        catalog.update({p+' / '+m:v[-1] for (p,m),v in self.contexts.items()})
        put(D/'INPUT_DEPENDENCIES.json',catalog)
        return self.contexts[key]

def run(shared,case):
    row=completed(case)
    if row is not None:print('REUSE',casekey(case),'zero simulations',flush=True);return row
    allowed=may_start(case);key=casekey(case);folder=L/'wallets'/key;payload=L/'numerical'/(key+'.pkl')
    period=case['period'];scenario=case['scenario'];mode=case['mechanism']
    reference=next(a for a in refs(period) if a['name']==case['name'] and a['scenario']==scenario)
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['fingerprint']['case']==case
        r=saved['result'];traces=saved['traces'];fp=saved['fingerprint'];seconds=saved['seconds']
        print('RECOVER durable numerical payload',key,'zero simulations',flush=True)
    else:
        assert allowed
        coremode=mode.split('+')[0]
        panel,w,cal,off,full,f,long,identity=shared.context(period,coremode)
        exp=shared.exp;settings=exp.catalog['strategies']['preopen']['settings'];assert settings==reference['fingerprint']['settings']
        recipe=exp.baselines['preopen']['recipe']
        base=TargetController({k:v[off:] for k,v in f.items()},panel['codes'],recipe,long['targets'][off:],long['ready'][off:])
        # Existing probe/cash implementation and hard guard classes unchanged.
        params=reference['fingerprint']['params']
        assert params['risk']=='probe'
        controller=old.frcs.Controller(base,dict(kind='probe',destination='cash'))
        planner=exp.make_planner('preopen','INTEGRATE',params,period)
        if '+deadband' in mode:planner.policy=research_policy(planner.policy,'deadband')
        if '+cash_bridge' in mode:
            controller=prior.BridgeController(controller,f,off,list(panel['codes']).index('0050'))
        rawplanner=planner
        if scenario=='X_local':
            controller=PositionController(controller,f,panel['codes'],full,exp.guard(period),off)
            planner=PositionPlanner(planner,controller)
        fp=dict(case=case,inputs=identity,settings=settings,recipe=recipe,params=params,
            declaration_sha256=sha(D/('ROUND3_DECLARATION.json' if case['path']=='OLHC' or mode=='native_baseline' else 'ROUND1_DECLARATION.json' if mode in ['core_membership_anchor','core_membership_drift'] and case['name']=='risk_quota6' else 'ROUND2_DECLARATION.json')),reference_id=reference['id'],reference_receipt_sha256=sha(ROOT/reference['folder']/'receipt.json'),
            initial_capital=1000000,funding='preopen',ticket_cap=15,producer_sources=sources())
        if period=='2026':fp['historical_freeze_sha256']=sha(D/'HISTORICAL_FREEZE.json')
        rt.ledger_storage.OUT=L.resolve();rt.ledger_storage.write(L/'SERIALIZER_PROBE.json',dict(task=TASK,status='PASS'))
        put(L/'started'/(key+'.json'),dict(status='STARTED_NO_RETRY',case=case,fingerprint=fp))
        start=time.monotonic()
        r=rt.simulate(panel,w,case['bps']/10000,settings['cfg'],cal,path=case['path'],funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,
            controller=controller,planner=planner,record_ledgers=True,allow_forward=period=='2026')
        if period=='2026':r=rt.trim_year(r)
        seconds=time.monotonic()-start
        traces=dict(controller=r['risk'],planner=rawplanner.diagnostics,events=getattr(planner,'events',[]),study=getattr(planner,'study_daily',[]))
        payload.parent.mkdir(parents=True,exist_ok=True)
        payload.write_bytes(pickle.dumps(dict(fingerprint=fp,result=r,traces=traces,seconds=seconds),protocol=pickle.HIGHEST_PROTOCOL))
    metrics=rt.ledger_storage.metric(r)
    assert metrics['max_daily_orders']<=15 and metrics['minimum_projected_balance']>=-1e-5
    assert abs(metrics['attribution_residual'])<max(1e-5,r['nav'][-1]*1e-10)
    rt.ledger_storage.OUT=L.resolve();folder.mkdir(parents=True,exist_ok=True)
    rt.save_result(r,folder,fp,period)
    for name,field in [('controller_daily.csv','controller'),('planner_daily.csv','planner'),('position_exit_events.csv.gz','events'),('study_daily.csv','study')]:
        if len(traces[field]):pd.DataFrame(traces[field]).to_csv(folder/name,index=False)
    comp=read(folder/'COMPLETE.json');comp['files']={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name not in ['COMPLETE.json','receipt.json']}
    comp['transient_payload_outside_manifest']=True;put(folder/'COMPLETE.json',comp)
    row=dict(id=key,case=case,name=case['name'],scenario=scenario,mechanisms=[mode],period=period,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,
        metrics=metrics,multiple=metrics['asset_multiple'],annual=r['metrics']['annual_returns'],seconds=seconds,
        files={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'},reused=False)
    put(folder/'receipt.json',row)
    checkpoint(f"Unique {period}/{scenario}/{mode}/{case['path']} {key}: {row['multiple']:.9f}x; one numerical simulation, durable payload and full economic ledgers saved, {seconds:.3f}s. No old wallet replay.")
    print('DONE',period,scenario,mode,case['path'],round(row['multiple'],9),round(seconds,3),flush=True)
    del r;gc.collect();return row

def historical():
    declaration=read(D/'ROUND1_DECLARATION.json');rows=[];shared=None
    for mode in declaration['mechanisms']:
        for scenario in declaration['scenarios']:
            case=science_case('historical',scenario,mode)
            row=completed(case)
            if row is None:
                may_start(case)
                if shared is None:shared=Shared()
                row=run(shared,case)
            rows.append(row);put(D/'ROUND1_RESULTS.json',rows)
    bm=next(a for a in refs('historical') if a['name']=='0050')
    for r in rows:
        own=next(a for a in refs('historical') if a['name']=='risk_quota6' and a['scenario']==r['scenario'])
        r['wins']=sum(r['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
        bw=sum(own['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
        r['positive_vs_same_base']=r['wins']>bw or (r['wins']==bw and r['multiple']>own['multiple']+1e-9)
    put(D/'ROUND1_RESULTS.json',rows)
    print('ROUND1',[(r['scenario'],r['mechanisms'],r['wins'],r['multiple'],r['positive_vs_same_base']) for r in rows],flush=True)

if __name__=='__main__':
    import argparse
    sys.stdout.reconfigure(encoding='utf8');p=argparse.ArgumentParser();p.add_argument('--phase',choices=['round1','round2','round3','forward','verify'],default='round1');a=p.parse_args()
    if a.phase=='round1':historical()
    elif a.phase=='verify':
        rows=sum([read(D/(tag+'_RESULTS.json')) for tag in ['ROUND1','ROUND2','ROUND3']],[])
        if (D/'FORWARD_RESULTS.json').exists():rows+=read(D/'FORWARD_RESULTS.json')
        for r in rows:assert completed(r['case']) is not None
        print('PASS saved unique scientific receipts',len(rows),'zero simulations')
    elif a.phase=='forward':
        frozen=read(D/'HISTORICAL_FREEZE.json');rows=[];shared=None
        for item in frozen['selected_forward']:
            case=science_case('2026',item['scenario'],item['case']['mechanism'],name=item['name'])
            row=completed(case)
            if row is None:
                assert frozen['sources']==sources(),'Changed forward producer, do not recompute completed cases'
                may_start(case)
                if shared is None:shared=Shared()
                row=run(shared,case)
            rows.append(row);put(D/'FORWARD_PARTIAL.json',rows)
        put(D/'FORWARD_RESULTS.json',rows)
        print('FROZEN FORWARD',[(r['name'],r['mechanisms'],r['multiple']-1) for r in rows],flush=True)
    else:
        tag='ROUND2' if a.phase=='round2' else 'ROUND3'
        declaration=read(D/(tag+'_DECLARATION.json'));shared=None;rows=[]
        bm=next(a for a in refs('historical') if a['name']=='0050')
        for c in declaration['cases']:
            case=science_case('historical',c['scenario'],c['mechanism'],name=c['name'],path=c.get('path','OHLC'))
            row=completed(case)
            if row is None:
                may_start(case)
                if shared is None:shared=Shared()
                row=run(shared,case)
            own=next(a for a in refs('historical') if a['name']==row['name'] and a['scenario']==row['scenario'])
            row['wins']=sum(row['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
            bw=sum(own['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
            row['positive_vs_same_base']=row['wins']>bw or (row['wins']==bw and row['multiple']>own['multiple']+1e-9)
            rows.append(row);put(D/(tag+'_RESULTS.json'),rows)
        print(tag,[(r['name'],r['mechanisms'],r['wins'],r['multiple'],r['positive_vs_same_base']) for r in rows],flush=True)
