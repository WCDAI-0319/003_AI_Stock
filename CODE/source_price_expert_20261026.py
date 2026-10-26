"""Route an unavailable financial driver to the unchanged cached price expert."""
import numpy as np


class SourcePriceController:
    def __init__(self,parent,failed,budget,enabled):
        self.parent=parent;self.f=parent.f;self.e=parent.e
        self.long=parent.long;self.ready=parent.ready
        self.failed=np.asarray(failed,bool);self.budget=np.asarray(budget,float)
        if self.failed.ndim!=1 or self.budget.shape!=self.failed.shape or len(self.long)!=len(self.failed) or len(self.ready)!=len(self.failed):raise ValueError('Prealigned source/expert axes required')
        if not np.isfinite(self.budget).all() or (self.budget<0).any() or (self.budget>1+1e-8).any():raise ValueError('Unlevered source gross budget required')
        self.enabled=bool(enabled);self.calls=0;self.daily=[]

    def decide(self,t,weights,prior_nav,cfg):
        if t!=self.calls or t>=len(self.failed):raise ValueError('Exactly one chronological parent call required')
        w,c,diag=self.parent.decide(t,weights,prior_nav,cfg);self.calls+=1
        j=t-1;active=bool(t>0 and self.enabled and self.failed[t] and self.budget[t]>0)
        out=w;route='PARENT';ready=False
        shadow_fraction=diag.get('long_fraction',0.)
        if active:
            ready=bool(self.ready[j]);out=np.zeros_like(w)
            if ready:
                row=np.asarray(self.long[j],float)
                if row.shape!=out.shape or not np.isfinite(row).all() or (row<0).any() or row.sum()>1+1e-8:raise ValueError('Invalid causal expert row')
                out=self.budget[t]*row;route='PRICE_EXPERT'
            else:route='CASH_EXPERT_NOT_READY'
        if not np.isfinite(out).all() or (out<0).any() or out.sum()>1+1e-8:raise ValueError('Invalid unlevered target')
        diag=dict(diag,parent_shadow_long_fraction=shadow_fraction,parent_shadow_exposure=float(np.sum(w)),long_fraction=1. if active and ready else (0. if active else shadow_fraction),target_exposure=float(np.sum(out)),source_price_expert_active=active,source_price_expert_route=route)
        self.daily.append(dict(decision_index=t,signal_index=j,source_failed=bool(self.failed[t]),active=active,route=route,expert_ready=ready,source_core_budget=float(self.budget[t]),parent_shadow_long_fraction=shadow_fraction,parent_shadow_exposure=float(np.sum(w)),target_exposure=float(np.sum(out)),parent_calls=self.calls))
        return out,c,diag
