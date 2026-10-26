"""Prior preopen resource exclusion priority, composed with frozen BUY quality."""
from types import MethodType
import inspect,textwrap
import numpy as np


def next_wait(age,eligible,submitted,resource_excluded,etf):
    age=np.asarray(age,int)
    keep=np.asarray(eligible,bool)&~np.asarray(submitted,bool)&np.asarray(resource_excluded,bool)
    result=np.where(keep,age+1,0)
    result[int(etf)]=0
    return result


def reorder_buys(intents,age,etf,binding):
    if not binding:return intents
    slots=[j for j,x in enumerate(intents) if x['side']=='BUY' and x['index']!=etf]
    if not any(age[intents[j]['index']]>0 for j in slots):return intents
    # Original same-band BUY reserve order equals original demand-value order.
    buys=sorted([intents[j] for j in slots],key=lambda x:(-age[x['index']],-x['reserved_cash'],x['index']))
    result=list(intents)
    for j,x in zip(slots,buys):result[j]=x
    return result


class BuyWaitPlanner:
    def __init__(self,original,stock,dates,qualify):
        self.original=original;self.stock=np.asarray(stock);self.axis={str(d):i for i,d in enumerate(dates)}
        if self.stock.shape!=(len(dates),len(original.codes)):raise ValueError('prior-known state axes')
        self.qualify=qualify;self.wait=np.zeros(len(original.codes),int)
        self.policy=original.policy;self.diagnostics=original.diagnostics;self.wait_daily=[]
        self.etf=original.etf;self.funded=[]
        source=textwrap.dedent(inspect.getsource(original.plan.__func__))
        seams={
            "errors=weights*nav-values;error=cfg.get('execution_min_error',.01)":
            "errors=weights*nav-values;error=cfg.get('execution_min_error',.01)\n    errors=self._wait_owner.apply_quality(errors,day)",
            'desired=[dict(x) for x in intents]':
            'intents=self._wait_owner.reorder(intents,confirmed,day,cap)\n    desired=[dict(x) for x in intents]',
            "if self.changes.get('kind')=='ticket_quota':":
            "self._wait_owner.funded=[dict(x) for x in intents]\n    if self.changes.get('kind')=='ticket_quota':",
            'return primary':'self._wait_owner.finish(desired,primary,day,cap)\n    return primary'}
        for needle,replacement in seams.items():
            if source.count(needle)!=1:raise ValueError('Original Planner seam changed: '+needle)
            source=source.replace(needle,replacement)
        namespace=dict(original.plan.__func__.__globals__)
        self.map_tickets=namespace['map_tickets']
        original._wait_owner=self
        exec(compile(source,'<quality-and-prior-buy-wait-planner>','exec'),namespace)
        original.plan=MethodType(namespace['plan'],original)

    def apply_quality(self,errors,day):
        return self.qualify(errors,self.stock[self.axis[str(day)]],self.etf)

    def reorder(self,intents,confirmed,day,cap):
        reserved=sum(x['reserved_cash'] for x in intents)
        needed=sum(len(self.map_tickets([x],day,cap)) for x in intents)
        return reorder_buys(intents,self.wait,self.etf,reserved>confirmed+1e-8 or needed>cap)

    def finish(self,desired,primary,day,cap):
        eligible=np.zeros(len(self.wait),bool);submitted=eligible.copy();excluded=eligible.copy()
        funded={x['index']:x['quantity'] for x in self.funded if x['side']=='BUY'}
        actual_tickets=len(self.map_tickets(primary,day,cap))
        for x in primary:
            if x['side']=='BUY' and x['quantity']>=1:submitted[x['index']]=True
        for x in desired:
            i=x['index']
            if x['side']=='BUY' and i!=self.etf and x['quantity']>=1:
                eligible[i]=True
                excluded[i]=funded.get(i,0)<1 or actual_tickets==cap
        previous=self.wait.copy()
        self.wait=next_wait(previous,eligible,submitted,excluded,self.etf)
        self.wait_daily.append(dict(date=str(day),prior_waiting_names=int((previous>0).sum()),new_waiting_names=int((self.wait>0).sum()),maximum_wait=int(self.wait.max())))

    def plan(self,*args):return self.original.plan(*args)
