"""Causal target transfers at the archived native ADD planning seam."""
from hashlib import sha256

import numpy as np

EPS=1e-10


def spread(amount, capacity, weights=None):
    assigned=np.zeros(len(capacity),float)
    if amount<=EPS or not len(capacity):
        return assigned
    room=capacity.astype(float).copy()
    priority=room.copy() if weights is None else weights.astype(float)
    left=min(float(room.sum()),float(amount))
    while left>EPS:
        active=room>EPS
        w=np.where(active,priority,0.)
        if w.sum()<=EPS:
            break
        batch=np.minimum(room,left*w/w.sum())
        assigned+=batch
        room-=batch
        left-=float(batch.sum())
        if batch.sum()<=EPS:
            break
    return assigned


def by_seed(indices, codes, day, seed, capacity, nth, amount):
    ordered=sorted(indices,key=lambda i:sha256(f'{seed}|{day}|{codes[i]}'.encode()).digest())
    if not ordered or not nth:
        return np.array([],dtype=int)
    if nth==1:
        ready=[i for i in ordered if capacity[i]>=amount-EPS]
        return np.array(ready[:1] or [max(ordered,key=lambda i:capacity[i])])
    chosen=[]
    for offset,i in enumerate(ordered):
        left=nth-len(chosen)-1
        available=sum(sorted((capacity[j] for j in ordered[offset+1:]),reverse=True)[:left])
        if sum(capacity[j] for j in chosen)+capacity[i]+available>=amount-EPS:
            chosen.append(i)
        if len(chosen)==nth:
            break
    if len(chosen)<nth:
        others=sorted(set(ordered)-set(chosen),key=lambda i:(-capacity[i],ordered.index(i)))
        chosen.extend(others[:nth-len(chosen)])
    return np.asarray(chosen,dtype=int)


def transfer(weights, qty, marks, cash, cfg, codes, agree, mode, day,
             amount_twd=None, count=None, seed=None, native_buys=None, own_rank_up=None):
    w=np.asarray(weights,dtype=float).copy()
    value=qty*np.where(np.isfinite(marks),marks,0.)
    nav=cash+value.sum()
    blank=(w,None,[])
    if nav<=0:
        return blank
    stock=np.asarray([code!='0050' for code in codes])
    owned=value/nav
    extra=w-owned
    threshold=cfg.get('buy_min_error',cfg.get('execution_min_error',.01))
    buy=stock&(extra>threshold)&np.isfinite(marks)&(marks>0)
    held=qty>=1
    matches=np.isin(codes,list(agree))
    ceiling=float(w[stock].max())
    reverse=mode=='reverse'
    if reverse:
        # Reverse is conditional on an actual unmodified native BUY intent.
        wants=np.asarray([i in (native_buys or ()) for i in range(len(w))])
        buy &= wants
        capacity=np.minimum(np.maximum(extra,0.)*.05,np.maximum(extra-threshold,0.))
    else:
        capacity=np.minimum(np.maximum(extra,0.)*.05,np.maximum(0.,ceiling-w))
    capacity=np.where(buy&held,capacity,0.)
    if seed is not None:
        requested=amount_twd/nav
        indices=by_seed(np.flatnonzero(capacity>EPS),codes,day,seed,capacity,count,requested)
        receivers=np.isin(np.arange(len(w)),indices)
        others=buy&~receivers
    else:
        receivers=buy&held&matches
        if own_rank_up is not None:
            receivers &= own_rank_up
        others=buy&~matches
        requested=float(capacity[receivers].sum())
        if amount_twd is not None:
            requested=min(requested,amount_twd/nav)
    if reverse:
        donor_room=np.maximum(0.,ceiling-w[others])
        other_weights=np.maximum(extra[others],0.)
    else:
        # This is precisely the archived +5% rule, including the threshold
        # cushion retained by donors and the original maximum stock weight.
        donor_room=np.maximum(0.,extra[others]-threshold)
        other_weights=None
    room=float(capacity[receivers].sum())
    shift=min(float(requested),room,float(donor_room.sum()))
    idx=np.flatnonzero(receivers)
    record=dict(date=day,nav=float(nav),requested_twd=float(requested*nav),
                transferred_twd=float(shift*nav),selected='|'.join(codes[i] for i in idx),
                selected_count=len(idx),matches=sum(int(matches[i]) for i in idx))
    if shift<=EPS:
        return w,record,[]
    fav=capacity[receivers]*(shift/room)
    if reverse:
        w[receivers]-=fav
        w[others]+=spread(shift,donor_room,other_weights)
    else:
        # Preserve the order of operations from the archived experiment.
        w[receivers]+=fav
        w[others]-=donor_room*(shift/donor_room.sum())
    if not np.isclose(w.sum(),sum(weights),rtol=0.,atol=1e-10):
        raise ValueError('stock target budget changed')
    if any(w[~stock]!=np.asarray(weights)[~stock]) or w[stock].max()>ceiling+EPS:
        raise ValueError('ETF target or stock cap changed')
    return w,record,list(idx)

