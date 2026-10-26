"""One historical tree-mean input effect; never refits on 2026 outcome labels."""
import numpy as np
import pandas as pd
import target_research_20261026 as t
from tree_forecast_20261026 import monthly_tree_forecasts as monthly_forecasts,tree_structure
from forecast_targets_20261026 import forecast_targets
from monthly_max_20261026 import price_eligibility
from repaired_baseline_20261021 import extend_financial
from rotation_economics_20261022 import anchor_targets
from net_shadow_20261026 import net_core_shadow
FIELDS=['shadow','shadow_r20','shadow_r60','core_ma20']


def context():
    declaration=t.read(t.D/'BATCH_034_DIAGNOSTIC_DECLARATION.json')
    for name,digest in declaration['producer_sources'].items():assert t.sha(t.R/name)==digest,name
    assert declaration['new_accounts']==declaration['new_forward']==0
    parent=t.read(t.D/'HISTORICAL_RESULT_net_shadow_first_quality_strong_recycle.json')
    assert parent['id']==declaration['parent_id']=='8f329b1f8fdc702d0919b7be'
    assert (t.L/'contexts/historical_confirmed_regime.npz').exists()
    exp=t.Experiment();panel,base,cal,off,full,f,long,ids=t.context(exp,'confirmed_regime_first_quality_strong_recycle','historical')
    assert off==0 and str(full['dates'][-1])=='2025-12-31'
    assert ids=={k:v for k,v in parent['fingerprint']['inputs'].items() if k!='net_shadow_context'}
    ctx=t.L/'contexts/historical_tree_forecast.npz';proofpath=t.D/'BATCH_034_TREE_INPUT_DIAGNOSIS.json'
    statpath=t.L/'diagnosis/historical_tree_forecast.npz'
    if ctx.exists():
        proof=t.read(proofpath);assert proof['declaration_sha256']==t.sha(t.D/'BATCH_034_DIAGNOSTIC_DECLARATION.json')
        assert proof['parent_id']==parent['id'] and proof['input_identities']==ids and proof['producer_sources']==declaration['producer_sources']
        for name,digest in proof['files'].items():assert t.sha(t.R/name)==digest,name
        assert proof['context_sha256']==t.sha(ctx)
        with np.load(ctx,allow_pickle=False) as z:
            assert np.array_equal(z['dates'],panel['dates']) and np.array_equal(z['codes'],panel['codes'])
            return parent,panel,z['targets'],cal,dict(f,**{k:z[k] for k in FIELDS}),long,ids,proof
    if statpath.exists() or proofpath.exists():raise RuntimeError('Partial saved forecast evidence; preserve, no blind recomputation')
    guard=exp.guard('historical');np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    financial=t.R.parent/'research_70x/revenue_asof_history.npz';assert t.sha(financial)=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    with np.load(financial,allow_pickle=False) as z:enriched=extend_financial(full,dict(z))
    age,current,prior=enriched['revenue_age_days'],enriched['revenue_yoy_pct'],enriched['prior_revenue_yoy_pct']
    available=np.isfinite(age)&(age>=0)&(age<=120);confirmed=available&np.isfinite(current)&np.isfinite(prior)&(current>0)&(current>prior)
    e=list(full['codes']).index('0050')
    sf=dict(index=guard['index'],vol=guard['vol'],liquidity=guard['liquidity'],shock=guard['shock'],coverage60=f['coverage60'],ma60=f['ma60'],
            market_on_by_trend={60:f['index'][:,e]>=f['ma60'][:,e]},revenue_available=available,revenue_confirmed=confirmed)
    for k in (10,20,60):sf['mom'+str(k)]=f['r'+str(k)]
    for k in (10,20):np.testing.assert_allclose(sf['mom'+str(k)],guard['mom'+str(k)],rtol=1e-12,atol=1e-12,equal_nan=True)
    import sys
    sys.path.insert(0,str(t.R/'CODE/c1_independent_cash'));import signals_cash
    cfg=parent['fingerprint']['settings']['cfg'];eligible,_=price_eligibility(full,sf,cfg,signals_cash.MIXTURES[cfg['mixture']])
    pool=np.zeros_like(eligible)
    for j in range(len(pool)):
        ix=np.flatnonzero(eligible[j]);ix=ix[np.argsort(-sf['liquidity'][j,ix],kind='stable')[:cfg['universe']]];pool[j,ix]=True
    features=np.stack([sf['mom10'],sf['mom20'],sf['mom60'],sf['vol'],sf['liquidity']],axis=2)
    observed=np.isfinite(full['close'])&(full['close']>0)
    prediction,active,fits,samples=monthly_forecasts(full['dates'],f['index'],observed,features,eligible,pool,cal,e)
    assert all(x['last_label_date']<=x['asof_signal_date']<=str(full['dates'][-1]) for x in fits)
    native,used=forecast_targets(full,sf,cfg,prediction,active);np.testing.assert_array_equal(used,active)
    cut=400
    pp={k:v if k=='codes' else v[:cut] for k,v in full.items()}
    pf={k:{m:a[:cut] for m,a in v.items()} if isinstance(v,dict) else v[:cut] for k,v in sf.items()}
    ps,pa,pfits,_=monthly_forecasts(full['dates'][:cut],f['index'][:cut],observed[:cut],features[:cut],eligible[:cut],pool[:cut],cal,e)
    np.testing.assert_array_equal(ps,prediction[:cut]);np.testing.assert_array_equal(pa,active[:cut])
    assert pfits==[x for x in fits if x['asof_signal_date']<=str(full['dates'][cut-1])]
    pn,pu=forecast_targets(pp,pf,cfg,ps,pa);np.testing.assert_array_equal(pn,native[:cut]);np.testing.assert_array_equal(pu,used[:cut])
    market=np.asarray([t.market_allowed(f,j,e) for j in range(len(native))],bool)
    raw=t.confirmed_allocation(native,anchor_targets(native,f['index'],drift=True),market)
    praw=t.confirmed_allocation(pn,anchor_targets(pn,f['index'][:cut],drift=True),market[:cut]);np.testing.assert_array_equal(praw,raw[:cut])
    net=net_core_shadow(f['index'],raw,.0035);pnet=net_core_shadow(f['index'][:cut],raw[:cut],.0035)
    for k in net:np.testing.assert_array_equal(pnet[k],net[k][:cut])
    nf=dict(f,**{k:net[k] for k in FIELDS})
    for j in range(len(raw)):np.testing.assert_array_equal(t.classify(nf,j,e)[1],t.classify(f,j,e)[1])
    nondegenerate=sum(np.ptp(prediction[j,eligible[j]])>1e-12 for j in np.flatnonzero(active))
    nativechange=int(np.any(native!=exp.data('historical')[1],axis=1).sum());rawchange=int(np.any(raw!=base,axis=1).sum())
    ctx.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(ctx,dates=full['dates'],codes=full['codes'],native=native,targets=raw,active=active,**net)
    statpath.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(statpath,dates=full['dates'],codes=full['codes'],prediction=prediction,active=active,eligible=eligible,training_pool=pool)
    t.put(t.D/'TREE_FORECAST_FITS.json',dict(training_source_cutoff='2025-12-31',future_2026_refit=False,fits=fits))
    t.put(t.L/'diagnosis/tree_censored_labels.json',[dict(x,censored_codes=full['codes'][x['censored_indices']].tolist()) for x in samples])
    audit=t.D/'TREE_FORECAST_SAMPLE_AUDIT.csv';pd.DataFrame([{k:v for k,v in x.items() if k not in ('censored_indices','kept_feature_sum')} for x in samples]).to_csv(audit,index=False)
    assert t.sha(audit)==declaration['training_cohort_audit_sha256'],'Trainingcohort changed'
    structures=[dict(asof_signal_date=x['asof_signal_date'],**tree_structure(x['tree'])) for x in fits if x['available']]
    multi=sum(x['multi_feature_path'] for x in structures);constant=sum(x['leaf_count']==1 for x in structures)
    t.put(t.D/'TREE_FORECAST_STRUCTURES.json',structures)
    files=[ctx,statpath,audit,t.D/'TREE_FORECAST_FITS.json',t.L/'diagnosis/tree_censored_labels.json',t.D/'TREE_FORECAST_STRUCTURES.json']
    proof=dict(status='PASS_CAUSAL_INPUT_EFFECT_NOT_PERFORMANCE' if nativechange and rawchange and nondegenerate and multi else 'NO_MULTIFEATURE_INPUT_EFFECT',
               parent_id=parent['id'],input_identities=ids,producer_sources=declaration['producer_sources'],
               declaration_sha256=t.sha(t.D/'BATCH_034_DIAGNOSTIC_DECLARATION.json'),context_sha256=t.sha(ctx),
               files={p.relative_to(t.R).as_posix():t.sha(p) for p in files},active_prediction_days=int(active.sum()),
               nondegenerate_prediction_days=int(nondegenerate),native_changed_days=nativechange,raw_changed_days=rawchange,
               model_fit_events=len(fits),multi_feature_fit_months=int(multi),constant_fit_months=int(constant),training_cohort_audit_sha256=t.sha(audit),first_model_date=next((x['asof_signal_date'] for x in fits if x['available']),None),
               last_label_date=fits[-1]['last_label_date'] if fits else None,
               training_rows=sum(x['known_rows'] for x in samples),censored_label_rows=sum(x['censored_rows'] for x in samples),
               formed_pool_rows=sum(x['formed_pool_rows'] for x in samples),matured_formation_months=len(samples),
               usable_formation_months=sum(x['known_rows']>0 for x in samples),last_frozen_fit=fits[-1] if fits else None,
               signal_dependency_prefix_exact_rows=cut,stock_classifications_unchanged=True,new_accounts=0,new_forward=0,
               new_native_generation=1,old_target_generation=0,long_cache_rebuilt=False,new_quotes=0,source_correction_replay=0,
               limits='FixedCARTdepth2/minleaf6/true-max-gain ties, fivefeatures/monthlytraining-dailyscore are local adaptations, notpaperRF/boostingreplication. Nonconstantprediction isnotautomaticallymultifeature; actualpaths audited. Censoredlabels and originalindex/financialPITproxy limits retained. Trainingdata fixed2017-2025 only; any2026 uses lastfrozenfit, no2026label learning. Newranking is not alpha or goal evidence.')
    t.put(proofpath,proof);t.note('DONE B034 treeconditionalmean causalinput:native'+str(nativechange)+',raw'+str(rawchange)+',fit'+str(len(fits))+',active'+str(proof['active_prediction_days'])+';400rowprefix exact,zero wallets/forward.')
    print({k:proof[k] for k in ['status','active_prediction_days','native_changed_days','raw_changed_days','model_fit_events','multi_feature_fit_months','constant_fit_months','training_rows','censored_label_rows']},flush=True)
    return parent,panel,raw,cal,nf,long,ids,proof


if __name__=='__main__':
    def forbidden(*args,**kwargs):raise RuntimeError('B034 input diagnosis forbids portfolio/Planner calculation')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden;context()
