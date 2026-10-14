"""Causal relative-activity and persistent target lifecycle extension."""
import numpy as np
import pandas as pd
import signals70_stage2 as prior

MIXES=['m20_40_60','m10_20_60','m10_20_40']
ACTIVITY=['none','volume_confirm','turnover_confirm','turnover_rank']
LIFECYCLES=['rerank_fixed','buffer2_fixed','buffer3_fixed','buffer2_drift']


def config(mixture,n,activity,lifecycle):
    c=prior.config(mixture,n,5);c.update(stage=4,activity=activity,lifecycle=lifecycle,
        target_cap=.14,activity_threshold=1.2,activity_rank_coefficient=.15)
    c['id']=f'S70S4_{mixture}_N{n}_{activity}_{lifecycle}'
    if activity=='none' and lifecycle=='rerank_fixed':c['signal_id']=prior.config(mixture,n,5)['id']
    return c


def grid():return [config(m,n,a,l) for m in MIXES for n in [8,10,12] for a in ACTIVITY for l in LIFECYCLES]


def rolling_core():return [c for c in grid() if c['mixture']=='m10_20_60' and c['n'] in [10,12]
    and c['activity'] in ['none','turnover_confirm','turnover_rank'] and c['lifecycle'] in ['buffer2_fixed','buffer2_drift']]


def features(p):
    f=prior.features(p);valid=np.isfinite(p['close'])&(p['close']>0)&np.isfinite(p['volume'])&(p['volume']>0)
    full=pd.DataFrame(valid).rolling(20,min_periods=20).sum().to_numpy()==20
    for key,raw in [('volume',p['volume']),('turnover',p['volume']*p['close'])]:
        frame=pd.DataFrame(np.where(valid,raw,np.nan))
        ratio=(frame.rolling(5,min_periods=5).mean()/frame.rolling(20,min_periods=20).mean()).to_numpy()
        f[key+'_ratio']=np.where(full,ratio,np.nan)
    events=np.abs(p['actions']-1.)>1e-12
    f['raw_volume_clean']=full&(pd.DataFrame(events).rolling(20,min_periods=20).sum().to_numpy()==0)
    return f


def targets(p,f,cfg,exclude=()):
    if cfg.get('stage')!=4:return prior.targets(p,f,cfg,exclude)
    close=p['close'];output=np.zeros_like(close);carried=np.zeros(close.shape[1]);excluded=np.isin(p['codes'],['0050',*exclude])
    refresh=prior.session_refresh(len(close),cfg['period']);drift=cfg['lifecycle'].endswith('drift')
    for i in range(len(close)):
        safe=(p['eligible'][i]&np.isfinite(close[i])&(close[i]>=cfg['price_min'])
            &np.isfinite(p['volume'][i])&(p['volume'][i]>0)&(~excluded)&(~f['shock'][i])
            &np.isfinite(f['vol'][i])&(f['liquidity'][i]>=cfg['liquidity_min'])&f[f'coverage{cfg["lookback"]}'][i])
        if drift and i:
            ratio=np.divide(f['index'][i],f['index'][i-1],out=np.ones(close.shape[1]),
                where=np.isfinite(f['index'][i])&np.isfinite(f['index'][i-1])&(f['index'][i-1]>0))
            cash_weight=max(0.,1.-carried.sum());grown=carried*ratio
            carried=np.minimum(cfg['target_cap'],grown/(cash_weight+grown.sum())) if cash_weight+grown.sum()>0 else grown
        carried[~safe]=0.
        if refresh[i]:
            score=np.zeros(close.shape[1])
            for k,w in prior.MIXTURES[cfg['mixture']]:score+=w*np.log1p(np.maximum(f[f'mom{k}'][i],-.999999))
            ok=safe&np.isfinite(score)&(f[f'mom{cfg["lookback"]}'][i]>0)&(f['index'][i]>=f[f'ma{cfg["trend"]}'][i])
            ix=np.flatnonzero(ok);ix=ix[np.argsort(-f['liquidity'][i,ix],kind='stable')[:cfg['universe']]]
            entry=ok.copy()
            if cfg['activity']=='volume_confirm':entry&=f['raw_volume_clean'][i]&(f['volume_ratio'][i]>=cfg['activity_threshold'])
            elif cfg['activity']=='turnover_confirm':entry&=f['turnover_ratio'][i]>=cfg['activity_threshold']
            elif cfg['activity']=='turnover_rank':
                activity=pd.Series(f['turnover_ratio'][i]).where(ok).rank(pct=True).to_numpy()
                score+=cfg['activity_rank_coefficient']*activity;entry&=np.isfinite(activity)
            ranked=ix[np.argsort(-np.nan_to_num(score[ix],nan=-np.inf),kind='stable')]
            multiplier=0 if cfg['lifecycle']=='rerank_fixed' else (3 if cfg['lifecycle']=='buffer3_fixed' else 2)
            retained=set(np.flatnonzero(carried>0))&set(ranked[:cfg['n']*multiplier])
            chosen=[int(j) for j in ranked if j in retained][:cfg['n']]
            chosen.extend(int(j) for j in ranked if j not in retained and entry[j])
            chosen=chosen[:cfg['n']];exposure=cfg['exposure'] if f['market_on'][i] else cfg['floor']
            if not drift:
                carried[:]=0.;carried[chosen]=min(cfg['target_cap'],exposure/cfg['n'])
            else:
                keep=np.zeros(len(carried),bool);keep[chosen]=True;carried[~keep]=0.
                fresh=[j for j in chosen if j not in retained]
                desired=min(cfg['target_cap'],exposure/cfg['n']);need=len(fresh)*desired
                # Preserve incumbent relative drift, while leaving target cash for new members.
                incumbent=carried.sum();budget=max(0.,exposure-need)
                if incumbent>budget and incumbent>0:carried*=budget/incumbent
                carried[fresh]=desired
                if carried.sum()>exposure:carried*=exposure/carried.sum()
                # Macro exposure increase changes existing proportional targets only at refresh.
                if not fresh and incumbent>0 and carried.sum()<exposure and len(chosen)==cfg['n']:
                    carried=np.minimum(cfg['target_cap'],carried*exposure/carried.sum())
        output[i]=carried
    return output
