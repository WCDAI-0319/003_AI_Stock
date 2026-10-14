"""Causal fixed OHLCV research rules; all target weights decided at close.

Cadence refreshes membership, while the unchanged engine tracks carried weights
daily. Immediate invalid-quote/universe/shock guards can remove carried names.
No execution-day quotes, future labels, year branches or winner blacklists.
"""
from datetime import date
from pathlib import Path
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from signals import features as baseline_features, targets as baseline_targets

FAMILIES = ['multiscale_fast','multiscale_mid','multiscale_long','breakout20',
            'breakout60','breakout120','pullback','acceleration']


def _config(family, lookback, n, cadence, variant='default', **changes):
    c=dict(family=family, lookback=lookback, n=n, cadence=cadence, variant=variant,
        price_min=5., liquidity_min=20_000_000., universe=500, floor=.65,
        exposure=1., trend=20 if lookback<=40 else 60, weighting='equal',
        coverage=.95, shock=.30, shock_window=60)
    c.update(changes)
    c['id']=f'S70_{family}_L{lookback}_N{n}_{cadence}_{variant}'
    return c


def grid():
    configs=[]
    for lookback in [10,20,40,60,120,180,240]:
        for n in [8,12,20,30]:
            for cadence in ['daily','weekly','monthly']:
                configs.append(_config('momentum',lookback,n,cadence))
    horizons=dict(multiscale_fast=60,multiscale_mid=120,multiscale_long=240,
        breakout20=20,breakout60=60,breakout120=120,pullback=120,acceleration=120)
    for family in FAMILIES:
        for n in [8,12,20,30]:
            for cadence in ['daily','weekly','monthly']:
                configs.append(_config(family,horizons[family],n,cadence))
    variants={'defensive':dict(floor=.4),'full_exposure':dict(floor=1.),
        'liquid':dict(price_min=10.,liquidity_min=50_000_000.,universe=300),
        'broad':dict(liquidity_min=10_000_000.,universe=800),
        'long_trend':dict(trend=120),'inverse_vol':dict(weighting='inverse_vol')}
    for family,lookback in [('momentum',20),('multiscale_mid',120)]:
        for n in [12,20,30]:
            for variant,changes in variants.items():
                configs.append(_config(family,lookback,n,'weekly',variant,**changes))
    for family in ['rev_i1','rev_i1_i2','rev_confirmed_top70']:
        for n in [12,20,30]:
            for cadence in ['daily','weekly']:
                for weighting in ['equal','score']:
                    configs.append(_config(family,20,n,cadence,f'revenue_{weighting}',
                        weighting=weighting,revenue_max_age_days=120,green_proxy=True))
    return configs


def rolling_core(configs=None):
    return [c for c in (grid() if configs is None else configs)
        if c['variant']=='default' and c['cadence']=='weekly' and c['n'] in [12,20]
        and (c['family'] in FAMILIES or
             (c['family']=='momentum' and c['lookback'] in [20,40,120,240]))]


def refresh_mask(dates,cadence):
    if cadence=='daily': return np.ones(len(dates),dtype=bool)
    known=[date.fromisoformat(str(d)[:10]) for d in dates]
    keys=[(d.isocalendar().year,d.isocalendar().week) if cadence=='weekly'
          else (d.year,d.month) for d in known]
    if cadence not in ['weekly','monthly']: raise ValueError('unknown cadence')
    return np.array([i==0 or keys[i]!=keys[i-1] for i in range(len(keys))])


def features(p):
    f=baseline_features(p)
    frame=pd.DataFrame(f['index'])
    observed=pd.DataFrame(np.isfinite(p['close']) & (p['close']>0))
    for lookback in [10,20,40,60,120,180,240]:
        if f'mom{lookback}' not in f:
            f[f'mom{lookback}']=frame.pct_change(lookback,fill_method=None).to_numpy()
            f[f'coverage{lookback}']=observed.rolling(lookback+1,
                min_periods=lookback+1).sum().to_numpy()>=(lookback+1)*.95
    for lookback in [20,60,120]:
        f[f'ma{lookback}']=frame.rolling(lookback,min_periods=lookback).mean().to_numpy()
        f[f'prior_high{lookback}']=frame.shift(1).rolling(lookback,
            min_periods=lookback).max().to_numpy()
    f['refresh']={cadence:refresh_mask(p['dates'],cadence)
                  for cadence in ['daily','weekly','monthly']}
    age=np.asarray(p.get('revenue_age_days',np.full_like(p['close'],np.nan)))
    current=np.asarray(p.get('revenue_yoy_pct',np.full_like(p['close'],np.nan)))
    previous=np.asarray(p.get('prior_revenue_yoy_pct',np.full_like(p['close'],np.nan)))
    f['revenue_available']=np.isfinite(age)&(age>=0)&(age<=120)
    f['revenue_confirmed']=f['revenue_available']&np.isfinite(current)&np.isfinite(previous)&(current>0)&(current>previous)
    rank_ok=p['eligible']&np.isfinite(p['close'])&(p['close']>0)&(p['volume']>0)&(~f['shock'])&np.isfinite(f['mom20'])
    f['revenue_rank20']=pd.DataFrame(f['mom20']).where(rank_ok).rank(axis=1,pct=True).to_numpy()
    return f


