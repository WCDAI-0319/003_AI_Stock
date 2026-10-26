"""Original2016 HRP, fixed60 common observed returns, same names/gross."""
import numpy as np


def hrp_weights(covariance):
    cov=np.asarray(covariance,float)
    if cov.ndim!=2 or cov.shape[0]!=cov.shape[1] or not len(cov) or not np.isfinite(cov).all():return None
    diagonal=np.diag(cov);n=len(diagonal)
    if (diagonal<=0).any() or not np.allclose(cov,cov.T,rtol=1e-12,atol=1e-15):return None
    if np.linalg.eigvalsh(cov).min() < -1e-10*diagonal.max():return None
    if n==1:return np.ones(1)
    corr=cov/np.sqrt(np.outer(diagonal,diagonal));corr=np.clip((corr+corr.T)/2,-1.,1.);np.fill_diagonal(corr,1.)
    distances=np.sqrt((1.-corr)/2.)
    # Paper's linkage(dist,'single') treats square D as distance-profile rows.
    profile=np.sqrt(np.sum((distances[:,None,:]-distances[None,:,:])**2,axis=2))
    active={i:[i] for i in range(n)};children={}
    for node in range(n,2*n-1):
        keys=sorted(active);pairs=[(float(profile[np.ix_(active[a],active[b])].min()),a,b) for x,a in enumerate(keys) for b in keys[x+1:]]
        _,left,right=min(pairs);children[node]=(left,right);active[node]=active.pop(left)+active.pop(right)
    def leaves(node):return [node] if node<n else leaves(children[node][0])+leaves(children[node][1])
    order=leaves(2*n-2);w=np.ones(n)
    def variance(indices):
        c=cov[np.ix_(indices,indices)];iv=1/np.diag(c);iv/=iv.sum();return float(iv@c@iv)
    pending=[order]
    while pending:
        group=pending.pop(0)
        if len(group)<2:continue
        cut=len(group)//2;left,right=group[:cut],group[cut:];vl,vr=variance(left),variance(right)
        if not np.isfinite(vl+vr) or vl<=0 or vr<=0:return None
        alpha=vr/(vl+vr);w[left]*=alpha;w[right]*=1-alpha;pending.extend([left,right])
    w/=w.sum()
    if not np.isfinite(w).all() or (w<=0).any():return None
    return w


class CovarianceController:
    def __init__(self,parent,index,observed,etf):
        self.parent=parent;self.etf=int(etf);self.calls=0;self.daily=[]
        x=np.asarray(index,float);seen=np.asarray(observed,bool)
        if x.ndim!=2 or x.shape!=seen.shape:raise ValueError('Same causal price/observation axes required')
        self.returns=np.full_like(x,np.nan)
        valid=seen[1:]&seen[:-1]&np.isfinite(x[1:])&np.isfinite(x[:-1])&(x[1:]>0)&(x[:-1]>0)
        ratio=np.divide(x[1:],x[:-1],out=np.ones_like(x[1:]),where=valid)
        self.returns[1:]=np.where(valid,ratio-1.,np.nan)

    def decide(self,t,weights,prior_nav,cfg):
        if t!=self.calls or t>=len(self.returns):raise ValueError('Exactly one chronological parent call required')
        parent,c,diag=self.parent.decide(t,weights,prior_nav,cfg);self.calls+=1
        w=np.asarray(parent,float);out=w;ix=np.flatnonzero((w>0)&(np.arange(len(w))!=self.etf));j=t-1
        active=False;reason='INSUFFICIENT_PREFIX_OR_NAMES';correlation_effect=0.;l1=0.;mean_corr=None
        if j>=60 and len(ix)>=2:
            sample=self.returns[j-59:j+1,ix]
            if sample.shape!=(60,len(ix)) or not np.isfinite(sample).all():reason='INCOMPLETE_COMMON_SAMPLE'
            else:
                cov=np.cov(sample,rowvar=False,ddof=1);relative=hrp_weights(cov)
                if relative is None:reason='DEGENERATE_COVARIANCE_OR_CLUSTER'
                else:
                    out=w.copy();gross=float(w[ix].sum());out[ix]=gross*relative;active=True;reason='HRP'
                    diagonal=np.diag(cov);iv=1/diagonal;iv/=iv.sum();correlation_effect=float(np.abs(relative-iv).sum())
                    corr=cov/np.sqrt(np.outer(diagonal,diagonal));mean_corr=float(corr[np.triu_indices(len(ix),1)].mean())
                    l1=float(np.abs(out-w).sum())
        if not np.isfinite(out).all() or (out<0).any() or out.sum()>1+1e-8:raise ValueError('Unlevered nonnegative target required')
        if not np.array_equal(out>0,w>0) or out[self.etf]!=w[self.etf] or abs(out.sum()-w.sum())>1e-12:raise ValueError('Exact names, ETF and gross preservation required')
        diag=dict(diag,target_exposure=float(out.sum()),covariance_allocation_active=active,covariance_allocation_reason=reason,covariance_allocation_l1=l1)
        self.daily.append(dict(decision_index=t,signal_index=j,active=active,reason=reason,stock_names=len(ix),target_l1=l1,off_diagonal_weight_effect_l1=correlation_effect,mean_pair_correlation=mean_corr,gross=float(out.sum()),parent_calls=self.calls))
        return out,c,diag
