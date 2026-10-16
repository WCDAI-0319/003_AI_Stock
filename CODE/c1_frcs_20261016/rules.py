"""Independent P3 increments, never cross-Job integration; decision index=t-1."""
import numpy as np

def choose(rows,years,bm):
    scores=[]
    for r in rows:
        wins=sum(r['annual'][y]>bm[y]+1e-12 for y in years)
        multiple=float(np.prod([1+r['annual'][y] for y in years]))
        scores.append(dict(id=r['id'],wins=wins,multiple=multiple))
    return sorted(scores,key=lambda x:(-x['wins'],-x['multiple'],x['id']))[0],scores

def alter_long(raw,f,e,p,safe):
    out=np.zeros_like(raw);carried=np.zeros(raw.shape[1]);count=np.zeros(raw.shape[1],int);last=None;good=0
    for j in range(len(raw)):
        present=raw[j]>0;kind=p['kind']
        if kind=='entry_gate':
            signal=f['r10'][j] if p['gate']=='momentum10' else f['r10'][j]-f['r10'][j,e]
            allowed=(carried>0)|(np.isfinite(signal)&(signal>0));carried=np.where(allowed,raw[j],0.)
        elif kind=='entry_ramp3':
            count=np.where(present,count+1,0);carried=raw[j]*np.minimum(1.,count/3.)
        elif kind=='basket_confirm2':
            key=tuple(np.flatnonzero(present));good=good+1 if key==last else 1;last=key
            carried=np.where(safe[j],carried,0.)
            if good>=2:carried=raw[j].copy()
        else:raise ValueError(kind)
        out[j]=carried
    return out

class Controller:
    def __init__(self,base,params):
        self.base=base;self.f=base.f;self.e=base.e;self.p=params;self.current=1.;self.good=0;self.nav=[]
        self.blocked=np.zeros(len(base.codes) if hasattr(base,'codes') else base.long.shape[1],bool)
        self.confirm=np.zeros(len(self.blocked),int);self.restore=np.ones(len(self.blocked));self.bridge=0.
    def decide(self,t,weights,prior_nav,cfg):
        w,c,diag=self.base.decide(t,weights,prior_nav,cfg);w=w.copy();j=t-1;f=self.f;e=self.e;p=self.p;kind=p['kind'];self.nav.append(float(prior_nav))
        active=False;known=False
        if j>=0:
            known=bool(np.isfinite(f['ma20'][j,e]) and np.isfinite(f['r20'][j,e]));market_good=bool(known and f['market'][j]>=f['ma20'][j,e])
            if kind=='market':
                bad=known and not market_good and f['r20'][j,e]<-.05
                recover=known and market_good and f['r20'][j,e]>0
                if bad:self.current=p['cap'];self.good=0
                elif self.current<1 and recover:
                    self.good+=1
                    if self.good>=3:self.current=min(1.,self.current+.2);self.good=0
                elif self.current<1:self.good=0
                w*=self.current;active=self.current<1
            elif kind in ['stock','probe']:
                relative=f['r20'][j]-f['r20'][j,e]
                valid=np.isfinite(relative)&np.isfinite(f['ma20'][j])&np.isfinite(f['index'][j])
                bad=valid&(relative<-.15)&(f['index'][j]<f['ma20'][j]);bad[e]=False
                self.blocked|=bad;self.restore[bad]=0.
                good=valid&(f['index'][j]>=f['ma20'][j])&np.isfinite(f['r5'][j])&np.isfinite(f['r5'][j,e])&(f['r5'][j]-f['r5'][j,e]>0)
                recovering=(self.restore<1)&good&~bad;self.confirm=np.where(recovering,self.confirm+1,0)
                ready=self.confirm>=3;self.restore[ready]=np.minimum(1.,self.restore[ready]+(.25 if kind=='probe' else 1.));self.confirm[ready]=0
                self.blocked=self.restore<1;before=float(w.sum());w*=self.restore
                if p['destination']=='etf' and market_good:w[e]+=max(0.,before-float(w.sum()))
                active=bool(self.blocked.any())
            elif kind=='giveback':
                if len(self.nav)>=21 and known:
                    own=self.nav[-1]/self.nav[-21]-1.;dd=self.nav[-1]/max(self.nav[-60:])-1.
                    bad=dd<-p['trigger'] and own<f['r20'][j,e]
                    recover=own>f['r20'][j,e] and np.isfinite(f['core_ma20'][j]) and f['shadow'][j]>=f['core_ma20'][j]
                    if bad:self.current=.75;self.good=0
                    elif self.current<1 and recover:
                        self.good+=1
                        if self.good>=3:self.current=min(1.,self.current+.25);self.good=0
                    elif self.current<1:self.good=0
                w*=self.current;active=self.current<1
            elif kind=='concentration':
                before=float(w.sum());w=np.minimum(w,.35);top=np.argsort(-w,kind='stable')[:3];v=float(w[top].sum())
                if v>p['top3']:w[top]*=p['top3']/v
                freed=max(0.,before-float(w.sum()))
                if market_good and freed>0:
                    low=0.;high=min(freed,max(0.,.35-w[e]))
                    for _ in range(40):
                        mid=(low+high)/2.;q=w.copy();q[e]+=mid
                        if np.sort(q)[-3:].sum()<=p['top3']+1e-14:low=mid
                        else:high=mid
                    w[e]+=low
                active=freed>1e-12
            elif kind=='bridge':
                relative=f['shadow_r20'][j]-f['r20'][j,e]
                if diag['long_fraction']>0:self.bridge=0.;self.good=0
                elif known and np.isfinite(relative):
                    if market_good and relative<-.03:self.bridge=p['mix'];self.good=0
                    elif self.bridge and relative>0:
                        self.good+=1
                        if self.good>=3:self.bridge=0.;self.good=0
                    elif self.bridge:self.good=0
                if self.bridge and self.base.ready[j]:w=(1-self.bridge)*w+self.bridge*float(w.sum())*self.base.long[j]
                active=self.bridge>0
            else:raise ValueError(kind)
        assert np.isfinite(w).all() and (w>=-1e-12).all() and w.sum()<=1+1e-9
        diag.update(increment=kind,increment_active=active,increment_cap=float(self.current),bridge_fraction=float(self.bridge),target_exposure=float(w.sum()),known_increment=known,risk_active=bool(diag.get('risk_active',False) or active))
        return w,c,diag
