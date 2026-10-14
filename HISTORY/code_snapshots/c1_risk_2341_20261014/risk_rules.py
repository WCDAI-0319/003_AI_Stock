"""Finite predeclared, causal research overlays. No calendar-year exceptions."""
import numpy as np
import pandas as pd

def rolling(a,n,kind='mean'):
    r=pd.DataFrame(a).rolling(n,min_periods=n)
    return (r.mean() if kind=='mean' else r.std(ddof=0)).to_numpy()

def causal_features(panel,targets):
    # Values at j use only observations <=j; engine uses j=t-1 before session t.
    adj=pd.DataFrame(panel['close']*np.cumprod(panel['actions'],axis=0)).ffill().to_numpy()
    ret=np.zeros_like(adj)
    np.divide(adj[1:],adj[:-1],out=ret[1:],where=np.isfinite(adj[:-1])&(adj[:-1]>0))
    ret[1:]-=1;ret[~np.isfinite(ret)]=0
    # Nontradable shadow is a PRICE SIGNAL, never reported as executable alpha.
    shadow=np.ones(len(adj));shadow[1:]=np.cumprod(1+np.sum(targets[:-1]*ret[1:],axis=1))
    etf=list(panel['codes']).index('0050');market=adj[:,etf]
    f=dict(market=market,shadow=shadow,market_ma60=rolling(market,60).ravel(),
           market_ma20=rolling(market,20).ravel(),shadow_ma20=rolling(shadow,20).ravel(),
           volatility20=rolling(ret[:,etf],20,'std').ravel(),stock_vol20=rolling(ret,20,'std'))
    for key,x in [('market',market),('shadow',shadow)]:
        for n in [10,20]:
            v=np.zeros(len(x));v[n:]=x[n:]/x[:-n]-1;f[f'{key}_r{n}']=v
    f['market_dd60']=market/pd.Series(market).rolling(60,min_periods=1).max().to_numpy()-1
    return f

class Recovery:
    def __init__(self,staged=False,confirmation=5):
        self.cap=1.;self.good=0;self.staged=staged;self.confirmation=confirmation
    def update(self,desired,recoverable):
        desired=float(np.clip(desired,0,1))
        if desired<self.cap-1e-12:self.cap=desired;self.good=0
        elif desired>self.cap+1e-12:
            if recoverable:
                self.good+=1
                if not self.staged or self.good>=self.confirmation:
                    self.cap=min(desired,self.cap+.25) if self.staged else desired;self.good=0
            else:self.good=0
        else:self.good=0
        return self.cap

def decide_weights(w,exposure,etf_fraction,etf):
    out=np.asarray(w,float).copy()*exposure*(1-etf_fraction)
    out[etf]+=np.sum(w)*exposure*etf_fraction
    return out

class Controller:
    def __init__(self,features,codes,recipe,g_caps,g_known,feature_offset=0):
        self.f=features;self.recipe=recipe;self.etf=list(codes).index('0050')
        self.feature_offset=feature_offset
        self.g_caps=g_caps;self.g_known=g_known;self.recovery=Recovery(recipe.get('staged',False))
        self.nav=[];self.peak=0.;self.switch=0.;self.switch_good=0
    def decide(self,t,weights,prior_nav,base_cfg):
        r=self.recipe;f=self.f;j=t-1
        self.nav.append(float(prior_nav));self.peak=max(self.peak,prior_nav)
        own_dd=prior_nav/self.peak-1 if self.peak else 0
        own_r20=prior_nav/self.nav[-21]-1 if len(self.nav)>=21 else 0.
        kind=r['kind'];raw=1.;known=True;market_good=True
        if j>=0:
            p=f['market'][j];ma=f['market_ma60'][j]
            market_good=bool(np.isfinite(ma) and p>=ma and f['market_r10'][j]>0)
        if kind.startswith('g'):
            known=bool(self.g_known[t]);raw=float(self.g_caps[t]) if known else 0.
            if kind=='g_price' and known and market_good:raw=max(raw,.5)
        if kind in ['market','portfolio','rotate','lowvol'] and j>=0 and j+self.feature_offset>=60:
            p=f['market'][j];ma=f['market_ma60'][j]
            raw=.65 if p<ma else 1.
            if p<ma*.98 and f['market_r20'][j]<-.05:raw=.35
            if f['market_dd60'][j]<-.15 or f['volatility20'][j]>.035:raw=.15
            if kind in ['portfolio','rotate','lowvol']:
                relative=(own_r20 if r.get('relative_source')=='wallet' else f['shadow_r20'][j])-f['market_r20'][j]
                if own_dd<-.10 and relative<-.05:raw=min(raw,.5)
                if own_dd<-.20:raw=min(raw,.2)
                # Price recovery can reenter without recovering the old NAV peak.
                price_recover=(f['shadow'][j]>=f['shadow_ma20'][j] and f['shadow_r10'][j]>0 and market_good)
                if price_recover and raw<1.:raw=max(raw,.75)
        if kind=='baseline':cap=1.
        elif kind=='g_direct':cap=raw;self.recovery.cap=cap
        else:
            recover=market_good and known
            if kind in ['portfolio','rotate','lowvol'] and j>=0 and j+self.feature_offset>=20:
                recover=bool(recover and f['shadow'][j]>=f['shadow_ma20'][j] and f['shadow_r10'][j]>0)
            cap=self.recovery.update(raw,recover)
        switch=0.
        if kind in ['rotate','lowvol'] and j>=0 and j+self.feature_offset>=60:
            weak=(own_r20 if r.get('relative_source')=='wallet' else f['shadow_r20'][j])-f['market_r20'][j]<-.05
            if weak and market_good:self.switch=r.get('etf_fraction',.5);self.switch_good=0
            elif self.switch and f['shadow_r10'][j]>f['market_r10'][j] and f['shadow'][j]>=f['shadow_ma20'][j]:
                self.switch_good+=1
                if self.switch_good>=5:self.switch=max(0.,self.switch-.25);self.switch_good=0
            else:self.switch_good=0
            switch=self.switch
        w=np.asarray(weights).copy()
        if kind=='lowvol' and j>=0 and j+self.feature_offset>=20:
            active=w>0;vol=f['stock_vol20'][j];safe=active&np.isfinite(vol)&(vol>0)
            if safe.any():
                alloc=np.where(safe,1/np.maximum(vol,1e-5),0.);alloc/=alloc.sum()
                # Fixed 25% max each: excess deliberately allocated to broad ETF.
                out=np.minimum(alloc,.25)*w.sum()
                out[self.etf]+=max(0.,float(w.sum()-out.sum()))
                if out.sum()>w.sum():out*=w.sum()/out.sum()
                w=out
        w=decide_weights(w,cap,switch,self.etf)
        cfg=dict(base_cfg)
        risk=cap<.99 or switch>0
        if r.get('execution')=='risk_marketable' and risk:
            cfg.update(execution_sell_band=.98,priority='sell_first')
        if r.get('execution')=='all_marketable':
            cfg.update(execution_sell_band=1.,execution_buy_band=1.,priority='sell_first')
        source_known=bool(self.g_known[t])
        return w,cfg,dict(target_exposure=float(w.sum()),risk_cap=cap,raw_risk_cap=raw,
             g_known=source_known,g_model_uses_source=kind.startswith('g'),g_cap=float(self.g_caps[t]) if source_known else None,
             etf_fraction=switch,own_drawdown=own_dd,own_return20=own_r20,market_recovery=market_good,
             risk_active=risk,recipe=r['name'])
