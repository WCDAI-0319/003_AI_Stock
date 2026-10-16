"""Read-only price-path diagnostics, never emits FILLED or changes an account."""
import sys
from pathlib import Path
import math
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
import repository_runtime as rt
from engine_activation import round_price,_quote,_venue_active,ODD_START,AFTER_OPEN,EPS

def truth(value):return str(value).lower() in ['true','1','1.0']

def touch_proxy(order,bar,volume,path='OHLC'):
    op,hi,lo,cl=map(float,bar);limit=float(order['limit_price']);venue=order['venue'];out=dict(touch=False,daily_touch=False,quote=None,time=None,active_min=None,invalid='',limit_legal=True)
    if not np.isfinite([op,hi,lo,cl,volume]).all() or min(op,hi,lo,cl,volume)<=0 or lo>hi or op<lo-EPS or op>hi+EPS or cl<lo-EPS or cl>hi+EPS:
        out['invalid']='INVALID_BAR';return out
    out['daily_touch']=lo<=limit+EPS
    if hi==lo and any(np.isclose(hi,float(order[k]),rtol=1e-10,atol=1e-10) for k in ['lower_limit','upper_limit']):out['invalid']='LOCKED_LIMIT';return out
    if path not in ['OHLC','OLHC']:raise ValueError('declared path only')
    points=np.array([op,hi,lo,cl]) if path=='OHLC' else np.array([op,lo,hi,cl])
    times={0.,AFTER_OPEN,ODD_START,1.,2.,3.,4.}
    for segment in range(3):
        a,b=points[segment:segment+2]
        if abs(b-a)>EPS and min(a,b)-EPS<=limit<=max(a,b)+EPS:times.add(float(segment+np.clip((limit-a)/(b-a),0.,1.)))
    anchors=[0.,AFTER_OPEN,ODD_START,1.,2.,3.,4.];times={next((a for a in anchors if abs(t-a)<=1e-12),t) for t in times}
    allowed=[t for t in sorted(times) if _venue_active(venue,t)];out['active_min']=min(_quote(points,t) for t in allowed)
    out['limit_legal']=abs(round_price(limit,'BUY',order['code'])-limit)<=1e-8
    for t in allowed:
        price=_quote(points,t)
        if price<=limit+EPS:
            rounded=round_price(price,'SELL',order['code'])
            if rounded<=limit+EPS:out.update(touch=True,quote=float(rounded),time=float(t));break
    return out

def classify(order,probe):
    if order['status']=='FILLED':return 'FILLED'
    if order['status'] in ['STALE_ACTION','STALE_MARK','INVALID_BAR','LOCKED_LIMIT'] or probe['invalid']:return 'C_LOCKED_OR_INVALID_PROXY'
    if not probe['limit_legal']:return 'D_TICK_OR_QUALIFICATION_PROXY'
    if not probe['daily_touch']:return 'A_LIMIT_NOT_TOUCHED_PROXY'
    if probe['active_min'] is not None and probe['active_min']>order['limit_price']+EPS:return 'B_VENUE_TIME_PROXY'
    if not probe['touch'] or not truth(order.get('preopen_funded',False)) or order['status']=='UNFUNDED_AT_ELIGIBLE_PRICES':return 'D_TICK_OR_QUALIFICATION_PROXY'
    return 'E_UNEXPLAINED_ENGINE_OUTCOME'

def resize_parent(original,reference,coefficient,fee):
    x=dict(original);limit=round_price(float(reference)*coefficient,'BUY',str(x['code']));budget=float(original['reserved_cash'])
    qty=min(int(np.floor(original['quantity']+1e-9)),max(0,int(np.floor(budget/(limit*(1+fee))+1e-9))))
    x.update(quantity=qty,qty=qty,limit_price=limit,limit=limit,reserved_cash=qty*limit*(1+fee),fee_rate=fee)
    assert x['reserved_cash']<=budget+1e-5
    return x

def future_mark(panel,t,index,entry,horizon,fee):
    end=t+horizon;out=dict(validity='CENSORED',gross=None,after_buy_cost=None,end_date='',action_count=0,missing_inside=0,zero_volume_inside=0)
    if end>=len(panel['dates']):return out
    out['end_date']=str(panel['dates'][end]);prices=panel['close'][t+1:end+1,index];actions=panel['actions'][t+1:end+1,index]
    out['missing_inside']=int(np.sum(~np.isfinite(prices)|(prices<=0)));out['zero_volume_inside']=int(np.sum(~np.isfinite(panel['volume'][t+1:end+1,index])|(panel['volume'][t+1:end+1,index]<=0)))
    if not np.isfinite(prices[-1]) or prices[-1]<=0:out['validity']='MISSING_ENDPOINT';return out
    if not np.isfinite(actions).all() or np.any(actions<=0) or not np.isfinite(entry) or entry<=0:out['validity']='INVALID_ACTION_OR_ENTRY';return out
    out['action_count']=int(np.sum(~np.isclose(actions,1.,rtol=1e-12,atol=0.)));factor=float(prices[-1]*np.prod(actions)/entry)
    if not np.isfinite(factor):out['validity']='INVALID_ACTION_OR_ENTRY';return out
    out.update(validity='VALID_MARK_PROXY',gross=factor-1,after_buy_cost=factor/(1+fee)-1)
    return out

def nonoverlap(times,horizon):
    last=-10**9;out=[]
    for t in times:
        keep=t>last+horizon
        out.append(keep)
        if keep:last=t
    return out
