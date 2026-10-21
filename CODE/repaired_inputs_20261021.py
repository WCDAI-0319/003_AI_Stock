"""One corrected combined input identity using saved2026 quotes only."""
from pathlib import Path
import sys,json,hashlib,gc,inspect
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'CODE/c1_integrate_20261016'))
import integrate_study as old
from repaired_baseline_20261021 import extend_financial,validate_cached_files
rt=old.rt
TASK='c1-repaired-baseline-research-20261021'
D=ROOT/'RESULTS'/TASK
L=ROOT/'DATA/local'/TASK
PREV=ROOT/'RESULTS/c1-data-integrity-repair-20261021'
PL=ROOT/'DATA/local/c1-data-integrity-repair-20261021'
EXT=ROOT.parent
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def load(p):
    with np.load(p,allow_pickle=False) as z:return dict(z)
def put(p,x):
    p=Path(p).resolve()
    if not (p.is_relative_to(D) or p.is_relative_to(L)):raise ValueError('task-only output')
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else str(v))+'\n',encoding='utf8')
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def checkpoint(text):
    with (D/'TASK.md').open('a',encoding='utf8',newline='') as f:f.write('\r\n'+text+'\r\n')
def formula_sources():
    return {name:rt.sha(ROOT/name) for name in ['CODE/c1_independent_cash/signals_cash.py','CODE/research_70x/signals70.py','CODE/research_70x/signals70_stage2.py','CODE/research_70x/signals70_stage4.py','CODE/src/signals.py','CODE/c1_p2_annual_20261015/alpha.py','CODE/c1_p3_annual_20261015/alpha_p3.py']}
