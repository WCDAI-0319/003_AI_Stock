"""Only the new sign-path core/dependent reference; old caches remain immutable."""
from pathlib import Path
import hashlib
import numpy as np
import target_research_20261026 as t
from repaired_baseline_20261021 import extend_financial
from continuous_path_20261026 import information_discreteness,path_targets
from rotation_economics_20261022 import anchor_targets
from net_shadow_20261026 import net_core_shadow
from net_shadow_proof_20261026 import validate_binding
FIELDS=['shadow','shadow_r20','shadow_r60','core_ma20']


def context():
    declaration=t.read(t.D/'BATCH_027_DIAGNOSTIC_DECLARATION.json');parent=t.read(t.D/'HISTORICAL_RESULT_net_shadow_first_quality_strong_recycle.json');assert parent['id']==declaration['parent_id']=='8f329b1f8fdc702d0919b7be'
    assert t.sha(t.D/declaration['design'])==declaration['design_sha256'] and t.sha(t.R/'CODE/continuous_path_20261026.py')==declaration['module_sha256'] and t.sha(t.R/'CODE/net_shadow_20261026.py')==declaration['net_model_sha256']
    exp=t.Experiment();panel,base,cal,off,full,f,long,ids=t.context(exp,'confirmed_regime_first_quality_strong_recycle','historical');assert off==0
    assert ids=={k:v for k,v in parent['fingerprint']['inputs'].items() if k!='net_shadow_context'}
    ctx=t.L/'contexts/historical_continuous_path.npz';proofpath=t.D/'BATCH_027_CONTINUOUS_PATH_INPUT_DIAGNOSIS.json'
    if ctx.exists():
        proof=t.read(proofpath);validate_binding(proof,declaration,parent['id'],ids,t.sha(ctx))
        assert proof['net_model_sha256']==declaration['net_model_sha256'] and proof['context_producer_sha256']==t.sha(__file__)
        with np.load(ctx,allow_pickle=False) as z:
            assert np.array_equal(z['dates'],panel['dates']) and np.array_equal(z['codes'],panel['codes']);raw=z['targets'];nf=dict(f,**{field:z[field] for field in FIELDS})
        return parent,panel,raw,cal,nf,long,ids,proof
    if proofpath.exists():raise RuntimeError('Saved input proof without context; restore exact bytes, no blind regeneration')
    cfg=parent['fingerprint']['settings']['cfg'];assert cfg['mixture']=='m10_20_60' and cfg['lookback']==60 and cfg['market_trend']==60 and cfg['activity']=='none' and cfg['revenue']=='i1_i2'
    guard=exp.guard('historical');np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    for k in [10,20]:np.testing.assert_allclose(guard['mom'+str(k)],f['r'+str(k)],rtol=1e-12,atol=1e-12,equal_nan=True)
    financial_path=t.R.parent/'research_70x/revenue_asof_history.npz';assert t.sha(financial_path)=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    with np.load(financial_path,allow_pickle=False) as z:financial=dict(z)
    enriched=extend_financial(full,financial);age=enriched['revenue_age_days'];current=enriched['revenue_yoy_pct'];prior=enriched['prior_revenue_yoy_pct'];available=np.isfinite(age)&(age>=0)&(age<=120);confirmed=available&np.isfinite(current)&np.isfinite(prior)&(current>0)&(current>prior)
    e=list(full['codes']).index('0050');sf=dict(index=guard['index'],vol=guard['vol'],liquidity=guard['liquidity'],shock=guard['shock'],coverage60=f['coverage60'],ma60=f['ma60'],market_on_by_trend={60:f['index'][:,e]>=f['ma60'][:,e]},revenue_available=available,revenue_confirmed=confirmed)
    for k in [10,20,60]:sf['mom'+str(k)]=f['r'+str(k)]
    seen=np.isfinite(full['close'])&(full['close']>0);stat=information_discreteness(f['index'],seen,60);native,active,removed=path_targets(full,sf,cfg,stat)
    cut=400;subpanel={k:v if k=='codes' else v[:cut] for k,v in full.items()};subfeatures={k:{m:a[:cut] for m,a in v.items()} if isinstance(v,dict) else v[:cut] for k,v in sf.items()}
    np.testing.assert_array_equal(stat[:cut],information_discreteness(f['index'][:cut],seen[:cut],60))
    prefix,pa,pr=path_targets(subpanel,subfeatures,cfg,stat[:cut]);np.testing.assert_array_equal(prefix,native[:cut]);np.testing.assert_array_equal(pa,active[:cut]);np.testing.assert_array_equal(pr,removed[:cut])
    drift=anchor_targets(native,f['index'],drift=True);market=np.asarray([t.market_allowed(f,j,e) for j in range(len(native))],bool);raw=t.confirmed_allocation(native,drift,market)
    prefixraw=t.confirmed_allocation(prefix,anchor_targets(prefix,f['index'][:cut],drift=True),market[:cut]);np.testing.assert_array_equal(prefixraw,raw[:cut])
    net=net_core_shadow(f['index'],raw,.0035);prefixnet=net_core_shadow(f['index'][:cut],raw[:cut],.0035)
    for field in net:np.testing.assert_array_equal(prefixnet[field],net[field][:cut])
    ctx.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(ctx,dates=full['dates'],codes=full['codes'],native=native,targets=raw,active=active,removed=removed,**net)
    statpath=t.L/'diagnosis/historical_information_discreteness60.npz';np.savez_compressed(statpath,dates=full['dates'],codes=full['codes'],discreteness=stat)
    oldnative=exp.data('historical')[1];nativechange=int(np.any(native!=oldnative,axis=1).sum());rawchange=int(np.any(raw!=base,axis=1).sum());effect=int((removed>0).sum());passed=effect>0 and rawchange>0
    proof=dict(status='PASS_MECHANISM_EXERCISED_NOT_PERFORMANCE' if passed else 'DECLINE_NO_TARGET_EFFECT',parent_id=parent['id'],input_identities=ids,context_sha256=t.sha(ctx),design_sha256=declaration['design_sha256'],module_sha256=declaration['module_sha256'],net_model_sha256=declaration['net_model_sha256'],context_producer_sha256=t.sha(__file__),financial_cache_sha256=t.sha(financial_path),statistic_sha256=t.sha(statpath),active_known_filter_days=int(active.sum()),filter_effect_days=effect,filtered_candidate_stockdays=int(removed.sum()),inactive_unknown_nonempty_days=int((~active&(oldnative.sum(1)>0)).sum()),inactive_empty_original_set_days=int((~active&(oldnative.sum(1)==0)).sum()),new_native_changed_days=nativechange,new_conditional_core_changed_days=rawchange,signal_dependency_prefix_exact_rows=cut,new_accounts=0,new_forward=0,new_native_generation=1,old_target_or_account_replay=0,long_cache_rebuilt=False,new_quotes=0,new_financial_sources=0,source_correction_replay=0,financial_vintage='UNKNOWN_ORIGINAL_PROXY_UNCHANGED',limits='Root60-session/zero-day/ID<0 adaptation from older primaryformula, not2014paper replication. Whole-eligible-set UNKNOWN bypass retains own carried state. Input effects do not establish profitability, independence or truePIT.')
    t.put(proofpath,proof);t.note('B027 sign-path input effect:active'+str(proof['active_known_filter_days'])+' filterdays'+str(effect)+' rawchanged'+str(rawchange)+';400rowID/native/drift/netprefixPASS,zero wallet/forward.');print({k:proof[k] for k in ['status','active_known_filter_days','filter_effect_days','new_native_changed_days','new_conditional_core_changed_days']},flush=True)
    return parent,panel,raw,cal,dict(f,**{field:net[field] for field in FIELDS}),long,ids,proof


if __name__=='__main__':
    def forbidden(*a,**k):raise RuntimeError('No account or Planner replay in input diagnosis')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden;context()
