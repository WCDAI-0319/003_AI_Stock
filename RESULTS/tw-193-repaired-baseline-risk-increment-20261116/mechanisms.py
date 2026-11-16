"""Preregistered causal research mechanisms; no trading or source certification."""
import math
from bisect import bisect_left
from datetime import datetime, time
from zoneinfo import ZoneInfo
import numpy as np


def shared_cap(intents, holdings, marks, nav, total_risk, name_risk, loss, phase):
    ready = phase == 'READY' and loss is not None and math.isfinite(loss) and loss > 0 and nav > 0
    used = {}
    inventory = sum(float(q)*float(p)*loss for q,p in zip(holdings, marks)
                    if q > 0 and math.isfinite(p) and p > 0) if ready else 0.
    # An unvalued positive inventory makes the remaining risk unmeasurable.
    inventory_unknown = any(q > 0 and (not math.isfinite(p) or p <= 0) for q,p in zip(holdings,marks))
    room = max(0., nav*total_risk-inventory) if ready and not inventory_unknown else 0.
    out, audit = [], []
    for original in intents:
        item=dict(original);i=int(item['index']);wanted=float(item['quantity'])
        if item['side'] != 'BUY':
            out.append(item);continue
        p=float(marks[i]);before=room
        if not ready:
            allowed=wanted
        elif not math.isfinite(p) or p <= 0:
            allowed=0.
        else:
            cost=p*loss
            name_room=max(0., nav*name_risk-(float(holdings[i])+used.get(i,0.))*cost)
            allowed=min(wanted, float(math.floor(min(room,name_room)/cost+1e-10)))
            room=max(0.,room-allowed*cost)
        used[i]=used.get(i,0.)+allowed
        item['quantity']=item['qty']=allowed
        if 'reserved_cash' in item:
            item['reserved_cash']*=allowed/wanted if wanted else 0.
        out.append(item)
        audit.append(dict(index=i,phase=phase,wanted_qty=wanted,allowed_qty=allowed,
                          inventory_risk=inventory,remaining_before=before,remaining_after=room,
                          inventory_unknown=inventory_unknown,loss=loss,nav=nav))
    return out,audit


def us_add_filter(intents, holdings, relative, trigger):
    out=[];blocked=[]
    for original in intents:
        o=dict(original);i=int(o['index'])
        if trigger and o['side']=='BUY' and holdings[i]>=1 and np.isfinite(relative[i]) and relative[i]<0:
            blocked.append(dict(index=i,wanted_qty=float(o['quantity']),relative20=float(relative[i])))
            o['quantity']=o['qty']=0.
            if 'reserved_cash' in o:o['reserved_cash']=0.
        out.append(o)
    return out,blocked


def persistent_strong(stock):
    s=np.asarray(stock)==1;out=np.zeros_like(s)
    out[2:]=s[2:]&s[1:-1]&s[:-2]
    return out


def us_clock(tw_dates, sox, comp):
    ny=ZoneInfo('America/New_York');taipei=ZoneInfo('Asia/Taipei')
    sessions=sorted(sox);out=[]
    for t,day in enumerate(tw_dates):
        cutoff=datetime.combine(datetime.fromisoformat(day).date(),time(8,25),taipei)
        previous=datetime.combine(datetime.fromisoformat(tw_dates[t-1]).date(),time(8,25),taipei) if t else None
        k=bisect_left(sessions,day)-1
        row=dict(date=day,cutoff=cutoff.isoformat(),status='MISSING',trigger=False,
                 publication_time='UNKNOWN_HISTORICAL_PROXY',us_session=None)
        if k>=0:
            session=sessions[k];closed=datetime.combine(datetime.fromisoformat(session).date(),time(16),ny).astimezone(taipei)
            assert closed<cutoff
            row.update(us_session=session,us_close_taipei=closed.isoformat(),sox_return=sox[session],comp_return=comp.get(session))
            if previous and closed<=previous:row['status']='NO_NEW_SESSION'
            elif session not in comp:row['status']='MISSING_COMP'
            else:
                row['status']='NEW_CLOSED_PROXY'
                row['spread']=sox[session]-comp[session]
                row['trigger']=bool(sox[session]<0 and row['spread']<=-.02)
        out.append(row)
    return out
