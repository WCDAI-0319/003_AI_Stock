"""Exact endpoint certificates from saved fractions and consumed signal features."""
import numpy as np


def probe_endpoint(bad,good,etf):
    bad,good=np.asarray(bad,bool),np.asarray(good,bool)
    if bad.ndim!=2 or bad.shape!=good.shape or not 0<=etf<bad.shape[1]:raise ValueError('Aligned probe masks/ETF required')
    bad=bad.copy();bad[:,etf]=False
    restore=np.ones(bad.shape[1]);confirm=np.zeros(bad.shape[1],int);last_bad=np.full(bad.shape[1],-1,int)
    for i in range(bad.shape[1]):
        hits=np.flatnonzero(bad[:,i])
        if not len(hits):continue
        last_bad[i]=int(hits[-1]);runs=good[last_bad[i]+1:,i]&~bad[last_bad[i]+1:,i]
        edges=np.diff(np.r_[False,runs,False].astype(int));starts=np.flatnonzero(edges==1);ends=np.flatnonzero(edges==-1)
        increments=int(np.sum((ends-starts)//3));restore[i]=min(1.,.25*increments)
        if restore[i]<1 and len(runs) and runs[-1]:confirm[i]=int((ends[-1]-starts[-1])%3)
    return dict(restore=restore,confirm=confirm,blocked=restore<1,last_bad=last_bad)


def probe_state(features,etf,prefix_rows):
    n=int(prefix_rows)-1
    if n<0 or any(len(features[k])<n for k in ['r20','r5','index','ma20']):raise ValueError('Consumed feature prefix required')
    f={k:np.asarray(features[k])[:n] for k in ['r20','r5','index','ma20']}
    relative=f['r20']-f['r20'][:,etf,None]
    valid=np.isfinite(relative)&np.isfinite(f['ma20'])&np.isfinite(f['index'])
    bad=valid&(relative<-.15)&(f['index']<f['ma20']);bad[:,etf]=False
    good=valid&(f['index']>=f['ma20'])&np.isfinite(f['r5'])&np.isfinite(f['r5'][:,etf,None])&(f['r5']-f['r5'][:,etf,None]>0)
    return dict(probe_endpoint(bad,good,etf),last_consumed_signal_index=n-1,source_rows=n)


def p3_endpoint(features,ready,fractions,etf,recipe):
    wanted=dict(kind='dynamic',source='core_market',threshold=-.05,high=.75,low=0.,market_gate=True)
    if any(recipe.get(k)!=v for k,v in wanted.items()):raise ValueError('Only exact selected160x dynamic recipe supported')
    current=np.asarray(fractions,float);ready=np.asarray(ready,bool);n=len(current)
    if not n or len(ready)<n-1 or not np.isfinite(current).all() or current[0]!=recipe['low']:raise ValueError('Saved full fraction path and initial state required')
    good=0;active=0
    for t in range(1,n):
        j=t-1;before=float(current[t-1]);after=float(current[t])
        if not ready[j]:
            if after!=before:raise ValueError('P3 fraction changed on inactive row')
            continue
        active+=1
        market_good=bool(np.isfinite(features['ma60'][j,etf]) and features['market'][j]>=features['ma60'][j,etf])
        relative=features['shadow_r60'][j]-features['r60'][j,etf]
        entry=bool(np.isfinite(relative) and relative<recipe['threshold'])
        recover=bool(features['shadow_r20'][j]-features['r20'][j,etf]>0 and features['shadow'][j]>=features['core_ma20'][j])
        if before>recipe['low'] and recover:
            if good==2:
                if after!=max(recipe['low'],before-.25):raise ValueError('P3 third-recovery transition mismatch')
                good=0
            else:
                if after!=before:raise ValueError('P3 premature recovery transition')
                good+=1
        elif entry and not recover and (market_good or not recipe.get('market_gate',True)):
            if after!=recipe['high']:raise ValueError('P3 entry transition mismatch')
            good=0
        else:
            if after!=before:raise ValueError('P3 unchanged transition mismatch')
            good=0
    if current[-1]<=recipe['low'] and good:raise ValueError('P3 counter below low')
    return dict(current=float(current[-1]),good=good,active_fraction_transitions_checked=active,last_consumed_signal_index=n-2)