def resize_existing_intents(orders, qty, marks, weights, cash, codes, confirmed,
                            fee, marked, day, *, reverse=False, amount=None,
                            count=None, seed=None):
    """Transfer cash between approved ADD buy intents without reapplying the gate."""
    nav=cash+np.dot(qty,np.where(np.isfinite(marks),marks,0.))
    if nav<=0:
        raise ValueError('invalid preopen NAV')
    stock=np.asarray([c!='0050' for c in codes])
    ceiling=max(np.asarray(weights)[stock])
    live=[o for o in orders if o['side']=='BUY' and stock[o['index']] and o['quantity']>=1
          and not o.get('parking_intent') and np.isfinite(marks[o['index']]) and marks[o['index']]>0]
    def unit(order):
        return order['limit_price']*(1+fee)

    quantities=np.asarray([o['quantity'] for o in live])
    units=np.asarray([unit(o) for o in live])
    room=np.asarray([max(0.,ceiling*nav/marks[o['index']]-qty[o['index']]-o['quantity'])*unit(o)
                     for o in live])
    available=np.maximum(0.,quantities-1.)*units
    maximum=.05*quantities*units
    limits=maximum if reverse else np.minimum(maximum,room)
    held=np.asarray([qty[o['index']]>=1 for o in live],dtype=bool)
    names=[codes[o['index']] for o in live]
    match=np.asarray([code in marked for code in names],dtype=bool)
    if seed is None:
        picked=np.flatnonzero(held & match)
    else:
        picked=by_seed(np.flatnonzero(held & (limits>EPS)),names,day,seed,limits,count,amount)
    other=np.ones(len(live),dtype=bool)
    other[picked]=False
    capacity=room[other] if reverse else available[other]
    priority=(quantities*units)[other] if reverse else None
    selected_room=float(limits[picked].sum())
    requested=selected_room if amount is None else min(selected_room,amount)
    shared=min(requested,float(capacity.sum()))
    trace=dict(date=day,nav=float(nav),requested_twd=requested,transferred_twd=shared,
               selected='|'.join(names[i] for i in picked),selected_count=len(picked),
               matches=int(match[picked].sum()),matched_target_twd=shared)
    if shared<=EPS:
        return orders,trace,[]

    old_total=sum(o['reserved_cash'] for o in orders)
    def resize(order,delta):
        order['quantity']+=delta/unit(order)
        order['qty']=order['quantity']
        order['reserved_cash']=order['quantity']*unit(order)
    sign=-1 if reverse else 1
    for i,value in zip(picked,limits[picked]*(shared/selected_room),strict=True):
        resize(live[i],sign*value)
    for i,value in zip(np.flatnonzero(other),spread(shared,capacity,priority),strict=True):
        resize(live[i],-sign*value)
    assert abs(sum(o['reserved_cash'] for o in orders)-old_total)<1e-5
    assert old_total<=confirmed+1e-5
    return orders,trace,[live[i]['index'] for i in picked]
