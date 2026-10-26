"""One declared sign-path eligibility adaptation; no paper replication claim."""
import numpy as np
import pandas as pd


def information_discreteness(index,observed,window=60):
    x=np.asarray(index,float);seen=np.asarray(observed,bool)
    if x.ndim!=2 or x.shape!=seen.shape or not isinstance(window,int) or window<2:raise ValueError('Observed price axes and fixed positive window required')
    valid=np.zeros_like(seen);valid[1:]=seen[1:]&seen[:-1]&np.isfinite(x[1:])&np.isfinite(x[:-1])&(x[1:]>0)&(x[:-1]>0)
    change=np.zeros_like(x);change[1:]=x[1:]-x[:-1]
    positive=pd.DataFrame(np.where(valid,(change>0).astype(float),np.nan)).rolling(window,min_periods=window).sum().to_numpy()
    negative=pd.DataFrame(np.where(valid,(change<0).astype(float),np.nan)).rolling(window,min_periods=window).sum().to_numpy()
    sign=np.full_like(x,np.nan)
    if len(x)>window:
        known=np.isfinite(x[window:])&np.isfinite(x[:-window])&(x[window:]>0)&(x[:-window]>0)
        sign[window:]=np.where(known,np.sign(x[window:]-x[:-window]),np.nan)
    return sign*(negative-positive)/window


def continuity_filter(eligible,discreteness):
    ok=np.asarray(eligible,bool);ids=np.asarray(discreteness,float)
    if ok.ndim!=1 or ok.shape!=ids.shape or (np.abs(ids[np.isfinite(ids)])>1+1e-12).any():raise ValueError('Eligibility and bounded path statistic required')
    active=bool(ok.any() and np.isfinite(ids[ok]).all())
    return (ok&(ids<0) if active else ok.copy()),active


def path_targets(panel,features,cfg,discreteness):
    import sys,inspect,textwrap,hashlib
    from pathlib import Path
    root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'CODE/c1_independent_cash'));import signals_cash
    source_path=root/'CODE/c1_independent_cash/signals_cash.py'
    if hashlib.sha256(source_path.read_bytes()).hexdigest()!='4c366818a98cce61b13a524cdf4ed18a2b8ff076c12deff89524f833d3027948':raise ValueError('Original signal source changed')
    if cfg.get('family')!='mixture' or cfg.get('period')!=1 or cfg.get('signal_source')=='legacy':raise ValueError('Fixed local daily mixture branch only')
    ids=np.asarray(discreteness,float)
    if ids.shape!=panel['close'].shape:raise ValueError('Path/core axes')
    source=textwrap.dedent(inspect.getsource(signals_cash.targets));needle="on=f['market_on_by_trend'][c['market_trend']][i]"
    if source.count(needle)!=1:raise ValueError('Original pre-financial eligibility seam changed')
    source=source.replace(needle,"_before_count=int(ok.sum())\n            ok,_used=_continuity_filter(ok,_ids[i])\n            _active.append(_used)\n            _removed.append(_before_count-int(ok.sum()))\n            "+needle)
    active=[];removed=[];namespace=dict(signals_cash.targets.__globals__,_continuity_filter=continuity_filter,_ids=ids,_active=active,_removed=removed)
    exec(compile(source,'<sign-path-original-core-eligibility>','exec'),namespace)
    targets=namespace['targets'](panel,features,cfg)
    return targets,np.asarray(active,bool),np.asarray(removed,int)
