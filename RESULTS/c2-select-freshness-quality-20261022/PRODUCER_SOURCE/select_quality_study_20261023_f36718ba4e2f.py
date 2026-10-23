"""Historical-only bounded SELECT qualification; no forward data or execution path."""
from pathlib import Path
import sys,json,hashlib,pickle,time,gc,importlib.util
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
import repository_runtime as rt
sys.path.insert(0,str(ROOT/'CODE/c1_integrate_20261016'))
sys.path.insert(0,str(ROOT/'CODE/c1_p3_annual_20261015'))
from integration_planner import IntegrationPlanner
from alpha_p3 import Controller as TargetController
from select_quality_planner_20261023 import QualityPlanner
from repaired_baseline_20261021 import validate_cached_files
TASK='c2-select-freshness-quality-20261022';D=ROOT/'RESULTS'/TASK;L=ROOT/'DATA/local'/TASK
P=ROOT/'RESULTS/c1-autonomous-roadmap-20261021'
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,x):
    p=Path(p).resolve()
    if not (p.is_relative_to(D) or p.is_relative_to(L)):raise ValueError('task-only outputs')
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else str(v))+'\n',encoding='utf8')
def load(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)
def checkpoint(x):
    with (D/'TASK.md').open('a',encoding='utf8',newline='\n') as f:f.write('\n'+x+'\n')
def sources():
    names=['CODE/select_quality_planner_20261023.py','CODE/select_quality_study_20261023.py','CODE/c1_integrate_20261016/integration_planner.py','CODE/c1_frcs_20261016/rules.py','CODE/c1_p3_annual_20261015/alpha_p3.py','CODE/repository_runtime.py']
    return {n:sha(ROOT/n) for n in names}
def case(context,path='OHLC',mechanism='known_weak_buy_veto'):
    if context not in ['native_F0','drift_deadband_F0'] or path not in ['OHLC','OLHC'] or mechanism not in ['known_weak_buy_veto','known_weak_first_buy_veto']:raise ValueError('fixed historical contexts only')
    return dict(task=TASK,period='historical',base_context=context,mechanism=mechanism,path=path,bps=35)
def keyfor(c):return hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()[:24]
def completed(c):
    key=keyfor(c)
    for folder in [L/'wallets'/key,D/'ledgers'/key]:
        if (folder/'receipt.json').exists():
            r=read(folder/'receipt.json');assert r['case']==c;validate_cached_files(folder,r['files']);return r
    if (D/'LEDGER_INDEX.json').exists() and any(a['id']==key and not a.get('reused',False) for a in read(D/'LEDGER_INDEX.json')['accounts']):raise RuntimeError('Published science missing receipt: restore exact bytes, no new simulation')
    return None
def may_start(c):
    if completed(c) is not None:return False
    key=keyfor(c)
    if (L/'numerical'/(key+'.pkl')).exists():return False
    if (L/'started'/(key+'.json')).exists() or (L/'wallets'/key).exists():raise RuntimeError('STARTED without numerical payload: no retry')
    if len(list((L/'started').glob('*.json')))>=6:raise RuntimeError('Six-wallet ceiling')
    return True

