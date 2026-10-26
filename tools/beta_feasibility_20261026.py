"""Historical source-bound beta rank feasibility; no account or signal replay."""
from pathlib import Path
import sys
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(R/'CODE'))
import target_research_20261026 as t
from beta_momentum_20261026 import rolling_beta,residual_score

def main():
    out=t.D/'BATCH_009_FEASIBILITY.json'
    if out.exists():print('REUSE beta feasibility');return
    assert (t.D/'BATCH_009_DIAGNOSTIC_DECLARATION.json').exists()
    def forbidden(*a,**kw):raise RuntimeError('Historical source diagnosis forbids simulation/planner')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden
    exp=t.Experiment();panel,native,cal,off,full,f,long,ids=t.context(exp,'confirmed_regime_quality','historical')
    guard=exp.guard('historical')
    np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    np.testing.assert_allclose(guard['mom20'],f['r20'],rtol=1e-12,atol=1e-12,equal_nan=True)
    cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    assert cfg['family']=='mixture' and cfg['mixture']=='m10_20_60' and cfg['lookback']==60 and cfg['revenue']=='i1_i2'
    e=list(panel['codes']).index('0050')
    observed=np.isfinite(panel['close'])&(panel['close']>0)
    beta=rolling_beta(f['index'],observed,e,60)
    score=.5*np.log1p(np.maximum(f['r10'],-.999999))+.35*np.log1p(np.maximum(f['r20'],-.999999))+.15*np.log1p(np.maximum(f['r60'],-.999999))
    safe=panel['eligible']&observed&(panel['close']>=cfg['price_min'])&np.isfinite(panel['volume'])&(panel['volume']>0)&~guard['shock']&np.isfinite(guard['vol'])&(guard['liquidity']>=cfg['liquidity_min'])&f['coverage60']
    safe[:,e]=False
    ok=safe&np.isfinite(score)&(f['r60']>0)&(f['index']>=f['ma60'])
    counts=[];active=[];changed=[];finite=[];dispersion=[]
    for j in range(len(score)):
        ix=np.flatnonzero(ok[j]);counts.append(len(ix));finite.append(int(np.isfinite(beta[j,ix]).sum()))
        adjusted,use=residual_score(score[j],beta[j],score[j,e],ok[j]);active.append(use)
        pool=ix[np.argsort(-guard['liquidity'][j,ix],kind='stable')[:cfg['universe']]]
        old=pool[np.argsort(-score[j,pool],kind='stable')[:cfg['n']]]
        new=pool[np.argsort(-adjusted[pool],kind='stable')[:cfg['n']]]
        changed.append(bool(use and not np.array_equal(old,new)))
        if use:dispersion.append(float(np.std(beta[j,ix])))
    cache=t.L/'diagnosis';cache.mkdir(exist_ok=True)
    np.savez_compressed(cache/'historical_beta60.npz',dates=panel['dates'],codes=panel['codes'],beta=beta,active=np.asarray(active),raw_rank_changed=np.asarray(changed))
    result=dict(new_accounts=0,new_forward=0,period='historical',source_inputs=ids,producer_sha256=t.sha(__file__),beta_module_sha256=t.sha(R/'CODE/beta_momentum_20261026.py'),beta_cache_sha256=t.sha(cache/'historical_beta60.npz'),actual_signal_source='CODE/c1_independent_cash/signals_cash.py mixture before i1_i2 percentile/factor, fixed model binds exact cfg',source_signal_sha256=t.sha(R/'CODE/c1_independent_cash/signals_cash.py'),source_index_formula='CODE/src/signals.py price_return_index; currentf and originalguard index verifiedequal; close*cumprod(actions), forwardcarry only, beta requires actual adjacentrawquotes',window=60,historical_days=len(score),days_with_candidates=int(np.count_nonzero(counts)),active_residual_days=int(np.count_nonzero(active)),fallback_days_with_candidates=int(np.count_nonzero((np.asarray(counts)>0)&~np.asarray(active))),changed_raw_top6_order_days=int(np.count_nonzero(changed)),candidate_stock_days=int(sum(counts)),finite_beta_candidate_stock_days=int(sum(finite)),mean_crosssection_beta_std_on_active_days=float(np.mean(dispersion)) if dispersion else None,financial_transform_not_yet_simulated=True,conclusion='SOURCE_BOUND_RANK_MECHANISM_ACTIVE' if any(changed) else 'NO_ACTIONABLE_RANK_CHANGE',limits='Raw prefinancial rank diagnosis only. No forwardreturn profitability, no strategy targets/account replay. Whole-day originalscore fallback when anyoriginalok betaUNKNOWN; no relaxedmissingness.')
    t.put(out,result);t.note('BATCH009 historicalbeta sourcefeasibility '+result['conclusion']+'; active'+str(result['active_residual_days'])+'days, rankchanges'+str(result['changed_raw_top6_order_days'])+';0newaccounts/2026.');print(result)
if __name__=='__main__':main()
