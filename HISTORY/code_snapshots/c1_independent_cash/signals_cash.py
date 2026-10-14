"""Causal diverse signal families and explicitly configurable cash target sleeves."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'research_70x'));sys.path.insert(0,str(ROOT/'src'))
import signals70_stage4 as legacy
from signals70_stage2 import MIXTURES

SIGNAL_FIELDS=['family','mixture','lookback','n','period','revenue','trend','market_trend','floor',
    'exposure','price_min','liquidity_min','universe','weighting','lifecycle','refill','etf_filter',
    'activity','weight_power','cash_target_buffer']


def config(family='mixture',**changes):
    c=dict(family=family,mixture='m10_20_60',lookback=60,n=8,period=2,revenue='none',
        trend=60,market_trend=120,floor=.65,exposure=1.,price_min=5.,liquidity_min=20e6,
        universe=500,weighting='equal',lifecycle='rerank',refill='partial',etf_filter='none',
        activity='none',weight_power=1.,cash_target_buffer=0.)
    c.update(changes);return c


def features(panel):
    f=legacy.features(panel)
    observed=pd.DataFrame(np.isfinite(panel['close'])&(panel['close']>0))
    for k in [5,10,20,40,60,120,180,240]:
        if f'coverage{k}' not in f:f[f'coverage{k}']=observed.rolling(k+1,min_periods=k+1).sum().to_numpy()>=(k+1)*.95
    frame=pd.DataFrame(f['index'])
    for k in [20,60,120]:f[f'prior_high{k}']=frame.shift(1).rolling(k,min_periods=k).max().to_numpy()
    valid=panel['eligible']&np.isfinite(f['mom20'])&(~f['shock'])&(panel['volume']>0)
    f['rank20']=pd.DataFrame(f['mom20']).where(valid).rank(axis=1,pct=True).to_numpy()
    f['rank120']=pd.DataFrame(f['mom120']).where(valid).rank(axis=1,pct=True).to_numpy()
    f['volume_rank']=pd.DataFrame(f['volume_ratio']).where(valid&f['raw_volume_clean']).rank(axis=1,pct=True).to_numpy()
    f['turnover_rank']=pd.DataFrame(f['turnover_ratio']).where(valid).rank(axis=1,pct=True).to_numpy()
    return f


def targets(panel,f,cfg,exclude=()):
    if cfg.get('signal_source')=='legacy':return legacy.targets(panel,f,cfg['legacy_config'],exclude)
    c=config(**{k:cfg[k] for k in SIGNAL_FIELDS if k in cfg})
    if not isinstance(c['period'],int) or c['period']<=0 or c['n']<1:raise ValueError('positive cadence/breadth')
    close=panel['close'];output=np.zeros_like(close);carried=np.zeros(close.shape[1])
    excluded=np.isin(panel['codes'],['0050',*exclude]);etf=list(panel['codes']).index('0050') if '0050' in panel['codes'] else None
    etf_allowed=etf is not None and str(panel['codes'][etf]) not in set(map(str,exclude))
    drift=c['lifecycle'].endswith('drift')
    for i in range(len(close)):
        safe=(panel['eligible'][i]&np.isfinite(close[i])&(close[i]>=c['price_min'])&np.isfinite(panel['volume'][i])
            &(panel['volume'][i]>0)&~excluded&~f['shock'][i]&np.isfinite(f['vol'][i])
            &(f['liquidity'][i]>=c['liquidity_min'])&f[f'coverage{c["lookback"]}'][i])
        if drift and i:
            ratio=np.divide(f['index'][i],f['index'][i-1],out=np.ones(close.shape[1]),
                where=np.isfinite(f['index'][i])&np.isfinite(f['index'][i-1])&(f['index'][i-1]>0))
            grown=carried*ratio;denom=max(0.,1-carried.sum())+grown.sum()
            if denom>0:carried=grown/denom
        keep_safe=safe.copy()
        if c['refill']=='etf' and etf_allowed:
            keep_safe[etf]=np.isfinite(close[i,etf]) and close[i,etf]>0 and panel['volume'][i,etf]>0
        carried[~keep_safe]=0.
        if i%c['period']==0:
            def logmom(k):return np.log1p(np.maximum(f[f'mom{k}'][i],-.999999))
            family=c['family'];guard=f[f'mom{c["lookback"]}'][i]>0
            if family=='mixture':score=sum(w*logmom(k) for k,w in MIXTURES[c['mixture']])
            elif family=='relative_strength':score=.55*f['rank20'][i]+.45*f['rank120'][i];guard&=f['mom120'][i]>0
            elif family.startswith('break'):
                k=int(family[5:]);distance=f['index'][i]/f[f'prior_high{k}'][i]-1
                score=.5*logmom(k)+3*distance;guard&=distance>=-.03
            elif family=='volume_rank':score=(.5+f['rank20'][i])**1.3*(.5+f['volume_rank'][i])**c['weight_power'];guard&=f['raw_volume_clean'][i]
            elif family=='turnover_rank':score=(.5+f['rank20'][i])**1.3*(.5+f['turnover_rank'][i])**c['weight_power']
            elif family=='acceleration':score=logmom(20)-logmom(60)/3+.3*logmom(120);guard&=f['mom20'][i]>0
            elif family=='pullback':score=.5*logmom(120)+.5*logmom(40)-logmom(10);guard&=(f['mom40'][i]>0)&(f['mom10'][i]<0)&(f['mom10'][i]>-.15)
            else:raise ValueError('unknown family:'+family)
            ok=safe&guard&np.isfinite(score)&(f['index'][i]>=f[f'ma{c["trend"]}'][i])
            on=f['market_on_by_trend'][c['market_trend']][i]
            if c['revenue']!='none':
                pct=pd.Series(score).where(ok).rank(pct=True).to_numpy()
                confirmed=f['revenue_confirmed'][i];available=f['revenue_available'][i]
                factors=np.where(confirmed,1.4,np.where(available,.5,1.))**1.3*np.where(confirmed,1.25,np.where(available,.75,1.))
                score=factors*(.5+pct)**1.3
                if on:score*=((1+1.5*(pct-.5))/(.5+pct))**1.2
                if c['revenue']=='confirmed70':ok&=confirmed&(pct>=.7)
            if c['activity']=='volume_confirm':ok&=f['raw_volume_clean'][i]&(f['volume_ratio'][i]>=1.2)
            if c['activity']=='turnover_confirm':ok&=f['turnover_ratio'][i]>=1.2
            ix=np.flatnonzero(ok);ix=ix[np.argsort(-f['liquidity'][i,ix],kind='stable')[:c['universe']]]
            ranked=ix[np.argsort(-np.nan_to_num(score[ix],nan=-np.inf),kind='stable')]
            multiplier=0 if c['lifecycle']=='rerank' else (3 if c['lifecycle'].startswith('buffer3') else 2)
            retained=set(np.flatnonzero(carried>0))&set(ranked[:c['n']*multiplier])
            chosen=[int(j) for j in ranked if j in retained][:c['n']]
            chosen.extend(int(j) for j in ranked if j not in retained);chosen=chosen[:c['n']]
            if c['refill']=='secondary' and len(chosen)<c['n']:
                other=np.flatnonzero(safe&np.isfinite(f['mom20'][i])&(f['mom20'][i]>0)&(f['index'][i]>=f['ma20'][i]))
                other=other[np.argsort(-f['mom20'][i,other],kind='stable')]
                chosen.extend(int(j) for j in other if j not in chosen);chosen=chosen[:c['n']]
            exposure=c['exposure'] if on else c['floor'];budget=min(exposure,1.-c['cash_target_buffer'])
            if c['refill'] in ['partial','etf']:budget*=len(chosen)/c['n']
            if not drift:
                carried[:]=0.
                if chosen:
                    if c['weighting']=='equal':w=np.ones(len(chosen))
                    elif c['weighting']=='inverse_vol':w=1/np.maximum(f['vol'][i,chosen],.005)
                    elif c['weighting']=='rank':w=np.arange(len(chosen),0,-1,dtype=float)**c['weight_power']
                    elif c['weighting']=='score':
                        # Secondary refill can lie outside the primary score's
                        # history/guard. Its already-known20-session momentum is
                        # the explicit fallback,not a future/imputed native score.
                        s=score[chosen];fallback=logmom(20)[chosen]
                        s=np.where(np.isfinite(s),s,fallback)
                        spread=max(np.std(s),1e-8);w=np.exp(np.clip((s-s.mean())/spread*c['weight_power'],-2,2))
                    else:raise ValueError('unknown weighting')
                    carried[chosen]=budget*w/w.sum()
            else:
                keep=np.zeros(len(carried),bool);keep[chosen]=True;carried[~keep]=0
                fresh=[j for j in chosen if j not in retained];need=len(fresh)*(budget/c['n'])
                if carried.sum()>budget-need and carried.sum()>0:carried*=max(0.,budget-need)/carried.sum()
                carried[fresh]=budget/c['n']
                if not fresh and chosen and carried.sum()>0:carried*=budget/carried.sum()
            if c['refill']=='etf' and etf_allowed:
                tradable=np.isfinite(close[i,etf]) and close[i,etf]>0 and panel['volume'][i,etf]>0
                on_etf=c['etf_filter']=='none' or f['index'][i,etf]>=f['ma20'][i,etf]
                if tradable and on_etf:carried[etf]=max(0.,1-c['cash_target_buffer']-carried.sum())
        if c['refill']=='etf' and etf is not None:
            if not np.isfinite(close[i,etf]) or close[i,etf]<=0 or panel['volume'][i,etf]<=0:carried[etf]=0
        output[i]=carried
    assert np.isfinite(output).all() and (output>=-1e-12).all() and (output.sum(axis=1)<=1+1e-9).all()
    return output
