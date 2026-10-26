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
