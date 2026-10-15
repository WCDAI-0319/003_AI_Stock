"""P3: complement the fixed C1 core without year exceptions or MDD decisions."""
import numpy as np
import pandas as pd

DEFAULT=dict(lookback=240,n=6,cadence=5,power=.75,score='momentum',weighting='score')

def declared(funding):
    mix=.3 if funding=='preopen' else .35
    recipes=[dict(kind='fixed',mix=x) for x in ([.26,.27,.28,.29] if funding=='preopen' else [.31,.32,.33,.34])]
    changes=[dict(lookback=x) for x in [180,300]]+[dict(cadence=x) for x in [3,10,20]]+[dict(n=x) for x in [4,8,10]]
    changes += [dict(power=x) for x in [.25,1.25]]+[dict(weighting='equal')]+[dict(score=x) for x in ['dual120240','skip20_240']]
    recipes += [dict(kind='fixed',mix=mix,long=x) for x in changes]
    recipes += [dict(kind='dynamic',source='core_market',threshold=t,high=h,low=0.,market_gate=True) for t in [0.,-.05] for h in [.3,.5,.75]]
    recipes += [dict(kind='dynamic',source='slow_core',threshold=t,high=h,low=0.,market_gate=True) for t in [0.,.05] for h in [.3,.5]]
    recipes += [dict(kind='dynamic',source='core_market',threshold=-.05,high=.5,low=.1,market_gate=True),dict(kind='dynamic',source='core_market',threshold=-.05,high=.5,low=0.,market_gate=False)]
    assert len(recipes)==29;return recipes

def long_targets(panel,f,changes):
    c=dict(DEFAULT,**changes);k=c['lookback'];n=c['n'];key=f'slow_{k}_{n}'
    if all(c[x]==DEFAULT[x] for x in ['cadence','power','score','weighting']) and key in f:return f[key],f[f'ready_{k}_{n}']
    index=f['index'];close=panel['close'];etf=list(map(str,panel['codes'])).index('0050')
    if 'r'+str(k) in f:ret=f['r'+str(k)];coverage=f['coverage'+str(k)]
    else:
        ret=np.full_like(index,np.nan);np.divide(index[k:],index[:-k],out=ret[k:],where=np.isfinite(index[:-k])&(index[:-k]>0));ret[k:]-=1.
        coverage=pd.DataFrame(np.isfinite(close)&(close>0)).rolling(k+1,min_periods=k+1).sum().to_numpy()>=(k+1)*.95
    score=np.log1p(np.maximum(ret,-.999999))
    if c['score']=='dual120240':score=.5*np.log1p(np.maximum(f['r120'],-.999999))+.5*np.log1p(np.maximum(f['r240'],-.999999))
    elif c['score']=='skip20_240':
        score=np.full_like(index,np.nan);score[240:]=np.log(np.divide(index[220:-20],index[:-240],out=np.full_like(index[:-240],np.nan),where=np.isfinite(index[:-240])&(index[:-240]>0)))
    elif c['score']!='momentum':raise ValueError('unknown long score')
    out=np.zeros_like(index);ready=np.zeros(len(index),bool);carried=np.zeros(index.shape[1])
    for j in range(len(index)):
        safe=panel['eligible'][j]&np.isfinite(close[j])&(close[j]>=5)&(panel['volume'][j]>0)&(f['liquidity'][j]>=20e6)&coverage[j]&np.isfinite(score[j])&(ret[j]>0)&(index[j]>=f['ma60'][j])
        safe[etf]=False;carried[~safe]=0.
        if j%c['cadence']==0:
            ix=np.flatnonzero(safe);ix=ix[np.argsort(-f['liquidity'][j,ix],kind='stable')[:500]];ranked=ix[np.argsort(-score[j,ix],kind='stable')]
            retained=set(np.flatnonzero(carried))&set(ranked[:n*2]);chosen=[int(i) for i in ranked if i in retained][:n]
            chosen.extend(int(i) for i in ranked if i not in retained);chosen=chosen[:n];carried[:]=0.
            if chosen:
                s=score[j,chosen];w=np.ones(len(chosen)) if c['weighting']=='equal' else np.exp(np.clip((s-s.mean())/max(float(s.std()),1e-8)*c['power'],-2,2))
                carried[chosen]=w/w.sum()*len(chosen)/n
        out[j]=carried;ready[j]=j>=k and carried.sum()>0
    return out,ready

def shadow_returns(index,weights):
    r=np.zeros_like(index);valid=np.isfinite(index[1:])&np.isfinite(index[:-1])&(index[:-1]>0)
    np.divide(index[1:],index[:-1],out=r[1:],where=valid);r[1:]=np.where(valid,r[1:]-1.,0.)
    shadow=np.ones(len(index));shadow[1:]=np.cumprod(1+np.sum(weights[:-1]*r[1:],axis=1))
    result={}
    for k in [20,60]:
        v=np.full(len(index),np.nan);v[k:]=shadow[k:]/shadow[:-k]-1.;result['slow_r'+str(k)]=v
    return result

class Controller:
    def __init__(self,features,codes,recipe,targets,ready):
        self.f=features;self.e=list(map(str,codes)).index('0050');self.r=recipe;self.long=targets;self.ready=ready
        self.current=recipe.get('low',recipe.get('mix',0.));self.good=0
        if 'core_ma20' not in features:features['core_ma20']=pd.Series(features['shadow']).rolling(20,min_periods=20).mean().to_numpy()
    def decide(self,t,weights,prior_nav,cfg):
        j=t-1;w=np.asarray(weights,float).copy();r=self.r;f=self.f;e=self.e
        if j>=0 and self.ready[j]:
            if r['kind']=='dynamic':
                market_good=bool(np.isfinite(f['ma60'][j,e]) and f['market'][j]>=f['ma60'][j,e])
                if r['source']=='core_market':
                    relative=f['shadow_r60'][j]-f['r60'][j,e];entry=np.isfinite(relative) and relative<r['threshold']
                    recover=bool(f['shadow_r20'][j]-f['r20'][j,e]>0 and f['shadow'][j]>=f['core_ma20'][j])
                else:
                    relative=f['slow_r60'][j]-f['shadow_r60'][j];entry=np.isfinite(relative) and relative>r['threshold']
                    recover=bool(f['shadow_r20'][j]-f['slow_r20'][j]>0 and f['shadow'][j]>=f['core_ma20'][j])
                if self.current>r['low'] and recover:
                    self.good+=1
                    if self.good>=3:self.current=max(r['low'],self.current-.25);self.good=0
                elif entry and not recover and (market_good or not r.get('market_gate',True)):
                    self.current=r['high'];self.good=0
                else:self.good=0
            w=(1-self.current)*w+self.current*float(w.sum())*self.long[j]
        if np.any(~np.isfinite(w)) or np.any(w<0) or w.sum()>1+1e-8:raise AssertionError('invalid P3 target')
        return w,dict(cfg),dict(recipe=str(r),signal_index=j,target_exposure=float(w.sum()),long_fraction=float(self.current),risk_active=False)

def pick(rows):
    a=[r for r in rows if len(r['excess'])==9 and all(x>1e-12 for x in r['excess'])]
    order=lambda r:(-r['multiple'],r['id'])
    return dict(A=sorted(a,key=order)[0] if a else None,B=sorted(rows,key=order)[0])
