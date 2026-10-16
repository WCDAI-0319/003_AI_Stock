"""Minimal integration seams; immutable P3 and FRCS rules remain dependencies."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'c1_frcs_20261016'))
from integration_planner import IntegrationPlanner
from rules import Controller,choose
from study import digest

class LatchController:
    """Negative control: identical weak-stock exit, never re-enter after a breach."""
    def __init__(self,base):
        self.base=base;self.blocked=np.zeros(base.long.shape[1],bool)
    def decide(self,t,w,nav,cfg):
        a,c,d=self.base.decide(t,w,nav,cfg);a=a.copy();j=t-1;f=self.base.f;e=self.base.e
        if j>=0:
            rel=f['r20'][j]-f['r20'][j,e]
            known=np.isfinite(rel)&np.isfinite(f['ma20'][j])&np.isfinite(f['index'][j])
            bad=known&(rel<-.15)&(f['index'][j]<f['ma20'][j]);bad[e]=False
            self.blocked|=bad
        a[self.blocked]=0.
        d.update(increment='latched_no_reentry',target_exposure=float(a.sum()),increment_active=bool(self.blocked.any()))
        return a,c,d

class ScheduledController:
    def __init__(self,exp,period,plan):
        self.schedule=plan;self.dates=exp.data(period)[0]['dates']
        self.children={digest(v):exp.make_controller('preopen','INTEGRATE',v,period) for v in plan['schedule'].values()}
    def decide(self,t,w,nav,cfg):
        year=str(self.dates[t])[:4];wanted=digest(self.schedule['schedule'][year]);answer=None
        for key,child in self.children.items():
            v=child.decide(t,w,nav,cfg)
            if key==wanted:answer=v
        a,c,d=answer
        return a,c,dict(d,selected_id=self.schedule['selected'][year],selection_year=int(year))

class ScheduledPlanner:
    def __init__(self,exp,period,plan):
        self.schedule=plan;self.children={digest(v):exp.make_planner('preopen','INTEGRATE',v,period) for v in plan['schedule'].values()}
        self.policy=exp.catalog['strategies']['preopen']['settings']['policy'];self.diagnostics=[]
    def plan(self,qty,marks,cash,w,fee,cfg,budget,confirmed,day):
        selected=self.children[digest(self.schedule['schedule'][str(day)[:4]])]
        for child in self.children.values():
            if child is not selected:child.ages=np.where((w<=1e-10)&(qty>1e-10),child.ages+1,0)
        orders=selected.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day)
        if selected.diagnostics:self.diagnostics.append(selected.diagnostics[-1])
        self.policy=selected.policy
        return orders
