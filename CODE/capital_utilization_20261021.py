"""Timed cash accounting and prior-observation diagnostics; no account engine."""
import numpy as np
import pandas as pd


def cash_parts(prior,confirmed,reserved,unfilled_reserved,filled_spend,sale_net,end_cash):
    a=[np.asarray(x,float) for x in [prior,confirmed,reserved,unfilled_reserved,filled_spend,sale_net,end_cash]]
    if not all(np.isfinite(x).all() for x in a):raise ValueError('finite money required')
    prior,confirmed,reserved,unfilled_reserved,filled_spend,sale_net,end_cash=a
    parts=dict(unavailable_carry=prior-confirmed,unreserved=confirmed-reserved,
               unfilled_reservation=unfilled_reserved,
               filled_price_saving=reserved-unfilled_reserved-filled_spend,new_sale_net=sale_net)
    tol=max(1e-5,1e-10*max(float(np.max(np.abs(x),initial=0)) for x in a))
    if any(np.any(x < -tol) for x in parts.values()) or np.any(np.abs(sum(parts.values())-end_cash)>tol):
        raise ValueError('cash conservation or reservation identity')
    return {k:float(v) if v.ndim==0 else v for k,v in parts.items()}


def lagged_touch_probability(low,close,actions,window=20,min_count=10,band=.99):
    low,close,actions=[np.asarray(x,float) for x in [low,close,actions]]
    if low.shape!=close.shape or low.shape!=actions.shape or low.ndim!=2:raise ValueError('quote axes')
    previous=np.full_like(close,np.nan);previous[1:]=close[:-1]
    valid=np.isfinite(low)&np.isfinite(previous)&(low>0)&(previous>0)&np.isclose(actions,1.,rtol=0,atol=1e-12)
    hit=np.where(valid,(low<=previous*band).astype(float),np.nan)
    # Row t is the opening decision; the current low is deliberately excluded.
    return pd.DataFrame(hit).rolling(window,min_periods=min_count).mean().shift(1).to_numpy()


def trim_hold(qty,marks,cash,weights,confirmed,buy_commitment,market_confirmed,local_safe,keep_policy_cash=True):
    qty,marks,weights=[np.asarray(x,float) for x in [qty,marks,weights]]
    safe=np.asarray(local_safe,bool)
    if not (qty.shape==marks.shape==weights.shape==safe.shape):raise ValueError('holding axes')
    if np.any(~np.isfinite(weights)) or np.any(weights<0) or weights.sum()>1+1e-9:raise ValueError('original targets')
    values=qty*np.where(np.isfinite(marks),marks,0.);nav=float(cash+values.sum())
    buffer=max(0.,1-float(weights.sum()))*nav if keep_policy_cash else 0.
    funded=np.isfinite([confirmed,buy_commitment,buffer]).all() and confirmed-buy_commitment-buffer>=-1e-6
    return ((qty>1e-10)&(weights>1e-10)&np.isfinite(marks)&(marks>0)&
            (values-weights*nav>1e-10)&safe&bool(market_confirmed)&bool(funded))
