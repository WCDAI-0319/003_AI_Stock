"""Causal complete-pair market residual momentum, no fitted hyperparameters."""
import numpy as np
import pandas as pd


def rolling_beta(index,observed,etf,window):
    x=np.asarray(index,float);seen=np.asarray(observed,bool)
    if x.ndim!=2 or seen.shape!=x.shape or not isinstance(window,int) or window<2:raise ValueError('paired index/observation axes and positive variance window required')
    r=np.full_like(x,np.nan)
    valid=seen[1:]&seen[:-1]&np.isfinite(x[1:])&np.isfinite(x[:-1])&(x[1:]>0)&(x[:-1]>0)
    ratio=np.divide(x[1:],x[:-1],out=np.ones_like(x[1:]),where=valid)
    r[1:]=np.where(valid,np.log(ratio),np.nan)
    frame=pd.DataFrame(r);market=frame[int(etf)]
    variance=market.rolling(window,min_periods=window).var().to_numpy()
    covariance=frame.rolling(window,min_periods=window).cov(market).to_numpy()
    beta=np.divide(covariance,variance[:,None],out=np.full_like(covariance,np.nan),where=np.isfinite(variance[:,None])&(variance[:,None]>0))
    return beta


def residual_score(score,beta,market_score,eligible):
    score=np.asarray(score,float);beta=np.asarray(beta,float);eligible=np.asarray(eligible,bool)
    if score.ndim!=1 or beta.shape!=score.shape or eligible.shape!=score.shape:raise ValueError('one score/beta/eligibility vector required')
    active=bool(eligible.any() and np.isfinite(market_score) and np.isfinite(beta[eligible]).all())
    out=score.copy()
    if active:out[eligible]-=beta[eligible]*market_score
    return out,active


def beta_targets(panel,features,cfg,beta):
    """Isolate the original signals_cash function; replace only one score seam."""
    import sys,inspect,textwrap,hashlib
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/'CODE/c1_independent_cash'))
    import signals_cash
    source_path=root/'CODE/c1_independent_cash/signals_cash.py'
    if hashlib.sha256(source_path.read_bytes()).hexdigest()!='4c366818a98cce61b13a524cdf4ed18a2b8ff076c12deff89524f833d3027948':raise ValueError('Frozen signal source changed')
    if cfg.get('family')!='mixture' or cfg.get('period')!=1:raise ValueError('Fixed daily mixture branch only')
    beta=np.asarray(beta,float)
    if beta.shape!=panel['close'].shape:raise ValueError('Beta target axes')
    source=textwrap.dedent(inspect.getsource(signals_cash.targets))
    needle="on=f['market_on_by_trend'][c['market_trend']][i]"
    if source.count(needle)!=1:raise ValueError('Original signal score seam changed')
    source=source.replace(needle,needle+"\n            score,_used=_residual_score(score,_beta[i],score[etf],ok)\n            _active.append(_used)")
    active=[];namespace=dict(signals_cash.targets.__globals__,_beta=beta,_residual_score=residual_score,_active=active)
    exec(compile(source,'<beta-residual-original-signal>','exec'),namespace)
    weights=namespace['targets'](panel,features,cfg)
    return weights,np.asarray(active,bool)


def price_only_targets(panel,features,cfg):
    import sys,hashlib
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/'CODE/c1_independent_cash'))
    import signals_cash
    if hashlib.sha256((root/'CODE/c1_independent_cash/signals_cash.py').read_bytes()).hexdigest()!='4c366818a98cce61b13a524cdf4ed18a2b8ff076c12deff89524f833d3027948':raise ValueError('Frozen signal source changed')
    return signals_cash.targets(panel,features,dict(cfg,revenue='none'))