def _score(f,cfg,i):
    def logmom(k): return np.log1p(np.maximum(f[f'mom{k}'][i],-.999999))
    family=cfg['family']; lookback=cfg['lookback']
    guard=f[f'mom{lookback}'][i]>0
    if family.startswith('rev_'):
        percentile=f['revenue_rank20'][i]
        confirmed=f['revenue_confirmed'][i]; available=f['revenue_available'][i]
        factor=np.where(confirmed,1.4,np.where(available,.5,1.))**1.3
        if family!='rev_i1': factor*=np.where(confirmed,1.25,np.where(available,.75,1.))
        momentum=(.5+percentile)**1.3
        if cfg.get('green_proxy') and f['market_on'][i]:
            momentum*=((1.+1.5*(percentile-.5))/(.5+percentile))**1.2
        score=factor*momentum
        if family=='rev_confirmed_top70': guard &= confirmed&(percentile>=.70)
    elif family=='momentum': score=logmom(lookback)
    elif family=='multiscale_fast': score=.5*logmom(10)+.35*logmom(20)+.15*logmom(60)
    elif family=='multiscale_mid': score=.25*logmom(20)+.35*logmom(60)+.4*logmom(120)
    elif family=='multiscale_long': score=.5*logmom(120)+.3*logmom(180)+.2*logmom(240)
    elif family.startswith('breakout'):
        distance=f['index'][i]/f[f'prior_high{lookback}'][i]-1.
        score=.5*logmom(lookback)+3.*distance
        guard &= distance>=-.03
    elif family=='pullback':
        score=.5*logmom(120)+.5*logmom(40)-logmom(10)
        guard &= (f['mom40'][i]>0)&(f['mom10'][i]<0)&(f['mom10'][i]>-.15)
    elif family=='acceleration':
        score=logmom(20)-logmom(60)/3.+.3*logmom(120)
        guard &= f['mom20'][i]>0
    else: raise ValueError(f'unknown signal family {family}')
    return score,guard


def targets(p,f,cfg,exclude=()):
    if cfg.get('family')=='baseline':
        return baseline_targets(p,f,cfg,exclude)
    close=p['close']; weights=np.zeros_like(close)
    excluded=np.isin(p['codes'],['0050',*exclude])
    carried=np.zeros(close.shape[1])
    for i in range(len(close)):
        safe=(p['eligible'][i]&np.isfinite(close[i])&(close[i]>=cfg['price_min'])
            &np.isfinite(p['volume'][i])&(p['volume'][i]>0)&(~excluded)
            &(~f['shock'][i])&np.isfinite(f['vol'][i])
            &(f['liquidity'][i]>=cfg['liquidity_min'])&f[f'coverage{cfg["lookback"]}'][i])
        score,entry_guard=_score(f,cfg,i)
        if f['refresh'][cfg['cadence']][i]:
            ok=safe&entry_guard&np.isfinite(score)&(f['index'][i]>=f[f'ma{cfg["trend"]}'][i])
            ix=np.flatnonzero(ok)
            ix=ix[np.argsort(-f['liquidity'][i,ix],kind='stable')[:cfg['universe']]]
            chosen=ix[np.argsort(-score[ix],kind='stable')[:cfg['n']]]
            exposure=cfg['exposure'] if f['market_on'][i] else cfg['floor']
            carried[:]=0.
            if len(chosen):
                if cfg['weighting']=='equal': carried[chosen]=exposure/cfg['n']
                elif cfg['weighting']=='inverse_vol':
                    inverse=1./np.maximum(f['vol'][i,chosen],.005)
                    # Partial breadth keeps proportional cash; no concentration exception.
                    carried[chosen]=np.minimum(.15,inverse/inverse.sum()*exposure*len(chosen)/cfg['n'])
                elif cfg['weighting']=='score':
                    conviction=np.maximum(score[chosen],1e-12)
                    carried[chosen]=np.minimum(.15,conviction/conviction.sum()*exposure*len(chosen)/cfg['n'])
                else: raise ValueError('unknown weighting')
        carried[~safe]=0.
        weights[i]=carried
    return weights
