"""Historical input identity and exogenous target composition; no wallet replay."""
from pathlib import Path
import sys,importlib.util,hashlib
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'CODE'))
import target_research_20261026 as t
from strong_recycle_20261026 import StrongRecycleController


def main():
    out=t.D/'BATCH_018_TARGET_CHAIN_DIAGNOSIS.json'
    if out.exists():print('REUSE saved diagnosis',t.read(out)['status']);return
    assert t.read(t.D/'BATCH_018_DIAGNOSTIC_DECLARATION.json')['new_accounts']==0
    def forbidden(*a,**k):raise RuntimeError('No simulator, Planner or target-generator replay in input diagnosis')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden
    receipt=t.completed(t.case('confirmed_regime_first_quality_strong_recycle','historical'));assert receipt['id']=='60ce875748ded23e26ec4d2b'
    exp=t.Experiment();panel,raw,cal,off,full,f,long,ids=t.context(exp,'confirmed_regime_first_quality_strong_recycle','historical');assert off==0
    for k,v in ids.items():assert receipt['fingerprint']['inputs'][k]==v,(k,'input mismatch')
    cfg=receipt['fingerprint']['settings']['cfg'];recipe=receipt['fingerprint']['recipe']
    assert cfg.get('signal_source')!='legacy' and cfg['family']=='mixture' and cfg['period']==1 and cfg['refill']=='partial' and cfg['lifecycle']=='buffer3_fixed'
    dependency=t.read(R/'RESULTS/c1-data-integrity-repair-20261021/DEPENDENCY_IDENTITY.json')
    for p,h in dependency['local_files'].items():assert t.sha(R/p)==h
    expected=dict(lookback=240,n=6,cadence=5,power=1.25,score='momentum',weighting='score');assert dependency['recipe_params']==expected and recipe['long']==dict(power=1.25)
    assert dependency['sources']['CODE/c1_p3_annual_20261015/alpha_p3.py']==t.sha(R/'CODE/c1_p3_annual_20261015/alpha_p3.py')
    generator=(R/'CODE/historical_integrity_study_20261021.py').read_text(encoding='utf8')
    assert 'params=dict(DEFAULT,power=1.25);long,ready=long_targets(panel,f,params)' in generator
    from alpha_p3 import DEFAULT
    assert DEFAULT['power']==.75 and expected['power']!=DEFAULT['power']
    identity=t.read(t.D/'PRICE_EXPERT_INPUT_IDENTITY.json')
    for key in ['targets','ready']:assert hashlib.sha256(long[key].tobytes()).hexdigest()==identity['arrays'][key]
    # Existing saved native targets, not a second target-generation run.
    native=exp.data('historical')[1];e=list(panel['codes']).index('0050');n=len(panel['dates'])
    confirmed=np.array([t.market_allowed(f,j,e) for j in range(n)],bool)
    counts=(native>0).sum(1);market_on=f['index'][:,e]>=f['ma60'][:,e]
    expected_budget=np.where(market_on,cfg['exposure'],cfg['floor'])*counts/cfg['n']
    assert np.allclose(native.sum(1),expected_budget,rtol=0,atol=1e-12)
    stock=np.zeros(raw.shape,np.uint8)
    for day in range(n):
        _,labels=t.classify(f,day-1,e);stock[day]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0)
    spec=importlib.util.spec_from_file_location('target_chain_original_probe',R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
    base=t.TargetController(f,panel['codes'],recipe,long['targets'],long['ready']);original_decide=base.decide;observed={}
    def observe(*args):
        result=original_decide(*args);observed['weights']=result[0].copy();return result
    base.decide=observe
    probe=rules.Controller(base,dict(kind='probe',destination='cash'))
    controller=StrongRecycleController(probe,stock,np.r_[False,confirmed[:-1]],e)
    risk=pd.read_csv(t.R/receipt['folder']/'risk_daily.csv',float_precision='round_trip');assert np.array_equal(risk.date,panel['dates'])
    rows=[];outputs=np.zeros_like(raw)
    for day in range(n):
        signal=day-1;core=raw[signal] if day else np.zeros(raw.shape[1])
        output,_,diag=controller.decide(day,core,1e6,cfg);outputs[day]=output
        p3=observed['weights'];post=p3*probe.restore if day else p3
        direct=t.StrongRecycleController if hasattr(t,'StrongRecycleController') else None
        # Probe is exactly pointwise restore for this fixed cash destination.
        source=diag['probe_source_exposure'];assert abs(source-p3.sum())<1e-12
        saved=risk.iloc[day]
        for field,value in [('target_exposure',output.sum()),('long_fraction',diag['long_fraction']),('probe_source_exposure',source),('strong_recycled_exposure',diag['strong_recycled_exposure'])]:assert abs(saved[field]-value)<1e-12,(day,field)
        rows.append(dict(date=str(panel['dates'][day]),signal_date=str(panel['dates'][signal]) if day else '',native_exposure=float(native[signal].sum()) if day else 0.,native_members=int(counts[signal]) if day else 0,confirmed_market=bool(confirmed[signal]) if day else False,core_exposure=float(core.sum()),long_ready=bool(long['ready'][signal]) if day else False,long_fraction=float(diag['long_fraction']),p3_exposure=float(p3.sum()),post_probe_exposure=float(post.sum()),recycle_added_exposure=float(output.sum()-post.sum()),final_exposure=float(output.sum()),p3_target_change_l1=float(np.abs(p3-core).sum()),probe_target_change_l1=float(np.abs(post-p3).sum()),recycle_target_change_l1=float(np.abs(output-post).sum())))
    table=pd.DataFrame(rows);table.to_csv(t.D/'HISTORICAL_TARGET_CHAIN.csv',index=False)
    change=np.any(np.abs(np.diff(long['targets'],axis=0))>1e-12,axis=1);off_cadence=(np.arange(1,n)%expected['cadence'])!=0
    # Off-cadence long changes can only remove unsafe names; no rerank or refill.
    increases=np.any(np.diff(long['targets'],axis=0)>1e-12,axis=1)
    assert not np.any(increases&off_cadence)
    result=dict(status='PASS_SOURCE_BRANCH_AND_TARGET_COMPOSITION_NO_NEW_HYPOTHESIS',historical_id=receipt['id'],new_accounts=0,new_forward=0,normal_wallet_replays=0,new_target_generation=0,simulator_disabled=True,planner_disabled=True,source_branch=dict(core='signals_cash.targets local mixture branch; no legacy delegation',core_cfg=cfg,long_params=expected,long_generator='historical_integrity_study direct long_targets at power1.25; alpha_p3 DEFAULT shortcut cannot apply because .75 !=1.25',long_cache_sha256=identity['long_cache_sha256'],slow240_default_feature_reused_as_actual_long=False),input_identities=ids,source_identities={p:t.sha(R/p) for p in ['CODE/historical_integrity_study_20261021.py','CODE/c1_p3_annual_20261015/alpha_p3.py','CODE/c1_independent_cash/signals_cash.py','CODE/c1_frcs_20261016/rules.py','CODE/strong_recycle_20261026.py']},sessions=n,native_budget_formula_max_error=float(np.max(np.abs(native.sum(1)-expected_budget))),native_membership_change_days=int(np.any((native[1:]>0)!=(native[:-1]>0),axis=1).sum()),native_exposure_change_days=int((np.abs(np.diff(native.sum(1)))>1e-12).sum()),native_partial_positive_days=int(((counts>0)&(counts<cfg['n'])).sum()),long_change_days=int(change.sum()),long_off_cadence_guard_removal_days=int((change&off_cadence).sum()),long_off_cadence_increase_days=0,p3_target_changed_decisions=int((table.p3_target_change_l1>1e-12).sum()),probe_target_changed_decisions=int((table.probe_target_change_l1>1e-12).sum()),recycle_target_changed_decisions=int((table.recycle_target_change_l1>1e-12).sum()),saved_risk_fields_all_match=True,final_target_array_sha256=hashlib.sha256(outputs.tobytes()).hexdigest(),table_sha256=t.sha(t.D/'HISTORICAL_TARGET_CHAIN.csv'),producer_sha256=t.sha(__file__),quality_scope='First-entryQ modifies positive order error, not controller target. No Planner replay; target trace cannot establish Q trade profitability.',limits='Stage target composition is explained by unchanged known formulas. Native safety/rank contributions not separately reconstructed from score generator. No return-based causal attribution, new independent mechanism or certification of genuine PIT. Normal historical trace is not synthetic-source branch proof.',conclusion='Branch uncertainty resolved; no unexplained composition discrepancy or independently supported new candidate from this route. Do not infer universal impossibility or add variants just to use compute.')
    t.put(out,result);t.note('B018 diagnosis PASS: exact local core/direct1.25 long identity;2194prior-close stage compositions match savedrisk; zero accounts/forward, no new independent candidate.');print({k:result[k] for k in ['status','sessions','native_membership_change_days','long_off_cadence_guard_removal_days','p3_target_changed_decisions','probe_target_changed_decisions','recycle_target_changed_decisions','new_accounts']})


if __name__=='__main__':main()