def prepare():
    if (D/'INPUT_DEPENDENCY.json').exists():
        x=read(D/'INPUT_DEPENDENCY.json');assert x['formulas']==formula_sources()
        assert x['financial_extension_function_sha256']==hashlib.sha256(inspect.getsource(extend_financial).encode()).hexdigest()
        for p,h in x['new_local_files'].items():assert rt.sha(ROOT/p)==h
        print('REUSE corrected combined dependencies');return
    rt.verify_calculation_sources();manifest=read(ROOT/'DATA/SOURCE_MANIFEST.json')
    path=EXT/manifest['assets']['combined_panel']['relative_path'];assert rt.sha(path)==manifest['assets']['combined_panel']['sha256']
    panel=load(path);hist=load(PL/'panel.npz');hw=load(PL/'targets.npz')['targets']
    oldwpath=EXT/manifest['assets']['combined_targets']['relative_path'];assert rt.sha(oldwpath)==manifest['assets']['combined_targets']['sha256'];ow=load(oldwpath)['targets']
    n=len(hist['dates']);offset=n-1;assert panel['dates'][offset]=='2025-12-31' and panel['dates'][-1]=='2026-10-12' and len(panel['dates'])==2380
    assert np.array_equal(panel['codes'],hist['codes']) and np.array_equal(panel['dates'][:n],hist['dates'])
    changed=np.any(hw!=ow[:n],axis=1)
    static=dict(status='AFFECTED_FIXED_BASELINES_REQUIRE_NEW_IDENTITY',core_changed_history_days=int(changed.sum()),last_changed_history_target_date=str(hist['dates'][changed][-1]),prior_close_anchor_target_equal=bool(np.array_equal(hw[-1],ow[offset])),raw_forward_dates=186,actual_cutoff='2026-10-12',benchmark_reuse_reason='0050 fresh rules use only unchanged anchor/forward prices/actions/eligible, fixed cfg and calendar; no core/long/risk dependence',c1_reason='Core lifecycle targets differ through2025-12-31; inherited long/Controller shadow and240-observation features consume corrected historical prefix. Do not reuse stale forward target state.',new_source_downloads=0)
    put(D/'FORWARD_STATIC_DEPENDENCY.json',static)
    # Tail is byte-identical before and after this prefix-only assignment.
    tail_hash={k:hashlib.sha256(v[n:].tobytes()).hexdigest() for k,v in panel.items() if k not in ['codes']}
    for k in panel:
        if k=='codes':continue
        panel[k][:n]=hist[k]
    for k,v in tail_hash.items():assert hashlib.sha256(panel[k][n:].tobytes()).hexdigest()==v
    rev=EXT/'research_70x/revenue_asof_history.npz';assert rt.sha(rev)=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    financial=load(rev);enriched=extend_financial(panel,financial)
    known=enriched['revenue_available_at']!=''
    assert np.all(enriched['revenue_available_at'][known]<=np.broadcast_to(panel['dates'][:,None],known.shape)[known])
    financial_coverage=[]
    for year in ['2025','2026']:
        ix=np.flatnonzero(np.char.startswith(panel['dates'].astype(str),year))
        for i in [ix[0],ix[-1]]:
            eligible=panel['eligible'][i];avail=(enriched['revenue_age_days'][i]<=120)&np.isfinite(enriched['revenue_yoy_pct'][i])&eligible
            financial_coverage.append(dict(date=str(panel['dates'][i]),eligible=int(eligible.sum()),fresh_known=int(avail.sum())))
    sys.path.insert(0,str(ROOT/'CODE/c1_independent_cash'));import signals_cash
    cfg=read(ROOT/'MODEL/c1_execution_activation_20261014/strategies.json')['strategies']['preopen']['settings']['cfg']
    print('BUILD affected combined core dependencies once',flush=True)
    sf=signals_cash.features(enriched);weights=signals_cash.targets(enriched,sf,cfg)
    assert np.array_equal(weights[:n],hw),'repaired historical target prefix mismatch'
    guard={k:sf[k] for k in ['index','vol','liquidity','shock','mom10','mom20']}
    np.savez_compressed(L/'combined_guard.npz',**guard)
    np.savez_compressed(L/'combined_panel.npz',**panel)
    np.savez_compressed(L/'combined_targets.npz',dates=panel['dates'],codes=panel['codes'],targets=weights)
    target_changed=int(np.any(weights[n:]!=ow[n:],axis=1).sum())
    del sf,enriched,financial,ow;gc.collect()
    from alpha import build_features
    from alpha_p3 import DEFAULT,long_targets,shadow_returns
    print('BUILD affected combined controller/long dependencies once',flush=True)
    f=build_features(panel,weights);f['core_ma20']=pd.Series(f['shadow']).rolling(20,min_periods=20).mean().to_numpy()
    for k in [5,10]:
        r=np.full_like(f['index'],np.nan);np.divide(f['index'][k:],f['index'][:-k],out=r[k:],where=np.isfinite(f['index'][:-k])&(f['index'][:-k]>0));r[k:]-=1;f['r'+str(k)]=r
    np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    # Causal prefix check uses existing validated corrected arrays, no old rebuild.
    with np.load(PL/'controller_features.npz',allow_pickle=False) as z:
        for k in z.files:
            if k not in ['dates','codes']:np.testing.assert_allclose(f[k][:n],z[k],rtol=1e-12,atol=1e-12,equal_nan=True)
    recipe=read(ROOT/'MODEL/c1_p3_annual_20261015/strategies.json')['strategies']['preopen']['recipe'];params=dict(DEFAULT,**recipe['long'])
    long,ready=long_targets(panel,f,params);slow=shadow_returns(f['index'],long)
    with np.load(PL/'long_targets.npz',allow_pickle=False) as z:assert np.array_equal(long[:n],z['targets']) and np.array_equal(ready[:n],z['ready'])
    np.savez_compressed(L/'combined_controller.npz',**f)
    np.savez_compressed(L/'combined_long.npz',targets=long,ready=ready,**slow)
    newmanifest=read(PREV/'INPUT_MANIFEST.json')
    newmanifest=dict(newmanifest,task=TASK,actual_forward_cutoff='2026-10-12')
    for name,file in [('combined_panel','combined_panel.npz'),('combined_targets','combined_targets.npz')]:
        p=L/file;newmanifest['assets'][name]=dict(relative_path=p.relative_to(ROOT).as_posix(),sha256=rt.sha(p),bytes=p.stat().st_size)
    newmanifest['assets']['combined_targets']['targets_values_sha256']=hashlib.sha256(weights.tobytes()).hexdigest()
    newmanifest['calendars']['2026']=manifest['calendars']['2026']
    put(D/'INPUT_MANIFEST.json',newmanifest)
    put(D/'INPUT_DEPENDENCY.json',dict(status='PASS',formulas=formula_sources(),financial_extension_function_sha256=hashlib.sha256(inspect.getsource(extend_financial).encode()).hexdigest(),new_local_files={p.relative_to(ROOT).as_posix():rt.sha(p) for p in L.glob('*.npz')},prior_corrected_history_manifest_sha256=rt.sha(PREV/'INPUT_MANIFEST.json'),original_combined_panel_sha256=manifest['assets']['combined_panel']['sha256'],original_combined_targets_sha256=manifest['assets']['combined_targets']['sha256'],saved_forward_tail_hashes=tail_hash,forward_core_target_changed_days=target_changed,historical_target_and_controller_prefix_equal=True,historical_long_prefix_equal=True,financial_pit_sha256=rt.sha(rev),financial_vintage_unchanged=True,financial_coverage=financial_coverage,old2026_no_longer_same_input=True,new_source_downloads=0))
    checkpoint(f'Forward dependency checked before rebuild: original historical core differs through2025-12-31. New combined input built once with identical186 saved2026 quote rows and financial extension semantics; corrected historical core/controller/long prefixes match validated prior arrays. {target_changed}/186 forward core target rows differ.0050 independent of changed inputs, exact reuse; six fixed C1 fresh wallets need new identities, not six new mechanism experiments. Financial coverage saved; no new snapshot/backfill.')
    print('DEPENDENCIES DONE; changed forward core days',target_changed,flush=True)

