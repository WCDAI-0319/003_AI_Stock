"""Descriptive saved-target economics. No account engine or signal selection."""
import numpy as np
import pandas as pd


def anchor_targets(raw,index,drift=False):
    """Keep original membership/exposure; replace only within-set allocation."""
    w,p=[np.asarray(x,float) for x in [raw,index]]
    if w.shape!=p.shape or w.ndim!=2 or not np.isfinite(w).all() or (w<0).any():raise ValueError('finite nonnegative target axes')
    out=w.copy()
    for j in range(1,len(w)):
        present=w[j]>0
        if not np.array_equal(present,w[j-1]>0) or not present.any():continue
        carried=out[j-1].copy()
        if drift:
            valid=np.isfinite(p[j])&np.isfinite(p[j-1])&(p[j]>0)&(p[j-1]>0)
            if not valid[present].all():continue
            ratio=np.ones(w.shape[1]);np.divide(p[j],p[j-1],out=ratio,where=valid)
            carried*=ratio
        if carried.sum()>0:out[j]=carried/carried.sum()*w[j].sum()
    assert np.array_equal(out>0,w>0)
    np.testing.assert_allclose(out.sum(axis=1),w.sum(axis=1),rtol=1e-13,atol=1e-14)
    return out


def core_shadow(index,weights):
    """Exact original core-dependent formula; quotes/features otherwise shared."""
    x,w=[np.asarray(v,float) for v in [index,weights]]
    if x.shape!=w.shape:raise ValueError('shadow axes')
    r=np.zeros_like(x);valid=np.isfinite(x[1:])&np.isfinite(x[:-1])&(x[:-1]>0)
    np.divide(x[1:],x[:-1],out=r[1:],where=valid)
    r[1:]=np.where(valid,r[1:]-1.,0.)
    shadow=np.ones(len(x));shadow[1:]=np.cumprod(1+np.sum(w[:-1]*r[1:],axis=1))
    out=dict(shadow=shadow,core_ma20=pd.Series(shadow).rolling(20,min_periods=20).mean().to_numpy())
    for k in [20,60]:
        v=np.full(len(x),np.nan);v[k:]=shadow[k:]/shadow[:-k]-1.;out['shadow_r'+str(k)]=v
    return out


def forward_returns(index,horizon):
    """Decision t uses index[t-1]; endpoint t+horizon-1; never extrapolate."""
    x=np.asarray(index,float)
    if x.ndim!=2 or horizon<1:raise ValueError('positive horizon / 2d index')
    out=np.full_like(x,np.nan)
    if horizon>=len(x):return out
    start=x[:-horizon];end=x[horizon:]
    valid=np.isfinite(start)&np.isfinite(end)&(start>0)&(end>0)
    ratio=np.full_like(start,np.nan)
    np.divide(end,start,out=ratio,where=valid)
    out[1:len(x)-horizon+1]=ratio-1
    return out


def roundtrip_net(gross,fee=.0035):
    return (1+np.asarray(gross))*(1-fee)/(1+fee)-1


def target_events(weights,core,long):
    w,c,l=[np.asarray(v,float) for v in [weights,core,long]]
    if w.ndim!=2 or w.shape!=c.shape or w.shape!=l.shape:raise ValueError('target axes')
    prior=np.concatenate([w[:1],w[:-1]])
    oldraw=np.concatenate([(c+l)[:1],(c+l)[:-1]])
    raw=c+l;eps=1e-10
    changed=np.abs(w-prior)>eps
    out=np.full(w.shape,'UNCHANGED',dtype='<U24')
    out[changed]='WEIGHT_UPDATE'
    out[changed&(prior<=eps)&(w>eps)&(oldraw<=eps)]='POOL_ENTRY'
    out[changed&(prior<=eps)&(w>eps)&(oldraw>eps)]='POLICY_REENTRY'
    out[changed&(w<=eps)&(prior>eps)&(raw<=eps)]='POOL_EXIT'
    out[changed&(w<=eps)&(prior>eps)&(raw>eps)]='POLICY_RISK_EXIT'
    return out
