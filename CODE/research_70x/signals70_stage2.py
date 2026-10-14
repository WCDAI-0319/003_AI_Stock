"""Immutable-stage extension: fast mixtures and known-session refresh cadence."""
import numpy as np
import pandas as pd
import signals70

MIXTURES={
 'm5_10_20':[(5,.2),(10,.4),(20,.4)],
 'm10_20_40':[(10,.4),(20,.4),(40,.2)],
 'm10_20_60':[(10,.5),(20,.35),(60,.15)],
 'm20_40_60':[(20,.5),(40,.3),(60,.2)],
 'accel10_20_40':[(10,.7),(20,.5),(40,-.2)],
 'm10_20':[(10,.5),(20,.5)],
 'm5_20':[(5,.3),(20,.7)]}


def config(mixture,n,period,variant='default',**changes):
    lb=max(k for k,w in MIXTURES[mixture])
    c=dict(stage=2,family='s2_fast',mixture=mixture,n=n,period=period,
        variant=variant,lookback=lb,price_min=5.,liquidity_min=20_000_000.,
        universe=500,floor=.65,exposure=1.,market_trend=120,
        trend=20 if lb<=40 else 60,weighting='equal',revenue='none')
    c.update(changes)
    c['id']=f'S70S2_{mixture}_N{n}_P{period}_{variant}'
    return c


def grid():
    g=[config(mix,n,period) for mix in MIXTURES for n in [8,9,10,12]
       for period in [2,3,5,10]]
    variants={'liq5m':dict(liquidity_min=5_000_000.,universe=800),
        'liq10m':dict(liquidity_min=10_000_000.,universe=800),
        'liq50m':dict(liquidity_min=50_000_000.),
        'exposure85':dict(exposure=.85),
        'inverse_vol':dict(weighting='inverse_vol'),'trend20':dict(trend=20)}
    for mix in ['m10_20_60','m10_20_40']:
        for n in [8,10,12]:
            for period in [3,5]:
                g.extend(config(mix,n,period,variant,**changes) for variant,changes in variants.items())
    for mix in ['m10_20_60','m10_20_40']:
        for n in [8,10,12]:
            for floor in [0.,.2,.4]:
                for ma in [60,120,200]:
                    g.append(config(mix,n,5,f'risk_F{floor}_MA{ma}',floor=floor,market_trend=ma))
    for mix in ['m10_20_60','m10_20_40']:
        for n in [8,10,12]:
            for period in [3,5]:
                for revenue in ['i1_i2','confirmed70']:
                    g.append(config(mix,n,period,f'rev_{revenue}',revenue=revenue))
    return g


def rolling_core(configs=None):
    return [c for c in (grid() if configs is None else configs) if
        c['variant']=='default' and c['mixture'] in ['m10_20_60','m10_20_40','m5_10_20']
        and c['n'] in [9,12] and c['period'] in [3,5]]


def session_refresh(length,period):
    if period not in [2,3,5,10]: raise ValueError('undeclared session period')
    return np.arange(length)%period==0


def features(p):
    f=signals70.features(p)
    frame=pd.DataFrame(f['index'])
    observed=pd.DataFrame(np.isfinite(p['close'])&(p['close']>0))
    f['mom5']=frame.pct_change(5,fill_method=None).to_numpy()
    f['coverage5']=observed.rolling(6,min_periods=6).sum().to_numpy()>=6*.95
    b=list(p['codes']).index('0050')
    f['market_on_by_trend']={120:f['market_on']}
    for k in [60,200]:
        f['market_on_by_trend'][k]=f['index'][:,b]>=frame[b].rolling(k,min_periods=k).mean().to_numpy()
    return f


def targets(p,f,cfg,exclude=()):
    if cfg.get('stage')!=2: return signals70.targets(p,f,cfg,exclude)
    close=p['close']; output=np.zeros_like(close); carried=np.zeros(close.shape[1])
    refresh=session_refresh(len(close),cfg['period'])
    excluded=np.isin(p['codes'],['0050',*exclude])
    for i in range(len(close)):
        safe=(p['eligible'][i]&np.isfinite(close[i])&(close[i]>=cfg['price_min'])
            &np.isfinite(p['volume'][i])&(p['volume'][i]>0)&(~excluded)&(~f['shock'][i])
            &np.isfinite(f['vol'][i])&(f['liquidity'][i]>=cfg['liquidity_min'])
            &f[f'coverage{cfg["lookback"]}'][i])
        if refresh[i]:
            score=np.zeros(close.shape[1])
            for k,w in MIXTURES[cfg['mixture']]:
                score+=w*np.log1p(np.maximum(f[f'mom{k}'][i],-.999999))
            ok=safe&np.isfinite(score)&(f[f'mom{cfg["lookback"]}'][i]>0)
            ok&=f['index'][i]>=f[f'ma{cfg["trend"]}'][i]
            on=f['market_on_by_trend'][cfg['market_trend']][i]
            if cfg['revenue']!='none':
                percentile=pd.Series(score).where(ok).rank(pct=True).to_numpy()
                confirmed=f['revenue_confirmed'][i];available=f['revenue_available'][i]
                factors=np.where(confirmed,1.4,np.where(available,.5,1.))**1.3
                factors*=np.where(confirmed,1.25,np.where(available,.75,1.))
                momentum=(.5+percentile)**1.3
                if on: momentum*=((1.+1.5*(percentile-.5))/(.5+percentile))**1.2
                score=factors*momentum
                if cfg['revenue']=='confirmed70': ok&=confirmed&(percentile>=.7)
            ix=np.flatnonzero(ok)
            ix=ix[np.argsort(-f['liquidity'][i,ix],kind='stable')[:cfg['universe']]]
            chosen=ix[np.argsort(-score[ix],kind='stable')[:cfg['n']]]
            exposure=cfg['exposure'] if on else cfg['floor']
            carried[:]=0.
            if len(chosen):
                if cfg['weighting']=='equal': carried[chosen]=exposure/cfg['n']
                else:
                    inverse=1./np.maximum(f['vol'][i,chosen],.005)
                    carried[chosen]=np.minimum(.14,inverse/inverse.sum()*exposure*len(chosen)/cfg['n'])
        carried[~safe]=0.
        output[i]=carried
    return output
