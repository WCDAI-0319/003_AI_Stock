"""003-native price hypotheses. Closing j information is consumed at session j+1.

No calendar-year branches, future returns, whitelist or 2026 selection inputs.
"""
import numpy as np
import pandas as pd

def declared_recipes():
    recipes=[dict(kind='slow',lookback=k,n=n,mix=x) for k in [120,240] for n in [6,12] for x in [.25,.5,1.]]
    recipes += [dict(kind='weak',threshold=x) for x in [0.,-.10]]
    recipes += [dict(kind='rotate',threshold=x,mix=m) for x in [0.,-.05] for m in [.5,1.]]
    recipes += [dict(kind='cap',cap=x) for x in [.25,.35]]
    return recipes

def build_features(panel,targets):
    close=np.asarray(panel['close'],float);actions=np.asarray(panel['actions'],float)
    index=pd.DataFrame(close*np.cumprod(actions,axis=0)).ffill().to_numpy()
    etf=list(map(str,panel['codes'])).index('0050');market=index[:,etf]
    f={'index':index,'market':market}
    obs=pd.DataFrame(np.isfinite(close)&(close>0))
    for k in [20,60,120,240]:
        ma=pd.DataFrame(index).rolling(k,min_periods=k).mean().to_numpy()
        ret=np.full_like(index,np.nan);np.divide(index[k:],index[:-k],out=ret[k:],where=np.isfinite(index[:-k])&(index[:-k]>0))
        ret[k:]-=1.;f['ma'+str(k)]=ma;f['r'+str(k)]=ret
        f['coverage'+str(k)]=obs.rolling(k+1,min_periods=k+1).sum().to_numpy()>=(k+1)*.95
    f['liquidity']=pd.DataFrame(close*panel['volume']).rolling(20,min_periods=20).mean().to_numpy()
    r=np.zeros_like(index);np.divide(index[1:],index[:-1],out=r[1:],where=np.isfinite(index[1:])&np.isfinite(index[:-1])&(index[:-1]>0))
    valid=np.isfinite(index[1:])&np.isfinite(index[:-1])&(index[:-1]>0)
    r[1:]=np.where(valid,r[1:]-1.,0.)
    shadow=np.ones(len(close));shadow[1:]=np.cumprod(1+np.sum(targets[:-1]*r[1:],axis=1));f['shadow']=shadow
    for k in [20,60]:
        v=np.full(len(close),np.nan);v[k:]=shadow[k:]/shadow[:-k]-1.;f['shadow_r'+str(k)]=v
    for k in [120,240]:
        for n in [6,12]:
            weights=np.zeros_like(close);carried=np.zeros(close.shape[1]);ready=np.zeros(len(close),bool)
            for j in range(len(close)):
                safe=(panel['eligible'][j]&np.isfinite(close[j])&(close[j]>=5)&(panel['volume'][j]>0)&
                      (f['liquidity'][j]>=20e6)&f['coverage'+str(k)][j]&
                      np.isfinite(f['r'+str(k)][j])&(f['r'+str(k)][j]>0)&(index[j]>=f['ma60'][j]))
                safe[etf]=False;carried[~safe]=0.
                if j%5==0:
                    ix=np.flatnonzero(safe);ix=ix[np.argsort(-f['liquidity'][j,ix],kind='stable')[:500]]
                    score=np.log1p(np.maximum(f['r'+str(k)][j],-.999999))
                    ranked=ix[np.argsort(-score[ix],kind='stable')]
                    retained=set(np.flatnonzero(carried))&set(ranked[:n*2])
                    chosen=[int(i) for i in ranked if i in retained][:n]
                    chosen.extend(int(i) for i in ranked if i not in retained);chosen=chosen[:n]
                    carried[:]=0.
                    if chosen:
                        s=score[chosen];w=np.exp(np.clip((s-s.mean())/max(float(s.std()),1e-8)*.75,-2,2))
                        carried[chosen]=w/w.sum()*len(chosen)/n
                weights[j]=carried;ready[j]=j>=k and bool(carried.sum()>0)
            f[f'slow_{k}_{n}']=weights;f[f'ready_{k}_{n}']=ready
    return f

