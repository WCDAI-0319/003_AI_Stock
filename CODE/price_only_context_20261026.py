"""Price-only signal source-confidence ablation, exact existing price features."""
import numpy as np
from beta_momentum_20261026 import price_only_targets


def build_native(exp,period,full,f,local):
    guard=exp.guard(period)
    np.testing.assert_allclose(guard['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
    for k in [10,20]:np.testing.assert_allclose(guard['mom'+str(k)],f['r'+str(k)],rtol=1e-12,atol=1e-12,equal_nan=True)
    cfg=exp.catalog['strategies']['preopen']['settings']['cfg']
    assert cfg['mixture']=='m10_20_60' and cfg['lookback']==60 and cfg['market_trend']==60 and cfg['activity']=='none'
    e=list(full['codes']).index('0050')
    sf=dict(index=guard['index'],vol=guard['vol'],liquidity=guard['liquidity'],shock=guard['shock'],coverage60=f['coverage60'],ma60=f['ma60'],market_on_by_trend={60:f['index'][:,e]>=f['ma60'][:,e]})
    for k in [10,20,60]:sf['mom'+str(k)]=f['r'+str(k)]
    targets=price_only_targets(full,sf,cfg)
    n=min(400,len(targets));subpanel={k:v if k=='codes' else v[:n] for k,v in full.items()}
    subfeatures={k:{m:a[:n] for m,a in v.items()} if isinstance(v,dict) else v[:n] for k,v in sf.items()}
    prefix=price_only_targets(subpanel,subfeatures,cfg);assert np.array_equal(targets[:n],prefix)
    return targets,dict(signal_prefix_exact_rows=n,revenue='none',financial_arrays_consumed=False,source_features='exact original guard/index/coverage/momentum; no financial source/vintage certification',parent_revenue=cfg['revenue'])