class Shared:
    def __init__(self):
        self.catalog=rt.verify_calculation_sources()
        manifest=ROOT/'RESULTS/c1-data-integrity-repair-20261021/INPUT_MANIFEST.json'
        self.panel,self.raw,_,self.cal,_,self.ids,_=rt.load_inputs('historical',ROOT,manifest)
        proof=read(ROOT/'RESULTS/c1-data-integrity-repair-20261021/DEPENDENCY_IDENTITY.json')
        validate_cached_files(ROOT,proof['local_files'])
        self.ids.update(proof['local_files'])
        self.f=load(ROOT/'DATA/local/c1-data-integrity-repair-20261021/controller_features.npz')
        for k in ['dates','codes']:self.f.pop(k,None)
        for k in [5,10]:
            out=np.full_like(self.f['index'],np.nan);index=self.f['index'];np.divide(index[k:],index[:-k],out=out[k:],where=np.isfinite(index[:-k])&(index[:-k]>0));out[k:]-=1.;self.f['r'+str(k)]=out
        self.long=load(ROOT/'DATA/local/c1-data-integrity-repair-20261021/long_targets.npz')
        cpath=ROOT/'DATA/local/c1-capital-utilization-20261021/historical_context.npz';expected=read(ROOT/'RESULTS/c1-capital-utilization-20261021/DIAGNOSIS.json')['common_contexts']['historical']['sha256'];assert sha(cpath)==expected
        with np.load(cpath,allow_pickle=False) as z:
            assert np.array_equal(z['dates'],self.panel['dates']);assert np.array_equal(z['codes'],self.panel['codes']);self.stock=z['stock']
        self.ids[cpath.relative_to(ROOT).as_posix()]=expected
        self.recipe=read(ROOT/'MODEL/c1_p3_annual_20261015/strategies.json')['strategies']['preopen']['recipe'];assert self.recipe['source']=='core_market'
        sp=importlib.util.spec_from_file_location('select_quality_original_probe_rules',ROOT/'CODE/c1_frcs_20261016/rules.py');self.rules=importlib.util.module_from_spec(sp);sp.loader.exec_module(self.rules)
        self.contexts={}
    def context(self,name):
        if name in self.contexts:return self.contexts[name]
        f=dict(self.f);raw=self.raw;identity=dict(self.ids)
        if name=='drift_deadband_F0':
            entry=read(P/'INPUT_DEPENDENCIES.json')['historical / core_membership_drift'];path=ROOT/entry['generated_context_path'];assert sha(path)==entry['generated_context_sha256'];z=load(path)
            assert np.array_equal(z['dates'],self.panel['dates']) and np.array_equal(z['codes'],self.panel['codes'])
            raw=z['targets'];f.update({k:z[k] for k in ['shadow','shadow_r20','shadow_r60','core_ma20']});identity['saved_historical_drift_context']=sha(path)
        f.update({k:self.long[k] for k in ['slow_r20','slow_r60']})
        self.contexts[name]=(raw,f,identity);return self.contexts[name]

def references(path='OHLC'):
    out=[]
    for a in read(P/'LEDGER_INDEX.json')['accounts']:
        if a['period']!='historical':continue
        if a['name']=='0050' and not a['mechanisms']:
            out.append(dict(read(ROOT/a['folder']/'receipt.json'),**{k:a[k] for k in ['id','folder','period','name','scenario']},base_context='benchmark',mechanisms=[],reused=True));continue
        if a['name']!='risk_quota6' or a['scenario']!='F0' or a.get('path','OHLC')!=path:continue
        if not a['mechanisms'] or a['mechanisms']==['native_baseline']:base_context='native_F0'
        elif a['mechanisms']==['core_membership_drift+deadband']:base_context='drift_deadband_F0'
        else:continue
        out.append(dict(read(ROOT/a['folder']/'receipt.json'),**{k:a[k] for k in ['id','folder','period','name','scenario']},base_context=base_context,mechanisms=a['mechanisms'],reused=True))
    assert len(out)==3;return out