class Experiment(old.Experiment):
    def __init__(self):
        proof=read(D/'INPUT_DEPENDENCY.json');assert proof['formulas']==formula_sources()
        assert proof['financial_extension_function_sha256']==hashlib.sha256(inspect.getsource(extend_financial).encode()).hexdigest()
        validate_cached_files(ROOT,proof['new_local_files'])
        validate_cached_files(ROOT,read(PREV/'DEPENDENCY_IDENTITY.json')['local_files'])
        super().__init__();self.period_cache={};self.fcache={};self.lcache={};self.gcache={};self.full_cache={}
    def data(self,period):
        if period in self.period_cache:return self.period_cache[period]
        manifest=read(D/'INPUT_MANIFEST.json')
        if period=='historical':
            answer=rt.load_inputs('historical',ROOT,D/'INPUT_MANIFEST.json')
            self.full_cache[period]=answer[0]
        else:
            assert period=='2026'
            p=load(L/'combined_panel.npz');w=load(L/'combined_targets.npz')['targets'];off=2193
            spec=manifest['assets'];ids={k:spec[k]['sha256'] for k in ['combined_panel','combined_targets']}
            for k in ids:assert rt.sha(ROOT/spec[k]['relative_path'])==ids[k]
            assert hashlib.sha256(w.tobytes()).hexdigest()==spec['combined_targets']['targets_values_sha256']
            assert np.array_equal(w[:2194],self.data('historical')[1])
            assert p['dates'][off]=='2025-12-31' and p['dates'][-1]=='2026-10-12'
            rt.validate_targets(p,w);cs=manifest['calendars']['2026'];assert rt.sha(ROOT/cs['repository_path'])==cs['sha256'];cal=read(ROOT/cs['repository_path'])['dates'];ids['calendar']=cs['sha256']
            pp={k:v if k=='codes' else v[off:] for k,v in p.items()};answer=(pp,w[off:],None,cal,off,ids,manifest)
            self.full_cache[period]=p
        self.period_cache[period]=answer;return answer
    def context(self,period):
        if period not in self.fcache:
            f=load((PL/'controller_features.npz') if period=='historical' else L/'combined_controller.npz')
            for k in ['dates','codes']:f.pop(k,None)
            self.fcache[period]=f
        p,w,_,cal,off,ids,_=self.data(period)
        full=self.full_cache[period]
        return full,self.fcache[period],off,ids
    def controller(self,period,recipe):
        assert recipe==self.baselines['preopen']['recipe']
        if period not in self.lcache:
            self.lcache[period]=load(PL/'long_targets.npz' if period=='historical' else L/'combined_long.npz')
        z=self.lcache[period];_,f,off,_=self.context(period)
        from alpha_p3 import Controller
        combined=dict(f,**{k:z[k] for k in ['slow_r20','slow_r60']})
        return Controller({k:v[off:] for k,v in combined.items()},self.data(period)[0]['codes'],recipe,z['targets'][off:],z['ready'][off:])
    def guard(self,period):
        if period not in self.gcache:
            g=load(PL/'guard_features.npz' if period=='historical' else L/'combined_guard.npz')
            for k in ['dates','codes']:g.pop(k,None)
            self.gcache[period]=g
        return self.gcache[period]

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8');prepare()
