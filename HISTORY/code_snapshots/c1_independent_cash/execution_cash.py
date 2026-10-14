"""Fixed prior-close cash deployment; immutable common accounting and fills."""
from threading import RLock
import numpy as np
import engine_cash

_BASE=engine_cash.plan_orders
_LOCK=RLock()


def cap_value(cfg,max_orders):
    cap=cfg.get('max_orders',15) if max_orders is None else max_orders
    if not isinstance(cap,(int,np.integer)) or not 0<=cap<=30:raise ValueError('integer cap0..30')
    if 'max_orders' in cfg and cfg['max_orders']!=cap:raise ValueError('explicit/config cap mismatch')
    return int(cap)


def plan_orders(qty,marks,cash,weights,fee,cfg=None,max_orders=None,min_error=None):
    cfg=cfg or {};cap=cap_value(cfg,max_orders)
    error=cfg.get('execution_min_error',.005) if min_error is None else min_error
    control=_BASE(qty,marks,cash,weights,fee,cap,error)
    buy_band=cfg.get('execution_buy_band',1.1);sell_band=cfg.get('execution_sell_band',.9)
    buy_error=cfg.get('buy_min_error',error);sell_error=cfg.get('sell_min_error',error)
    priority=cfg.get('priority','sell_first');allocation=cfg.get('allocation','sequential')
    cash_mode=cfg.get('cash_mode','none');buffer=cfg.get('cash_buffer',0.)
    reference=cfg.get('quantity_reference','mark')
    if not all(np.isfinite(x) for x in [buy_band,sell_band,buy_error,sell_error,buffer]):raise ValueError('finite policy')
    if not (.9<=buy_band<=1.1 and .9<=sell_band<=1.1 and min(buy_error,sell_error,buffer)>=0 and buffer<=.5):raise ValueError('policy range')
    if priority not in ['sell_first','buy_first','balanced'] or allocation not in ['sequential','proportional']:raise ValueError('unknown allocation')
    if cash_mode not in ['none','park'] or reference not in ['mark','limit']:raise ValueError('unknown cash policy')
    if (buy_band,sell_band)==(1.1,.9) and buy_error==sell_error==error and priority=='sell_first' and allocation=='sequential' and cash_mode=='none' and not buffer and reference=='mark':return control
    qty,marks,weights=(np.asarray(x,dtype=float) for x in [qty,marks,weights])
    values=engine_cash._values(qty,marks);nav=float(cash+values.sum())
    if nav<=0 or not cap:return []
    available=max(0.,cash-buffer*nav);errors=weights*nav-values
    valid=np.isfinite(marks)&(marks>0)
    etf=None
    if cash_mode=='park':
        etf=int(cfg.get('cash_etf_index',0))
        if not 0<=etf<len(qty):raise ValueError('cashETF index')
        # Parking inventory is held until prior-known primary cash demand needs
        # release. A sale today never enlarges the available buy reservation.
        if weights[etf]<=1e-15:
            reserve_factor=(1. if reference=='limit' else buy_band)*(1+fee)
            demand=np.where(valid&(errors>=buy_error*nav)&(errors>1e-12),errors*reserve_factor,0.)
            demand[etf]=0.
            errors[etf]=-min(values[etf],max(0.,demand.sum()-available))
    valid&=np.where(errors>0,errors>=buy_error*nav,-errors>=sell_error*nav)&(np.abs(errors)>1e-12)
    buys=sorted(np.flatnonzero(valid&(errors>0)),key=lambda i:(-errors[i],int(i))) if available>1e-12 else []
    sells=sorted(np.flatnonzero(valid&(errors<0)),key=lambda i:(errors[i],int(i)))
    if priority=='sell_first':indices=sells+buys
    elif priority=='buy_first':indices=buys+sells
    else:
        indices=[]
        for k in range(max(len(buys),len(sells))):
            if k<len(sells):indices.append(sells[k])
            if k<len(buys):indices.append(buys[k])
    scale=1.
    if allocation=='proportional':
        indices=indices[:cap]
        needed=sum(abs(errors[i])/(buy_band if reference=='limit' else 1.)*buy_band*(1+fee) for i in indices if errors[i]>0)
        scale=min(1.,available/needed) if needed>0 else 1.
    orders=[]
    for i in indices:
        buy=errors[i]>0;limit=marks[i]*(buy_band if buy else sell_band)
        quantity=abs(errors[i])/(limit if buy and reference=='limit' else marks[i])
        if buy:
            quantity=min(quantity*scale,available/(limit*(1+fee)));reserved=quantity*limit*(1+fee)
        else:quantity=min(quantity,qty[i]);reserved=0.
        if quantity<=1e-12:continue
        orders.append(dict(index=int(i),side='BUY' if buy else 'SELL',quantity=float(quantity),qty=float(quantity),
            limit_price=float(limit),limit=float(limit),reserved_cash=float(reserved),
            lower_limit=float(marks[i]*.9),upper_limit=float(marks[i]*1.1)))
        available-=reserved
        if len(orders)>=cap:break
    # This is part of the same pre-open batch, based on the original cash less
    # every reserved primary buy. It cannot observe fills/unfilled releases.
    if cash_mode=='park' and len(orders)<cap and valid.shape[0] and np.isfinite(marks[etf]) and marks[etf]>0:
        if not any(o['index']==etf for o in orders) and available>max(1e-8,buy_error*nav):
            limit=float(marks[etf]*buy_band);quantity=available/(limit*(1+fee))
            orders.append(dict(index=etf,side='BUY',quantity=quantity,qty=quantity,limit_price=limit,limit=limit,
                reserved_cash=available,lower_limit=float(marks[etf]*.9),upper_limit=float(marks[etf]*1.1)))
    assert len(orders)<=cap and len({o['index'] for o in orders})==len(orders)
    assert sum(o['reserved_cash'] for o in orders)<=cash+1e-7
    return orders


def simulate(panel,targets,fee,cfg=None,max_orders=None,**kwargs):
    cfg=dict(cfg or {});cap=cap_value(cfg,max_orders)
    if cfg.get('cash_mode','none')=='park':
        if '0050' not in panel['codes']:raise ValueError('0050 parking requires instrument')
        cfg['cash_etf_index']=list(panel['codes']).index('0050')
    telemetry=[]
    def fixed(qty,marks,cash,weights,charge,requested=15,min_error=.005):
        orders=plan_orders(qty,marks,cash,weights,charge,cfg,requested)
        telemetry.append((float(cash),sum(o['reserved_cash'] for o in orders)))
        return orders
    with _LOCK:
        previous=engine_cash.plan_orders
        engine_cash.plan_orders=fixed
        try:result=engine_cash.simulate(panel,targets,fee,max_orders=cap,**kwargs)
        finally:engine_cash.plan_orders=previous
    if kwargs.get('start',0)==0 and len(result['dates']):telemetry.insert(0,(float(kwargs.get('initial_capital',1e6)),0.))
    result['prior_cash']=np.array([x[0] for x in telemetry]);result['reserved_cash']=np.array([x[1] for x in telemetry])
    return result