def run(shared,c):
    row=completed(c)
    if row is not None:print('REUSE',keyfor(c),'zero simulations',flush=True);return row
    allowed=may_start(c);key=keyfor(c);folder=L/'wallets'/key;payload=L/'numerical'/(key+'.pkl')
    parent=next(r for r in references(c['path']) if r['base_context']==c['base_context'])
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['fingerprint']['case']==c
        result=saved['result'];traces=saved['traces'];fp=saved['fingerprint'];seconds=saved['seconds']
    else:
        assert allowed;raw,f,identity=shared.context(c['base_context']);settings=shared.catalog['strategies']['preopen']['settings'];assert settings==parent['fingerprint']['settings']
        base=TargetController(f,shared.panel['codes'],shared.recipe,shared.long['targets'],shared.long['ready'])
        controller=shared.rules.Controller(base,dict(kind='probe',destination='cash'))
        policy=dict(settings['policy'])
        if c['base_context']=='drift_deadband_F0':policy['stable_gate']=.05
        planner=QualityPlanner(IntegrationPlanner(shared.panel['codes'],policy,'ranked_cash',dict(kind='ticket_quota',sell_tickets=6)),shared.stock,shared.panel['dates'],first_only=c['mechanism']=='known_weak_first_buy_veto')
        fp=dict(case=c,inputs=identity,settings=settings,applied_policy=policy,recipe=shared.recipe,parent_id=parent['id'],parent_receipt_sha256=sha(ROOT/parent['folder']/'receipt.json'),
            producer_sources=sources(),declaration_sha256=sha(D/('ROUND1_DECLARATION.json' if c['path']=='OHLC' and c['mechanism']=='known_weak_buy_veto' else 'ROUND2_DECLARATION.json')),initial_capital=1000000,funding='preopen',ticket_cap=15,new2026_reads=0)
        for n,h in fp['producer_sources'].items():
            if n.startswith('CODE/select_'):
                dest=D/'PRODUCER_SOURCE'/(Path(n).stem+'_'+h[:12]+'.py');dest.parent.mkdir(exist_ok=True)
                if not dest.exists():dest.write_bytes((ROOT/n).read_bytes())
                assert sha(dest)==h
        rt.ledger_storage.OUT=L.resolve();rt.ledger_storage.write(L/'SERIALIZER_PROBE.json',dict(status='PASS',task=TASK))
        put(L/'started'/(key+'.json'),dict(status='STARTED_NO_RETRY',case=c,fingerprint=fp))
        start=time.monotonic();result=rt.simulate(shared.panel,raw,.0035,settings['cfg'],shared.cal,path=c['path'],funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=False);seconds=time.monotonic()-start
        traces=dict(controller=result['risk'],planner=planner.diagnostics,quality=planner.study_daily)
        payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(fingerprint=fp,result=result,traces=traces,seconds=seconds),protocol=pickle.HIGHEST_PROTOCOL))
    metrics=rt.ledger_storage.metric(result);assert metrics['max_daily_orders']<=15 and metrics['minimum_projected_balance']>=-1e-5
    assert abs(metrics['attribution_residual'])<max(1e-5,result['nav'][-1]*1e-10)
    rt.ledger_storage.OUT=L.resolve();folder.mkdir(parents=True,exist_ok=True);rt.save_result(result,folder,fp,'historical')
    for n,k in [('controller_daily.csv','controller'),('planner_daily.csv','planner'),('quality_daily.csv','quality')]:pd.DataFrame(traces[k]).to_csv(folder/n,index=False)
    comp=read(folder/'COMPLETE.json');comp['files']={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name not in ['COMPLETE.json','receipt.json']};comp['payload_outside_manifest']=True;put(folder/'COMPLETE.json',comp)
    row=dict(id=key,case=c,name='risk_quota6',scenario='F0',base_context=c['base_context'],period='historical',mechanisms=[c['mechanism']],folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=metrics,multiple=metrics['asset_multiple'],annual=result['metrics']['annual_returns'],seconds=seconds,files={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'},reused=False)
    put(folder/'receipt.json',row);checkpoint(f"Unique historical {c['base_context']} / knownweakBUYveto: {row['multiple']:.9f}x; id{key}, one simulation, {seconds:.3f}s; complete economic files/durable payload, no forward data.")
    print('DONE',c['base_context'],row['multiple'],seconds,flush=True);del result;gc.collect();return row

def main():
    import argparse
    sys.stdout.reconfigure(encoding='utf8');parser=argparse.ArgumentParser();parser.add_argument('--round',type=int,choices=[1,2],default=1);args=parser.parse_args()
    rows=[];shared=None;bm=next(r for r in references() if r['name']=='0050')
    cases=[case(c) for c in ['native_F0','drift_deadband_F0']] if args.round==1 else [case(c['context'],c['path'],c['mechanism']) for c in read(D/'ROUND2_DECLARATION.json')['cases']]
    for c in cases:
        context=c['base_context'];row=completed(c)
        if row is None:
            may_start(c)
            if shared is None:shared=Shared()
            row=run(shared,c)
        parent=next(r for r in references(c['path']) if r['base_context']==context)
        row['wins']=sum(row['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual']);pw=sum(parent['annual'][y]>bm['annual'][y]+1e-12 for y in bm['annual'])
        row['positive_vs_parent']=row['wins']>pw or (row['wins']==pw and row['multiple']>parent['multiple']+1e-9)
        rows.append(row);put(D/('ROUND'+str(args.round)+'_RESULTS.json'),rows)
    print('ROUND'+str(args.round),[(r['base_context'],r['case']['path'],r['case']['mechanism'],r['wins'],r['multiple'],r['positive_vs_parent']) for r in rows],flush=True)

if __name__=='__main__':main()
