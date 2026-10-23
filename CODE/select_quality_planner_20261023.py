"""Instance-local BUY quality qualification; original SELL/risk logic unchanged."""
from types import MethodType
import inspect,textwrap
import numpy as np

def qualify_errors(errors,stock,etf,qty=None,first_only=False):
    e=np.asarray(errors,float);s=np.asarray(stock)
    if e.shape!=s.shape:raise ValueError('quality axes')
    mask=(s==2)&(e>0);mask[int(etf)]=False
    if first_only:
        q=np.asarray(qty,float)
        if q.shape!=e.shape:raise ValueError('holding axes')
        mask&=q<1
    return np.where(mask,0.,e)

class QualityPlanner:
    def __init__(self,original,stock,dates,first_only=False):
        self.original=original;self.stock=np.asarray(stock);self.axis={str(d):i for i,d in enumerate(dates)}
        if self.stock.shape!=(len(dates),len(original.codes)):raise ValueError('prior-known state axes')
        self.policy=original.policy;self.diagnostics=original.diagnostics;self.study_daily=[]
        self.first_only=bool(first_only)
        source=textwrap.dedent(inspect.getsource(original.plan.__func__))
        needle="errors=weights*nav-values;error=cfg.get('execution_min_error',.01)"
        if source.count(needle)!=1:raise ValueError('original Planner seam changed')
        source=source.replace(needle,needle+'\n    errors=self._quality_owner.apply(errors,qty,day)')
        original._quality_owner=self
        namespace=dict(original.plan.__func__.__globals__)
        exec(compile(source,'<quality-positive-buy-only-planner>','exec'),namespace)
        original.plan=MethodType(namespace['plan'],original)
    def apply(self,errors,qty,day):
        stock=self.stock[self.axis[str(day)]]
        out=qualify_errors(errors,stock,self.original.etf,qty,self.first_only)
        blocked=(errors>0)&(out==0)
        self.study_daily.append(dict(date=str(day),weak_buy_names=int(blocked.sum()),weak_desired_value=float(np.sum(np.where(blocked,errors,0.))),
            weak_first_names=int(np.sum(blocked&(np.asarray(qty)<1))),weak_add_names=int(np.sum(blocked&(np.asarray(qty)>=1)))))
        return out
    def plan(self,*args):return self.original.plan(*args)