class AlphaController:
    def __init__(self,features,codes,recipe):
        self.f=features;self.codes=list(map(str,codes));self.etf=self.codes.index('0050');self.recipe=recipe
        self.blocked=np.zeros(len(codes),bool);self.good=np.zeros(len(codes),int);self.mix=0.;self.recoveries=0
    def decide(self,t,weights,prior_nav,cfg):
        j=t-1;w=np.asarray(weights,float).copy();budget=float(w.sum());f=self.f;e=self.etf
        recipes=self.recipe.get('components',[self.recipe]);market_good=bool(j>=0 and np.isfinite(f['ma60'][j,e]) and f['market'][j]>=f['ma60'][j,e])
        if j>=0:
            for r in recipes:
                kind=r['kind']
                if kind=='slow':
                    k=r['lookback'];n=r['n']
                    if f[f'ready_{k}_{n}'][j]:w=(1-r['mix'])*w+r['mix']*budget*f[f'slow_{k}_{n}'][j]
                elif kind=='weak':
                    bad=(f['r60'][j]-f['r60'][j,e]<r['threshold'])&(f['index'][j]<f['ma60'][j])
                    good=(f['index'][j]>=f['ma20'][j])&(f['r20'][j]-f['r20'][j,e]>0)
                    self.blocked|=bad;self.blocked[e]=False
                    self.good=np.where(self.blocked&good,self.good+1,0)
                    self.blocked[self.good>=3]=False
                    before=float(w.sum());w[self.blocked]=0.
                    if market_good:w[e]+=max(0.,before-float(w.sum()))
                elif kind=='rotate':
                    relative=f['shadow_r60'][j]-f['r60'][j,e]
                    recover=bool(f['shadow_r20'][j]-f['r20'][j,e]>0)
                    if self.mix>0 and recover:
                        self.recoveries+=1
                        if self.recoveries>=3:self.mix=max(0.,self.mix-.25);self.recoveries=0
                    elif market_good and np.isfinite(relative) and relative<r['threshold'] and not recover:
                        self.mix=r['mix'];self.recoveries=0
                    else:self.recoveries=0
                    # In market downtrend, the shifted sleeve holds cash; no hidden leverage.
                    amount=float(w.sum())*self.mix;w*=1-self.mix
                    if market_good:w[e]+=amount
                elif kind=='cap':
                    stock=np.arange(len(w))!=e;before=float(w.sum());w[stock]=np.minimum(w[stock],r['cap'])
                    if market_good:w[e]+=max(0.,before-float(w.sum()))
                else:raise ValueError('unknown P2 component')
        if np.any(~np.isfinite(w)) or np.any(w<0) or w.sum()>1+1e-8:raise AssertionError('invalid causal target')
        return w,dict(cfg),dict(recipe=str(self.recipe),target_exposure=float(w.sum()),risk_active=bool(self.blocked.any() or self.mix),
          market_recovery=market_good,etf_fraction=float(w[e]),risk_cap=1.,signal_index=j,blocked_positions=int(self.blocked.sum()))

def select_rows(rows):
    def wins(r):return sum(x>1e-12 for x in r['excess'])
    qualified=[r for r in rows if len(r['excess'])==9 and wins(r)==9]
    a=max(qualified,key=lambda r:r['multiple']) if qualified else None
    b=max(rows,key=lambda r:r['multiple'])
    closest=max(rows,key=lambda r:(wins(r),min(r['excess']),r['multiple']))
    pareto=[]
    for r in rows:
        v=(r['multiple'],wins(r),min(r['excess']))
        if not any(all(x>=y for x,y in zip((s['multiple'],wins(s),min(s['excess'])),v)) and
                   any(x>y for x,y in zip((s['multiple'],wins(s),min(s['excess'])),v)) for s in rows):pareto.append(r)
    return dict(A=a,B=b,closest=closest,pareto=pareto)
