"""One prior-month intraday-reversal input diagnosis, no fitting or portfolio."""
import numpy as np
import pandas as pd
import target_research_20261026 as t
from monthly_component_20261026 import monthly_component_signal,component_availability
from forecast_targets_20261026 import forecast_targets as component_targets
from monthly_max_20261026 import price_eligibility
from repaired_baseline_20261021 import extend_financial
from rotation_economics_20261022 import anchor_targets
from net_shadow_20261026 import net_core_shadow
FIELDS=['shadow','shadow_r20','shadow_r60','core_ma20']


def context():
    declaration=t.read(t.D/'BATCH_037_DIAGNOSTIC_DECLARATION.json')
    for n,h in declaration['producer_sources'].items():assert t.sha(t.R/n)==h,n
    assert declaration['new_accounts']==declaration['new_forward']==0
    parent=t.read(t.D/'HISTORICAL_RESULT_net_shadow_first_quality_strong_recycle.json');assert parent['id']==declaration['parent_id']=='8f329b1f8fdc702d0919b7be'
    assert (t.L/'contexts/historical_confirmed_regime.npz').exists()
    exp=t.Experiment();panel,base,cal,off,full,f,long,ids=t.context(exp,'confirmed_regime_first_quality_strong_recycle','historical')
    assert off==0 and str(full['dates'][-1])=='2025-12-31'
    assert ids=={k:v for k,v in parent['fingerprint']['inputs'].items() if k!='net_shadow_context'}
    ctx=t.L/'contexts/historical_monthly_component.npz';statpath=t.L/'diagnosis/historical_monthly_component.npz';proofpath=t.D/'BATCH_037_COMPONENT_INPUT_DIAGNOSIS.json'
    if ctx.exists():
        proof=t.read(proofpath);assert proof['declaration_sha256']==t.sha(t.D/'BATCH_037_DIAGNOSTIC_DECLARATION.json')
        assert proof['parent_id']==parent['id'] and proof['input_identities']==ids and proof['producer_sources']==declaration['producer_sources']
        for n,h in proof['files'].items():assert t.sha(t.R/n)==h,n
        assert proof['context_sha256']==t.sha(ctx)
        with np.load(ctx,allow_pickle=False) as z:
            assert np.array_equal(z['dates'],panel['dates']) and np.array_equal(z['codes'],panel['codes'])
            return parent,panel,z['targets'],cal,dict(f,**{k:z[k] for k in FIELDS}),long,ids,proof
    if statpath.exists() or proofpath.exists():raise RuntimeError('Partial component evidence; preserve, no blind recomputation')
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
    op,cl,hi,lo,vol=[full[k] for k in ['open','close','high','low','volume']]
    positive=np.isfinite(op)&(op>0)&np.isfinite(cl)&(cl>0)&np.isfinite(vol)&(vol>0)
    seen=positive&np.isfinite(hi)&np.isfinite(lo)&(lo>0)&(lo<=np.minimum(op,cl))&(hi>=np.maximum(op,cl))
    score,months,audit=monthly_component_signal(full['dates'],op,cl,seen,cal);active,reasons=component_availability(score,eligible)
    native,used=component_targets(full,sf,cfg,score,active);np.testing.assert_array_equal(used,active)
    cut=400;pp={k:v if k=='codes' else v[:cut] for k,v in full.items()};pf={k:{m:a[:cut] for m,a in v.items()} if isinstance(v,dict) else v[:cut] for k,v in sf.items()}
    ps,pm,_=monthly_component_signal(full['dates'][:cut],op[:cut],cl[:cut],seen[:cut],cal);pa,pr=component_availability(ps,eligible[:cut])
    np.testing.assert_array_equal(ps,score[:cut]);np.testing.assert_array_equal(pm,months[:cut]);np.testing.assert_array_equal(pa,active[:cut]);np.testing.assert_array_equal(pr,reasons[:cut])
    pn,pu=component_targets(pp,pf,cfg,ps,pa);np.testing.assert_array_equal(pn,native[:cut]);np.testing.assert_array_equal(pu,used[:cut])
    market=np.asarray([t.market_allowed(f,j,e) for j in range(len(native))],bool);raw=t.confirmed_allocation(native,anchor_targets(native,f['index'],drift=True),market)
    praw=t.confirmed_allocation(pn,anchor_targets(pn,f['index'][:cut],drift=True),market[:cut]);np.testing.assert_array_equal(praw,raw[:cut])
    net=net_core_shadow(f['index'],raw,.0035);pnet=net_core_shadow(f['index'][:cut],raw[:cut],.0035)
    for k in net:np.testing.assert_array_equal(pnet[k],net[k][:cut])
    nf=dict(f,**{k:net[k] for k in FIELDS})
    for j in range(len(raw)):np.testing.assert_array_equal(t.classify(nf,j,e)[1],t.classify(f,j,e)[1])
    nativechange=int(np.any(native!=exp.data('historical')[1],axis=1).sum());rawchange=int(np.any(raw!=base,axis=1).sum())
    ctx.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(ctx,dates=full['dates'],codes=full['codes'],native=native,targets=raw,active=active,reasons=reasons,**net)
    statpath.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(statpath,dates=full['dates'],codes=full['codes'],score=score,formation_month=months,active=active,reasons=reasons,eligible=eligible)
    t.put(t.D/'COMPONENT_FORMATION_AUDIT.json',audit)
    daily=t.D/'COMPONENT_INPUT_DAILY.csv';pd.DataFrame(dict(date=full['dates'],formation_month=months,eligible_count=eligible.sum(axis=1),known_score_count=(eligible&np.isfinite(score)).sum(axis=1),active=active,reason=reasons)).to_csv(daily,index=False)
    files=[ctx,statpath,t.D/'COMPONENT_FORMATION_AUDIT.json',daily]
    proof=dict(status='PASS_COMPONENT_INPUT_EFFECT_NOT_PERFORMANCE' if active.any() and nativechange and rawchange else 'NO_COMPONENT_INPUT_EFFECT',
               parent_id=parent['id'],input_identities=ids,producer_sources=declaration['producer_sources'],declaration_sha256=t.sha(t.D/'BATCH_037_DIAGNOSTIC_DECLARATION.json'),
               context_sha256=t.sha(ctx),files={p.relative_to(t.R).as_posix():t.sha(p) for p in files},active_score_days=int(active.sum()),
               reason_days={k:int((reasons==k).sum()) for k in ['USED','UNKNOWN','FLAT','EMPTY']},same_formation_activation_switches=int(((months[1:]==months[:-1])&(reasons[1:]!=reasons[:-1])).sum()),
               positive_open_close_volume_quotes=int(positive.sum()),coherent_observed_quotes=int(seen.sum()),positive_but_incoherent_quotes=int((positive&~seen).sum()),
               native_changed_days=nativechange,raw_changed_days=rawchange,signal_dependency_prefix_exact_rows=cut,stock_classifications_unchanged=True,
               new_accounts=0,new_forward=0,new_native_generation=1,old_target_generation=0,long_cache_rebuilt=False,new_quotes=0,source_correction_replay=0,
               limits='Source-driven crossperiod reversal, notconditionalUSregression replication. DailyTWopenproxy/strictwholemonth/wholepoolUNKNOWN-flatbypass/localC1constraints are adaptations; originalfinancialPITproxy/index/sourcevintage limits retained. Direction fixedbeforeanylocalcomponentcalculation. No return/profitability result yet.')
    t.put(proofpath,proof);t.note('DONE B037 monthlycomponentreversal input:active'+str(proof['active_score_days'])+',native'+str(nativechange)+',raw'+str(rawchange)+';400rowprefix/source/wholefinancepoolPASS,zero wallets/forward.')
    print({k:proof[k] for k in ['status','active_score_days','reason_days','native_changed_days','raw_changed_days','same_formation_activation_switches']},flush=True)
    return parent,panel,raw,cal,nf,long,ids,proof


if __name__=='__main__':
    def forbidden(*args,**kwargs):raise RuntimeError('B037 forbids portfolio/Planner replay')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden;context()
