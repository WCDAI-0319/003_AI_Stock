"""One daily existing-asof revenue-level input diagnosis, no fitting or portfolio."""
import numpy as np
import pandas as pd
import target_research_20261026 as t
from daily_revenue_20261026 import asof_revenue_score,revenue_availability
from forecast_targets_20261026 import forecast_targets as revenue_targets
from monthly_max_20261026 import price_eligibility
from repaired_baseline_20261021 import extend_financial
from rotation_economics_20261022 import anchor_targets
from net_shadow_20261026 import net_core_shadow
FIELDS=['shadow','shadow_r20','shadow_r60','core_ma20']


def context():
    declaration=t.read(t.D/'BATCH_039_DIAGNOSTIC_DECLARATION.json')
    for n,h in declaration['producer_sources'].items():assert t.sha(t.R/n)==h,n
    assert declaration['new_accounts']==declaration['new_forward']==0
    parent=t.read(t.D/'HISTORICAL_RESULT_net_shadow_first_quality_strong_recycle.json');assert parent['id']==declaration['parent_id']=='8f329b1f8fdc702d0919b7be'
    assert (t.L/'contexts/historical_confirmed_regime.npz').exists()
    exp=t.Experiment();panel,base,cal,off,full,f,long,ids=t.context(exp,'confirmed_regime_first_quality_strong_recycle','historical')
    assert off==0 and str(full['dates'][-1])=='2025-12-31'
    assert ids=={k:v for k,v in parent['fingerprint']['inputs'].items() if k!='net_shadow_context'}
    ctx=t.L/'contexts/historical_daily_revenue.npz';statpath=t.L/'diagnosis/historical_daily_revenue.npz';proofpath=t.D/'BATCH_039_REVENUE_INPUT_DIAGNOSIS.json'
    if ctx.exists():
        proof=t.read(proofpath);assert proof['declaration_sha256']==t.sha(t.D/'BATCH_039_DIAGNOSTIC_DECLARATION.json')
        assert proof['parent_id']==parent['id'] and proof['input_identities']==ids and proof['producer_sources']==declaration['producer_sources']
        for n,h in proof['files'].items():assert t.sha(t.R/n)==h,n
        assert proof['context_sha256']==t.sha(ctx)
        with np.load(ctx,allow_pickle=False) as z:
            assert np.array_equal(z['dates'],panel['dates']) and np.array_equal(z['codes'],panel['codes'])
            return parent,panel,z['targets'],cal,dict(f,**{k:z[k] for k in FIELDS}),long,ids,proof
    if statpath.exists() or proofpath.exists():raise RuntimeError('Partial revenue evidence; preserve, no blind recomputation')
    guard=exp.guard('historical');np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    financial=t.R.parent/'research_70x/revenue_asof_history.npz';assert t.sha(financial)=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    with np.load(financial,allow_pickle=False) as z:enriched=extend_financial(full,dict(z))
    age,current,prior=enriched['revenue_age_days'],enriched['revenue_yoy_pct'],enriched['prior_revenue_yoy_pct'];available=np.isfinite(age)&(age>=0)&(age<=120)
    confirmed=available&np.isfinite(current)&np.isfinite(prior)&(current>0)&(current>prior);e=list(full['codes']).index('0050')
    sf=dict(index=guard['index'],vol=guard['vol'],liquidity=guard['liquidity'],shock=guard['shock'],coverage60=f['coverage60'],ma60=f['ma60'],
            market_on_by_trend={60:f['index'][:,e]>=f['ma60'][:,e]},revenue_available=available,revenue_confirmed=confirmed)
    for k in (10,20,60):sf['mom'+str(k)]=f['r'+str(k)]
    for k in (10,20):np.testing.assert_allclose(sf['mom'+str(k)],guard['mom'+str(k)],rtol=1e-12,atol=1e-12,equal_nan=True)
    import sys
    sys.path.insert(0,str(t.R/'CODE/c1_independent_cash'));import signals_cash
    cfg=parent['fingerprint']['settings']['cfg'];eligible,_=price_eligibility(full,sf,cfg,signals_cash.MIXTURES[cfg['mixture']])
    current,ages,available=enriched['revenue_yoy_pct'],enriched['revenue_age_days'],enriched['revenue_available_at'].astype(str)
    score=asof_revenue_score(full['dates'],current,ages,available);active,reasons=revenue_availability(score,eligible)
    seen=available!='';known=np.isfinite(score)
    assert not np.any(known&(available>full['dates'].astype(str)[:,None]))
    age_difference=np.full(ages.shape,np.nan)
    for j,day in enumerate(full['dates']):
        age_difference[j,seen[j]]=(np.datetime64(day,'D')-available[j,seen[j]].astype('datetime64[D]')).astype(float)
    age_pairs=seen&np.isfinite(ages);np.testing.assert_array_equal(age_difference[age_pairs],ages[age_pairs])
    native,used=revenue_targets(full,sf,cfg,score,active);np.testing.assert_array_equal(used,active)
    cut=400;pp={k:v if k=='codes' else v[:cut] for k,v in full.items()};pf={k:{m:a[:cut] for m,a in v.items()} if isinstance(v,dict) else v[:cut] for k,v in sf.items()}
    ps=asof_revenue_score(full['dates'][:cut],current[:cut],ages[:cut],available[:cut]);pa,pr=revenue_availability(ps,eligible[:cut])
    np.testing.assert_array_equal(ps,score[:cut]);np.testing.assert_array_equal(pa,active[:cut]);np.testing.assert_array_equal(pr,reasons[:cut])
    pn,pu=revenue_targets(pp,pf,cfg,ps,pa);np.testing.assert_array_equal(pn,native[:cut]);np.testing.assert_array_equal(pu,used[:cut])
    market=np.asarray([t.market_allowed(f,j,e) for j in range(len(native))],bool);raw=t.confirmed_allocation(native,anchor_targets(native,f['index'],drift=True),market)
    praw=t.confirmed_allocation(pn,anchor_targets(pn,f['index'][:cut],drift=True),market[:cut]);np.testing.assert_array_equal(praw,raw[:cut])
    net=net_core_shadow(f['index'],raw,.0035);pnet=net_core_shadow(f['index'][:cut],raw[:cut],.0035)
    for k in net:np.testing.assert_array_equal(pnet[k],net[k][:cut])
    nf=dict(f,**{k:net[k] for k in FIELDS})
    for j in range(len(raw)):np.testing.assert_array_equal(t.classify(nf,j,e)[1],t.classify(f,j,e)[1])
    nativechange=int(np.any(native!=exp.data('historical')[1],axis=1).sum());rawchange=int(np.any(raw!=base,axis=1).sum())
    ctx.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(ctx,dates=full['dates'],codes=full['codes'],native=native,targets=raw,active=active,reasons=reasons,**net)
    statpath.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(statpath,dates=full['dates'],codes=full['codes'],score=score,active=active,reasons=reasons,eligible=eligible)
    daily=t.D/'REVENUE_INPUT_DAILY.csv';pd.DataFrame(dict(date=full['dates'],eligible_count=eligible.sum(axis=1),known_score_count=(eligible&np.isfinite(score)).sum(axis=1),active=active,reason=reasons)).to_csv(daily,index=False)
    files=[ctx,statpath,daily]
    proof=dict(status='PASS_REVENUE_INPUT_EFFECT_NOT_PERFORMANCE' if active.any() and nativechange and rawchange else 'NO_REVENUE_INPUT_EFFECT',
               parent_id=parent['id'],input_identities=ids,producer_sources=declaration['producer_sources'],declaration_sha256=t.sha(t.D/'BATCH_039_DIAGNOSTIC_DECLARATION.json'),
               context_sha256=t.sha(ctx),files={p.relative_to(t.R).as_posix():t.sha(p) for p in files},active_score_days=int(active.sum()),
               reason_days={k:int((reasons==k).sum()) for k in ['USED','UNKNOWN','FLAT','EMPTY']},
               finite_asof_scores=int(known.sum()),known_future_availability=0,age_pairs_checked=int(age_pairs.sum()),age_clock_exact=True,
               native_changed_days=nativechange,raw_changed_days=rawchange,signal_dependency_prefix_exact_rows=cut,stock_classifications_unchanged=True,
               new_accounts=0,new_forward=0,new_native_generation=1,old_target_generation=0,long_cache_rebuilt=False,new_quotes=0,source_correction_replay=0,
               limits='Taiwan YoYlevel mechanism with daily latest-asof timing/localC1 rather than paper monthly longshort. Proxyavailable_at/age do NOT certify reference month/actualannouncement/firstvintage; originalfinancial/source/index assumptions retained. No profitability result yet.')
    t.put(proofpath,proof);t.note('DONE B039 dailyrevenue input:active'+str(proof['active_score_days'])+',native'+str(nativechange)+',raw'+str(rawchange)+';400rowprefix/ageclock/wholefinancepoolPASS,zero wallets/forward.')
    print({k:proof[k] for k in ['status','active_score_days','reason_days','native_changed_days','raw_changed_days','age_clock_exact']},flush=True)
    return parent,panel,raw,cal,nf,long,ids,proof


if __name__=='__main__':
    def forbidden(*args,**kwargs):raise RuntimeError('B037 forbids portfolio/Planner replay')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden;context()
