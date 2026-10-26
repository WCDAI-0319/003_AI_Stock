"""Self-financing target-reference feature; never an executable account return."""
import numpy as np
import pandas as pd


def retained_nav(previous,target,fee):
    p,w=[np.asarray(v,float) for v in [previous,target]]
    if p.ndim!=1 or p.shape!=w.shape or not np.isfinite(p).all() or not np.isfinite(w).all() or (p<0).any() or (w<0).any() or p.sum()>1+1e-8 or w.sum()>1+1e-8 or not np.isfinite(fee) or not 0<=fee<1:raise ValueError('Finite unlevered risky weights and one-way fee required')
    if fee==0 or np.array_equal(p,w):return 1.
    active=(p>0)|(w>0);p=p[active];w=w[active]
    low,high=0.,1.
    for _ in range(64):
        q=(low+high)/2
        if q+fee*np.abs(q*w-p).sum()>1:high=q
        else:low=q
    return (low+high)/2


def net_core_shadow(index,weights,fee=.0035):
    x,w=[np.asarray(v,float) for v in [index,weights]]
    if x.ndim!=2 or x.shape!=w.shape or not len(x) or not np.isfinite(w).all() or (w<0).any() or (w.sum(1)>1+1e-8).any():raise ValueError('Same price/reference-target axes, no leverage')
    r=np.zeros_like(x);valid=np.isfinite(x[1:])&np.isfinite(x[:-1])&(x[:-1]>0)
    np.divide(x[1:],x[:-1],out=r[1:],where=valid);r[1:]=np.where(valid,r[1:]-1.,0.)
    shadow=np.ones(len(x));keep=np.ones(len(x));turnover=np.zeros(len(x));previous=np.zeros(x.shape[1])
    for j in range(1,len(x)):
        target=w[j-1];q=retained_nav(previous,target,fee);factor=1+float(np.sum(target*r[j]))
        if q<=0 or not np.isfinite(factor) or factor<=0:raise ValueError('Positive reference NAV required')
        turnover[j]=np.abs(q*target-previous).sum();keep[j]=q
        if abs(q+fee*turnover[j]-1)>1e-12:raise ValueError('Virtual self-financing identity')
        shadow[j]=shadow[j-1]*q*factor;previous=target*(1+r[j])/factor
    result=dict(shadow=shadow,core_ma20=pd.Series(shadow).rolling(20,min_periods=20).mean().to_numpy(),shadow_retained_nav=keep,shadow_equity_turnover=turnover)
    for k in [20,60]:
        values=np.full(len(x),np.nan);values[k:]=shadow[k:]/shadow[:-k]-1.;result['shadow_r'+str(k)]=values
    return result
