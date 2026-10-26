"""New signal inputs from exact existing source features and financial cache."""
from pathlib import Path
import hashlib
import numpy as np
from beta_momentum_20261026 import rolling_beta,beta_targets
from repaired_baseline_20261021 import extend_financial


def build_native(exp,period,full,f,local):
    root=Path(__file__).resolve().parents[1]
    guard=exp.guard(period)
    np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    for k in [10,20]:np.testing.assert_allclose(guard['mom'+str(k)],f['r'+str(k)],rtol=1e-12,atol=1e-12,equal_nan=True)
    cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    assert cfg['mixture']=='m10_20_60' and cfg['lookback']==60 and cfg['market_trend']==60 and cfg['activity']=='none' and cfg['revenue']=='i1_i2'
    financial_path=root.parent/'research_70x/revenue_asof_history.npz'
    assert hashlib.sha256(financial_path.read_bytes()).hexdigest()=='b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    with np.load(financial_path,allow_pickle=False) as z:financial=dict(z)
    enriched=extend_financial(full,financial)
    age=enriched['revenue_age_days'];current=enriched['revenue_yoy_pct'];previous=enriched['prior_revenue_yoy_pct']
    available=np.isfinite(age)&(age>=0)&(age<=120)
    confirmed=available&np.isfinite(current)&np.isfinite(previous)&(current>0)&(current>previous)
    e=list(full['codes']).index('0050')
    sf=dict(index=guard['index'],vol=guard['vol'],liquidity=guard['liquidity'],shock=guard['shock'],coverage60=f['coverage60'],ma60=f['ma60'],market_on_by_trend={60:f['index'][:,e]>=f['ma60'][:,e]},revenue_available=available,revenue_confirmed=confirmed)
    for k in [10,20,60]:sf['mom'+str(k)]=f['r'+str(k)]
    beta_path=local/'diagnosis'/(period+'_beta60.npz')
    if beta_path.exists():
        with np.load(beta_path,allow_pickle=False) as z:
            assert np.array_equal(z['dates'],full['dates']) and np.array_equal(z['codes'],full['codes'])
            beta=z['beta']
    else:
        observed=np.isfinite(full['close'])&(full['close']>0)
        beta=rolling_beta(f['index'],observed,e,60)
        np.savez_compressed(beta_path,dates=full['dates'],codes=full['codes'],beta=beta)
    targets,active=beta_targets(full,sf,cfg,beta)
    # Causal signal-prefix check without any portfolio execution or old replay.
    n=min(400,len(targets))
    subpanel={k:v if k=='codes' else v[:n] for k,v in full.items()}
    subfeatures={k:{m:a[:n] for m,a in v.items()} if isinstance(v,dict) else v[:n] for k,v in sf.items()}
    prefix,_=beta_targets(subpanel,subfeatures,cfg,beta[:n])
    assert np.array_equal(targets[:n],prefix)
    return targets,dict(beta_path=beta_path.relative_to(root).as_posix(),beta_sha256=hashlib.sha256(beta_path.read_bytes()).hexdigest(),active_days=int(active.sum()),signal_prefix_exact_rows=n,financial_vintage='UNKNOWN_PIT_PROXY_UNCHANGED',source_features='exact existing guard/index/coverage/momentum; no old targets recalculated')
