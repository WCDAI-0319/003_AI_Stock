"""Descriptive saved-target economics. No account engine or signal selection."""
import numpy as np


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
