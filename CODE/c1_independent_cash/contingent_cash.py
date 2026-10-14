"""Fixed pre-open conditional intents; actualcash gate,explicit intraday assumption."""
from threading import RLock
import numpy as np
import engine_contingent as engine
import execution_cash as prior

_PLAN=engine.plan_orders;_FILL=engine.fill_price;_LOCK=RLock()

def plan_orders(qty,marks,cash,weights,fee,cfg=None,max_orders=None,min_error=None):
    c=cfg or {};cap=prior.cap_value(c,max_orders)
    # Validate all ordinary policy fields without using today's information.
    prior.plan_orders(qty,marks,cash,weights,fee,c,cap,min_error)
    values=engine._values(np.asarray(qty),np.asarray(marks));nav=float(cash+values.sum())
    if nav<=0 or not cap:return []
    error=c.get('execution_min_error',.005);be=c.get('buy_min_error',error);se=c.get('sell_min_error',error)
    buyband=c.get('execution_buy_band',1.1);sellband=c.get('execution_sell_band',.9)
    marks=np.asarray(marks);qty=np.asarray(qty);errors=np.asarray(weights)*nav-values
    cashbudget=max(0.,cash-c.get('cash_buffer',0.)*nav)
    etf=c.get('cash_etf_index',0)
    if c.get('cash_mode','none')=='park' and weights[etf]<=1e-15:
        factor=(1. if c.get('quantity_reference','mark')=='limit' else buyband)*(1+fee)
        need=np.where(np.isfinite(marks)&(marks>0)&(errors>=be*nav)&(errors>1e-12),errors*factor,0.);need[etf]=0.
        errors[etf]=-min(values[etf],max(0.,need.sum()-cashbudget))
    valid=np.isfinite(marks)&(marks>0)&(np.abs(errors)>1e-12)&np.where(errors>0,errors>=be*nav,-errors>=se*nav)
    buys=sorted(np.flatnonzero(valid&(errors>0)),key=lambda i:(-errors[i],int(i)))
    sells=sorted(np.flatnonzero(valid&(errors<0)),key=lambda i:(errors[i],int(i)))
    priority=c.get('priority','sell_first')
    if priority=='sell_first':indices=sells+buys
    elif priority=='buy_first':indices=buys+sells
    else:
        indices=[]
        for k in range(max(len(buys),len(sells))):
            if k<len(sells):indices.append(sells[k])
            if k<len(buys):indices.append(buys[k])
    orders=[]
    for i in indices[:cap]:
        buy=errors[i]>0;limit=float(marks[i]*(buyband if buy else sellband))
        q=abs(float(errors[i]))/(limit if buy and c.get('quantity_reference','mark')=='limit' else marks[i])
        if not buy:q=min(q,qty[i])
        if q<=1e-12:continue
        orders.append(dict(index=int(i),side='BUY' if buy else 'SELL',quantity=float(q),qty=float(q),limit_price=limit,limit=limit,
            reserved_cash=float(q*limit*(1+fee)) if buy else 0.,lower_limit=float(marks[i]*.9),upper_limit=float(marks[i]*1.1)))
    pool=cashbudget+sum(o['quantity']*o['limit_price']*(1-fee) for o in orders if o['side']=='SELL')
    sizing=c.get('planned_funding','conservative_pool')
    if sizing not in ['conservative_pool','whole_targets']:raise ValueError('unknownpreplannedfunding')
    if sizing=='conservative_pool':
        total=sum(o['reserved_cash'] for o in orders)
        scale=min(1.,pool/total) if total>0 else 1.
        for o in orders:
            if o['side']!='BUY':continue
            original=o['quantity']
            q=original*scale if c.get('allocation','sequential')=='proportional' else min(original,max(0.,pool)/(o['limit_price']*(1+fee)))
            # A preconfigured target whose plannedpool is exhausted is retained
            # as a whole conditional intent. It counts towardcap and can only
            # fill if actualcash later reaches its original fixedthreshold.
            if q<=1e-12:q=original;o['expected_unfunded_intent']=True
            o['quantity']=o['qty']=q;o['reserved_cash']=q*o['limit_price']*(1+fee)
            pool-=o['reserved_cash']
    if c.get('cash_mode','none')=='park' and len(orders)<cap and not any(o['index']==etf for o in orders):
        unused=cashbudget+sum(o['quantity']*o['limit_price']*(1-fee) for o in orders if o['side']=='SELL')-sum(o['reserved_cash'] for o in orders)
        if np.isfinite(marks[etf]) and marks[etf]>0 and unused>max(1e-8,be*nav):
            limit=float(marks[etf]*buyband);q=unused/(limit*(1+fee))
            orders.append(dict(index=int(etf),side='BUY',quantity=q,qty=q,limit_price=limit,limit=limit,
                reserved_cash=unused,lower_limit=float(marks[etf]*.9),upper_limit=float(marks[etf]*1.1)))
    assert len(orders)<=cap and len({o['index'] for o in orders})==len(orders)
    return orders

def simulate(panel,targets,fee,cfg=None,max_orders=None,**kwargs):
    c=dict(cfg or {});cap=prior.cap_value(c,max_orders)
    assumption=c.get('intraday_assumption','declared_sequence_touch')
    if assumption not in ['declared_sequence_touch','open_only']:raise ValueError('unknownintradayassumption')
    if c.get('cash_mode','none')=='park':c['cash_etf_index']=list(panel['codes']).index('0050')
    telemetry=[]
    def fixed(qty,marks,cash,weights,fee,requested=15,min_error=.005):
        batch=plan_orders(qty,marks,cash,weights,fee,c,requested)
        telemetry.append((cash,sum(o['reserved_cash'] for o in batch)))
        return batch
    def fill(order,open_,high,low,volume):
        price=_FILL(order,open_,high,low,volume)
        if assumption=='open_only' and price is not None:
            favorable=(open_<=order['limit_price']) if order['side']=='BUY' else (open_>=order['limit_price'])
            return float(open_) if favorable else None
        return price
    with _LOCK:
        oldplan,oldfill=engine.plan_orders,engine.fill_price;engine.plan_orders=fixed;engine.fill_price=fill
        try:result=engine.simulate(panel,targets,fee,max_orders=cap,**kwargs)
        finally:engine.plan_orders=oldplan;engine.fill_price=oldfill
    if kwargs.get('start',0)==0 and len(result['dates']):telemetry.insert(0,(kwargs.get('initial_capital',1e6),0.))
    result['prior_cash']=np.array([x[0] for x in telemetry]);result['reserved_cash']=np.array([x[1] for x in telemetry])
    result['funding_mode']='contingent';result['intraday_assumption']=assumption
    return result
