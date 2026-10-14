"""Fixed prior-mark order-price policies; core fill/settle/loop unchanged.

The scoped planner dispatch is serialized and always restored. It is intended
for single-process research/forward calls, not concurrent external core calls.
"""
import sys
from pathlib import Path
from threading import RLock
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'src'))
import engine

_ORIGINAL_PLANNER=engine.plan_orders
_LOCK=RLock()
SCHEMES=[(1.1,.9),(1.,.9),(1.,.98),(.99,.98),(.99,1.),(.97,1.),(.95,1.),(.99,1.02),(.97,1.02)]


def plan_orders(qty,marks,cash,weights,fee,cfg=None,max_orders=15,min_error=.005):
    cfg=cfg or {};buy_band=cfg.get('execution_buy_band',1.1);sell_band=cfg.get('execution_sell_band',.9)
    if (buy_band,sell_band) not in SCHEMES:raise ValueError('undeclared fixed limit-price policy')
    # Original validates identical quantities, weights/cash/fee and order caps.
    control=_ORIGINAL_PLANNER(qty,marks,cash,weights,fee,max_orders,min_error)
    if (buy_band,sell_band)==(1.1,.9):return control
    qty,marks,weights=(np.asarray(x,dtype=float) for x in [qty,marks,weights])
    values=engine._values(qty,marks);nav=float(cash+values.sum())
    if nav<=0 or max_orders==0:return []
    errors=weights*nav-values
    ix=np.flatnonzero(np.isfinite(marks)&(marks>0)&(np.abs(errors)>=min_error*nav))
    ix=sorted(ix,key=lambda i:(errors[i]>=0,-abs(errors[i]),int(i)))
    available=max(0.,float(cash));orders=[]
    for i in ix:
        buy=errors[i]>0;quantity=abs(float(errors[i]))/float(marks[i])
        limit=float(marks[i])*(buy_band if buy else sell_band)
        if buy:
            quantity=min(quantity,available/(limit*(1.+fee)))
            reserved=quantity*limit*(1.+fee)
        else:quantity=min(quantity,float(qty[i]));reserved=0.
        if quantity<=1e-12:continue
        orders.append(dict(index=int(i),side='BUY' if buy else 'SELL',quantity=quantity,qty=quantity,
            limit_price=limit,limit=limit,reserved_cash=reserved,
            lower_limit=float(marks[i])*.9,upper_limit=float(marks[i])*1.1))
        available-=reserved
        if len(orders)>=max_orders:break
    return orders


def simulate(panel,targets,fee,cfg=None,**kwargs):
    with _LOCK:
        previous=engine.plan_orders
        engine.plan_orders=lambda qty,marks,cash,weights,fee,max_orders=15,min_error=.005:plan_orders(
            qty,marks,cash,weights,fee,cfg,max_orders,min_error)
        try:return engine.simulate(panel,targets,fee,**kwargs)
        finally:engine.plan_orders=previous
