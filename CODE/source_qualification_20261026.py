"""Selected-core input qualification, not a market-wide source-health certificate."""
from datetime import date
import re
import numpy as np


def core_source_gate(native,dates,financial):
    w=np.asarray(native,float);dates=np.asarray(dates).astype(str)
    if w.ndim!=2 or len(w)!=len(dates) or not np.isfinite(w).all() or (w<0).any() or (w.sum(1)>1+1e-8).any():raise ValueError('Valid unlevered selected core axes required')
    current=np.asarray(financial['revenue_yoy_pct'],float);prior=np.asarray(financial['prior_revenue_yoy_pct'],float)
    age=np.asarray(financial['revenue_age_days'],float);available=np.asarray(financial['revenue_available_at']).astype(str)
    if any(x.shape!=w.shape for x in [current,prior,age,available]):raise ValueError('Financial/core axes')
    valid_strings=[]
    for value in np.unique(available):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',str(value)):continue
        try:date.fromisoformat(str(value))
        except ValueError:continue
        valid_strings.append(value)
    valid=np.isin(available,valid_strings)
    parsed=np.full(w.shape,np.datetime64('NaT','D'),dtype='datetime64[D]')
    parsed[valid]=available[valid].astype('datetime64[D]')
    expected_age=(dates.astype('datetime64[D]')[:,None]-parsed).astype('timedelta64[D]').astype(float)
    complete=valid&(available<=dates[:,None])&np.isfinite(current)&np.isfinite(prior)&np.isfinite(age)&(age>=0)&(age<=120)&(np.abs(age-expected_age)<1e-9)
    selected=w>0
    # Empty selected core is inapplicable, not a claim that the feed is healthy.
    failed=np.any(selected&~complete,axis=1)
    return failed,w.sum(1),complete


def preopen(signal,offset=0,length=None):
    values=np.asarray(signal)
    length=len(values)-offset if length is None else length
    if offset<0 or length<1 or offset+length>len(values):raise ValueError('Signal/account alignment')
    result=np.zeros(length,dtype=values.dtype)
    result[1:]=values[offset:offset+length-1]
    return result


class SourceQualifiedController:
    def __init__(self,parent,failed,budget,confirmed,etf,enabled):
        self.parent=parent;self.failed=np.asarray(failed,bool);self.budget=np.asarray(budget,float);self.confirmed=np.asarray(confirmed,bool)
        if self.failed.ndim!=1 or self.budget.shape!=self.failed.shape or self.confirmed.shape!=self.failed.shape or not np.isfinite(self.budget).all() or (self.budget<0).any() or (self.budget>1+1e-8).any():raise ValueError('Prealigned qualification axes and gross budget')
        self.etf=int(etf);self.enabled=bool(enabled);self.calls=0;self.daily=[]

    def decide(self,t,weights,prior_nav,cfg):
        if t!=self.calls:raise ValueError('Exactly one chronological parent call per decision required')
        w,c,diag=self.parent.decide(t,weights,prior_nav,cfg);self.calls+=1
        active=bool(self.enabled and self.failed[t] and self.budget[t]>0)
        out=w
        route='PARENT'
        if active:
            out=np.zeros_like(w)
            if self.confirmed[t]:out[self.etf]=self.budget[t];route='REFERENCE_ETF'
            else:route='CASH'
        assert np.isfinite(out).all() and (out>=0).all() and out.sum()<=1+1e-8
        diag=dict(diag,target_exposure=float(out.sum()),selected_core_source_failed=bool(self.failed[t]),selected_source_abstention_active=active,source_fallback_route=route,parent_shadow_exposure=float(np.sum(w)))
        self.daily.append(dict(decision_index=t,signal_index=t-1,source_failed=bool(self.failed[t]),abstention_active=active,route=route,source_core_budget=float(self.budget[t]),parent_shadow_exposure=float(np.sum(w)),target_exposure=float(out.sum()),parent_calls=self.calls))
        return out,c,diag
