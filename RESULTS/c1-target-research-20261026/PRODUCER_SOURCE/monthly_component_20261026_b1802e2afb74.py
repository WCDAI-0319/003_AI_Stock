"""Prior-complete-month observed intraday reversal; no learned coefficient."""
from bisect import bisect_right
import numpy as np
from monthly_max_20261026 import _axis
from monthly_forecast_20261026 import _previous_month


def monthly_component_signal(dates,opening,close,observed,calendar):
    days,cal=_axis(dates,'price dates'),_axis(calendar,'calendar')
    op,cl,seen=np.asarray(opening,float),np.asarray(close,float),np.asarray(observed,bool)
    if op.ndim!=2 or op.shape!=cl.shape or op.shape!=seen.shape or len(op)!=len(days):raise ValueError('Aligned rawopen/close/observations required')
    lookup={d:j for j,d in enumerate(days)};months={}
    for d in cal:months.setdefault(d[:7],[]).append(d)
    labels=[]
    for d in days:
        nxt=bisect_right(cal,d)
        if d not in cal or nxt==len(cal):raise ValueError('Missing current or next known calendar session')
        labels.append(d[:7] if cal[nxt][:7]!=d[:7] else _previous_month(d[:7]))
    score=np.full(op.shape,np.nan);cache={};audit={}
    for j,month in enumerate(labels):
        if month not in cache:
            required=months.get(month,[]);missing=[d for d in required if d not in lookup or lookup[d]>j]
            complete=bool(required) and not missing;stat=np.full(op.shape[1],np.nan)
            if complete:
                rows=np.array([lookup[d] for d in required]);valid=seen[rows]&np.isfinite(op[rows])&(op[rows]>0)&np.isfinite(cl[rows])&(cl[rows]>0)
                known=valid.all(axis=0)
                stat[known]=-(np.log(cl[rows][:,known])-np.log(op[rows][:,known])).sum(axis=0)
            cache[month]=stat;audit[month]=dict(axis_complete=complete,scheduled_sessions=len(required),missing_axis_dates=missing,
                 known_stock_count=int(np.isfinite(stat).sum()),first_signal_asof_date=days[j])
        score[j]=cache[month]
    return score,np.asarray(labels),audit


def component_availability(score,eligible):
    score,eligible=np.asarray(score,float),np.asarray(eligible,bool)
    if score.ndim!=2 or score.shape!=eligible.shape:raise ValueError('Score/wholeoriginaleligible axes')
    active=np.zeros(len(score),bool);reasons=np.full(len(score),'EMPTY',dtype='<U7')
    for j in range(len(score)):
        values=score[j,eligible[j]]
        if not len(values):continue
        if not np.isfinite(values).all():reasons[j]='UNKNOWN'
        elif np.ptp(values)<=1e-12:reasons[j]='FLAT'
        else:active[j]=True;reasons[j]='USED'
    return active,reasons
