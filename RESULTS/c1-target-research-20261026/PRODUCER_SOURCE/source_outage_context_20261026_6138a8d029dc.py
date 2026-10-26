"""Two fixed synthetic historical financial-access scenarios; no new actual data."""
import numpy as np
import pandas as pd
import target_research_20261026 as t
from repaired_baseline_20261021 import extend_financial
from observed_source_20261026 import resume_targets,resume_anchor
from source_qualification_20261026 import core_source_gate,preopen


def context(exp,scenario):
    if scenario not in ['permanent','recovery']:raise ValueError('Two predeclared source scenarios only')
    base=t.L/'source_stress';base.mkdir(exist_ok=True)
    path=base/(scenario+'.npz');proofpath=base/(scenario+'.json')
    panel,native,_,cal,off,ids,_=exp.data('historical');assert off==0
    full,f,_,_=exp.context('historical');exp.controller('historical',exp.baselines['preopen']['recipe']);long=exp.lcache['historical']
    if path.exists():
        proof=t.read(proofpath);assert t.sha(path)==proof['context_sha256']
        with np.load(path,allow_pickle=False) as z:data=dict(z)
        ff=dict(f,**{k:long[k] for k in ['slow_r20','slow_r60']},**{k:data[k] for k in ['shadow','shadow_r20','shadow_r60','core_ma20']})
        return panel,cal,ff,long,data,proof
    source=t.R.parent/'research_70x/revenue_asof_history.npz'
    assert t.sha(source)=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    with np.load(source,allow_pickle=False) as z:normal=dict(z)
    for k in ['dates','codes']:assert np.array_equal(normal[k],panel[k])
    dates=panel['dates'].astype(str);clock=t.read(t.D/'SOURCE_OUTAGE_CLOCK_PREVIEW.json');n=clock['inherited_prefix_sessions'];assert dates[n-1]==clock['cutoff']
    prefix={k:v if k=='codes' else v[:n] for k,v in normal.items()}
    frozen=extend_financial(panel,prefix)
    fields=['revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at']
    financial={k:frozen[k] for k in fields}
    restore_index=None
    if scenario=='recovery':
        restore_index=int(np.searchsorted(dates,clock['first_original_availability_strictly_after_expiry']))
        assert restore_index<len(dates) and dates[restore_index]==clock['first_original_availability_strictly_after_expiry']
        for k in fields:
            financial[k]=financial[k].copy();financial[k][restore_index:]=normal[k][restore_index:]
    different=np.zeros(len(dates),bool)
    for k in fields:
        a,b=financial[k],normal[k]
        equal=(a==b)|(np.isnan(a)&np.isnan(b)) if a.dtype.kind in 'fc' else a==b
        different|=(~equal).any(1)
    assert not different[:n].any() and different.any()
    begin=int(np.flatnonzero(different)[0]);assert begin>=n
    normal_fail,_,_=core_source_gate(native,dates,normal);assert not normal_fail.any()
    t.put(t.D/'NORMAL_SOURCE_GATE_INVARIANCE.json',dict(status='PASS_GATE_INACTIVE_ALL_NORMAL_HISTORICAL_DECISIONS',historical_id='60ce875748ded23e26ec4d2b',positive_selected_stock_days=int((native>0).sum()),gate_failure_days=0,availability_parse_and_age_checked=True,normal_account_replayed=False,proof='Wrapper calls unchangedparent exactlyonce andreturns sameweights/cfg wheninactive; allnormalgatesinactive -> sameeconomicpath byinduction. Unitactualparentstate/outputcheckPASS. Thisdoesnotvalidatefailurebranch.',source_qualification_sha256=t.sha(t.R/'CODE/source_qualification_20261026.py')))
    guard=exp.guard('historical');index=guard['index'];frame=pd.DataFrame(index)
    np.testing.assert_allclose(index,f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    cfg=exp.catalog['strategies']['preopen']['settings']['cfg'];assert cfg['revenue']=='i1_i2' and cfg['period']==1 and cfg['activity']=='none'
    e=list(panel['codes']).index('0050');ma60=frame.rolling(60,min_periods=60).mean().to_numpy()
    age=financial['revenue_age_days'];current=financial['revenue_yoy_pct'];prior=financial['prior_revenue_yoy_pct']
    available=np.isfinite(age)&(age>=0)&(age<=120)
    sf=dict(index=index,vol=guard['vol'],liquidity=guard['liquidity'],shock=guard['shock'],coverage60=f['coverage60'],ma60=ma60,market_on_by_trend={60:index[:,e]>=ma60[:,e]},revenue_available=available,revenue_confirmed=available&np.isfinite(current)&np.isfinite(prior)&(current>0)&(current>prior),mom10=guard['mom10'],mom20=guard['mom20'],mom60=frame.pct_change(60,fill_method=None).to_numpy())
    new_native=resume_targets(panel,sf,cfg,native,begin);assert np.array_equal(new_native[:begin],native[:begin])
    dep=t.read(t.R/'RESULTS/c1-autonomous-roadmap-20261021/INPUT_DEPENDENCIES.json')['historical / core_membership_drift'];driftpath=t.R/dep['generated_context_path'];assert t.sha(driftpath)==dep['generated_context_sha256']
    with np.load(driftpath,allow_pickle=False) as z:old_drift=z['targets']
    drift=resume_anchor(new_native,f['index'],old_drift,begin)
    market_signal=np.asarray([t.market_allowed(f,j,e) for j in range(len(dates))],bool)
    raw=t.confirmed_allocation(new_native,drift,market_signal);shadow=t.core_shadow(f['index'],raw)
    with np.load(t.L/'contexts/historical_confirmed_regime.npz',allow_pickle=False) as z:
        assert np.array_equal(raw[:begin],z['targets'][:begin])
        for k,v in shadow.items():assert np.array_equal(v[:begin+1],z[k][:begin+1],equal_nan=True)
    failed,budget,_=core_source_gate(new_native,dates,financial)
    stock=np.zeros(new_native.shape,np.uint8);mapping={'UNKNOWN':0,'STRONG':1,'WEAK':2,'MIXED':3}
    for j in range(len(dates)):
        _,labels=t.classify(f,j-1,e);stock[j]=np.asarray([mapping[x] for x in labels],np.uint8)
    confirmed=np.asarray([t.market_allowed(f,j-1,e) for j in range(len(dates))],bool)
    data=dict(dates=panel['dates'],codes=panel['codes'],targets=raw,native=new_native,failed_signal=failed,failed_preopen=preopen(failed),budget_preopen=preopen(budget),confirmed_preopen=confirmed,stock_preopen=stock,**shadow)
    assert np.array_equal(data['failed_preopen'][1:],failed[:-1]) and not data['failed_preopen'][0]
    exercised=bool(failed.any())
    recovered=None
    if restore_index is not None:
        after=np.flatnonzero((~failed[restore_index:])&(new_native[restore_index:].sum(1)>0))
        exercised=bool(failed[:restore_index].any() and len(after)>0)
        recovered=str(dates[restore_index+after[0]]) if len(after) else None
    np.savez_compressed(path,**data)
    proof=dict(scenario=scenario,kind='SYNTHETIC_HISTORICAL_SOURCE_ACCESS_PERTURBATION',context_sha256=t.sha(path),producer_sha256=t.sha(__file__),original_source_sha256=t.sha(source),price_inputs=ids,cutoff=clock['cutoff'],prefix_sessions=n,first_changed_financial_row=str(dates[begin]),unchanged_input_target_prefix_rows=begin,restoration_source_date=clock['first_original_availability_strictly_after_expiry'] if scenario=='recovery' else None,first_qualified_recovery_signal_date=recovered,source_failure_signal_days=int(failed.sum()),scenario_exercised=exercised,selected_scope_only=True,unknown_first_vintage=True,normal_gate_always_inactive=True,new_actual_source_records=0,new_quotes=0,new_downloads=0,new_source_correction_replays=0,source_guard_alignment='stock[t],confirmed[t],failed_preopen[t],budget_preopen[t] allusej=t-1; t0failurefalse/budget0',limits='Notactualoutage, notOOS, notnormalhistory9winvalidation; shared70%cutoff scenariosnotindependent. No datechange ifrecoveryunexercised.')
    t.put(proofpath,proof);t.put(t.D/('SOURCE_STRESS_INPUT_'+scenario+'.json'),proof)
    ff=dict(f,**{k:long[k] for k in ['slow_r20','slow_r60']},**shadow)
    return panel,cal,ff,long,data,proof
