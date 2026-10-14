"""Transparent close-time price/volume decisions; no fundamentals or future labels."""
import numpy as np
import pandas as pd

def features(p):
    c=p['close']; a=p['actions']; t,n=c.shape
    mark=np.full(n,np.nan); units=np.ones(n); idx=np.empty_like(c)
    for i in range(t):
        mark=mark/a[i]; units*=a[i]
        mark=np.where(np.isfinite(c[i]),c[i],mark)
        idx[i]=mark*units
    frame=pd.DataFrame(idx); observed=pd.DataFrame(np.isfinite(c)&(c>0))
    ret=frame.pct_change(fill_method=None)
    liq=pd.DataFrame(p['volume']*c).rolling(20,min_periods=15).mean().to_numpy()
    # Stale accounting marks are not observed returns and cannot lower volatility rankings.
    observed_returns=ret.where(observed & observed.shift(1,fill_value=False))
    vol=observed_returns.rolling(20,min_periods=18).std().to_numpy()
    shock=(ret.abs()>.3).rolling(60,min_periods=1).max().to_numpy().astype(bool)
    f=dict(index=idx,liquidity=liq,vol=vol,shock=shock,ma60=frame.rolling(60,min_periods=60).mean().to_numpy())
    for k in [60,120]:
        f[f'mom{k}']=frame.pct_change(k,fill_method=None).to_numpy()
        f[f'coverage{k}']=observed.rolling(k+1,min_periods=k+1).sum().to_numpy()>=(k+1)*.95
    b=list(p['codes']).index('0050')
    f['market_on']=(idx[:,b]>=frame[b].rolling(120,min_periods=60).mean().to_numpy())
    return f

def grid():
    return [dict(id=f'{kind}_{lb}_N{n}_F{floor}_E{e}',kind=kind,lookback=lb,n=n,floor=floor,exposure=e)
            for kind in ['momentum','balanced','lowvol'] for lb in [60,120] for n in [20,30]
            for floor,e in [(0.4,0.95),(0.65,0.95),(0.6,0.6)]]

def targets(p,f,cfg,exclude=()):
    c=p['close']; weights=np.zeros_like(c)
    mom=f[f'mom{cfg["lookback"]}']; n=cfg['n']
    excluded=np.isin(p['codes'],['0050',*exclude])
    for i in range(len(c)):
        ok=p['eligible'][i]&np.isfinite(c[i])&(c[i]>=10)&np.isfinite(mom[i])&np.isfinite(f['vol'][i])&(~f['shock'][i])&(~excluded)
        ok&=f[f'coverage{cfg["lookback"]}'][i]
        ok&=(f['liquidity'][i]>=20_000_000)&(mom[i]>0)&(f['index'][i]>=f['ma60'][i])
        ix=np.flatnonzero(ok)
        if not len(ix): continue
        # Causal daily top-300 turnover universe, preserving historic observed losers.
        ix=ix[np.argsort(-f['liquidity'][i,ix],kind='stable')[:300]]
        m=pd.Series(mom[i,ix]).rank(pct=True).to_numpy()
        v=pd.Series(-f['vol'][i,ix]).rank(pct=True).to_numpy()
        alpha={'momentum':1.,'balanced':.6,'lowvol':.2}[cfg['kind']]
        score=alpha*m+(1-alpha)*v
        chosen=ix[np.argsort(-score,kind='stable')[:n]]
        exp=cfg['exposure'] if f['market_on'][i] else cfg['floor']
        # Missing eligible names create cash, never increase individual target above 1/N.
        weights[i,chosen]=exp/n
    return weights

def benchmark(p):
    w=np.zeros_like(p['close']); w[:,list(p['codes']).index('0050')]=.995
    return w
