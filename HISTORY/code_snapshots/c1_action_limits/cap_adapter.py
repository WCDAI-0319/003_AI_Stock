"""Prior-close fixed price/error policy on the dedicated configurable-cap copy."""
from threading import RLock
import numpy as np
import engine_cap

_BASE=engine_cap.plan_orders
_LOCK=RLock()


def resolve_cap(cfg,max_orders):
    cfg=cfg or {};cap=cfg.get('max_orders',15) if max_orders is None else max_orders
    if not isinstance(cap,(int,np.integer)) or cap<0 or cap>30:raise ValueError('integer daily cap must be0..30')
    if 'max_orders' in cfg and cfg['max_orders']!=cap:raise ValueError('cfg/explicit daily cap differ')
    return int(cap)


def plan_orders(qty,marks,cash,weights,fee,cfg=None,max_orders=None,min_error=None):
    cfg=cfg or {};cap=resolve_cap(cfg,max_orders)
    error=cfg.get('execution_min_error',.005) if min_error is None else min_error
    buy_band=cfg.get('execution_buy_band',1.1);sell_band=cfg.get('execution_sell_band',.9)
    if not (np.isfinite(buy_band) and np.isfinite(sell_band) and .9<=buy_band<=1.1 and .9<=sell_band<=1.1):
        raise ValueError('fixed prior-mark bands require90..110percent')
    control=_BASE(qty,marks,cash,weights,fee,cap,error)
    if (buy_band,sell_band)==(1.1,.9):return control
    qty,marks,weights=(np.asarray(x,dtype=float) for x in [qty,marks,weights])
    values=engine_cap._values(qty,marks);nav=float(cash+values.sum())
    if nav<=0 or cap==0:return []
    errors=weights*nav-values
    ix=np.flatnonzero(np.isfinite(marks)&(marks>0)&(np.abs(errors)>=error*nav))
    ix=sorted(ix,key=lambda i:(errors[i]>=0,-abs(errors[i]),int(i)))
    available=max(0.,float(cash));orders=[]
    for i in ix:
        buy=errors[i]>0;quantity=abs(float(errors[i]))/float(marks[i]);limit=float(marks[i])*(buy_band if buy else sell_band)
        if buy:
            quantity=min(quantity,available/(limit*(1.+fee)));reserved=quantity*limit*(1.+fee)
        else:quantity=min(quantity,float(qty[i]));reserved=0.
        if quantity<=1e-12:continue
        orders.append(dict(index=int(i),side='BUY' if buy else 'SELL',quantity=quantity,qty=quantity,
            limit_price=limit,limit=limit,reserved_cash=reserved,lower_limit=float(marks[i])*.9,upper_limit=float(marks[i])*1.1))
        available-=reserved
        if len(orders)>=cap:break
    return orders


def simulate(panel,targets,fee,cfg=None,max_orders=None,**kwargs):
    cap=resolve_cap(cfg,max_orders)
    with _LOCK:
        original=engine_cap.plan_orders
        engine_cap.plan_orders=lambda qty,marks,cash,weights,fee,max_orders=15,min_error=None:plan_orders(
            qty,marks,cash,weights,fee,cfg,max_orders,min_error)
        try:return engine_cap.simulate(panel,targets,fee,max_orders=cap,**kwargs)
        finally:engine_cap.plan_orders=original
