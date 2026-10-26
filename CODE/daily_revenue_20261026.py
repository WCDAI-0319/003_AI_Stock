"""Signed current YoY at the existing signal-close as-of clock, no new data."""
from datetime import date
import numpy as np


def asof_revenue_score(dates,current,age,available_at):
    days=np.asarray(dates).astype(str)
    values,ages,available=np.asarray(current,float),np.asarray(age,float),np.asarray(available_at).astype(str)
    if (days.ndim!=1 or values.ndim!=2 or values.shape!=ages.shape or
        values.shape!=available.shape or len(values)!=len(days)):
        raise ValueError('Aligned date/current/age/availability axes required')
    if np.any(days[1:]<=days[:-1]):raise ValueError('Strictly increasing signal dates required')
    for item in np.unique(np.concatenate([days,available.ravel()])):
        if item and date.fromisoformat(item).isoformat()!=item:raise ValueError('Canonical ISO date required')
    known=(np.isfinite(values)&np.isfinite(ages)&(ages>=0)&(ages<=120)&
           (available!='')&(available<=days[:,None]))
    return np.where(known,values,np.nan)


def revenue_availability(score,eligible):
    values,ok=np.asarray(score,float),np.asarray(eligible,bool)
    if values.ndim!=2 or values.shape!=ok.shape:raise ValueError('Whole original eligible axes required')
    active=np.zeros(len(values),bool);reason=np.full(len(values),'EMPTY',dtype='<U7')
    for j in range(len(values)):
        pool=values[j,ok[j]]
        if not len(pool):continue
        if not np.isfinite(pool).all():reason[j]='UNKNOWN'
        elif np.ptp(pool)<=1e-12:reason[j]='FLAT'
        else:active[j]=True;reason[j]='USED'
    return active,reason
