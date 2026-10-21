"""Small fixed-rule helpers for the repaired-baseline research version.

Financial extension matches the existing historical-cache adapter. It does not
add observations, refresh stale revenue or change the original120-day guard.
"""
import numpy as np
import hashlib
from pathlib import Path

FINANCIAL_FIELDS=('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at')

def extend_financial(panel,cache):
    dates=np.asarray(panel['dates']).astype(str);old=np.asarray(cache['dates']).astype(str)
    codes=np.asarray(panel['codes']).astype(str);n=len(old)
    assert n>0 and len(dates)>=n and np.all(dates[1:]>dates[:-1])
    np.testing.assert_array_equal(dates[:n],old)
    np.testing.assert_array_equal(codes,np.asarray(cache['codes']).astype(str))
    assert set(cache)=={'dates','codes',*FINANCIAL_FIELDS}
    available=np.asarray(cache['revenue_available_at'][-1]).astype(str);known=available!=''
    assert np.all(available[known]<=old[-1])
    joined={};extra=len(dates)-n
    for key in FINANCIAL_FIELDS:
        assert cache[key].shape==(n,len(codes))
        tail=np.repeat(cache[key][-1:],extra,axis=0)
        if key=='revenue_age_days' and extra:
            tail=np.full((extra,len(codes)),np.nan)
            tail[:,known]=(dates[n:].astype('datetime64[D]')[:,None]-available[known].astype('datetime64[D]')[None,:]).astype(float)
        joined[key]=np.concatenate([cache[key],tail])
        np.testing.assert_array_equal(joined[key][:n],cache[key])
    return dict(panel,**joined)

def historical_rank(rows,benchmark):
    if any(x['period']!='historical' for x in rows):raise ValueError('historical-only ranking')
    years=sorted(benchmark)
    return sorted(rows,key=lambda x:(-sum(x['annual'][y]>benchmark[y]+1e-12 for y in years),-float(np.prod([1+x['annual'][y] for y in years])),x['id']))

def research_policy(policy,mechanism):
    result=dict(policy)
    if mechanism=='deadband':result['stable_gate']=.05
    elif mechanism not in ('baseline','cash_bridge'):raise ValueError('undeclared policy')
    return result

def cash_bridge(weights,etf,market_confirmed,cap=.2):
    w=np.asarray(weights,float).copy()
    if np.any(~np.isfinite(w)) or np.any(w<0) or w.sum()>1+1e-9:raise ValueError('invalid target')
    if market_confirmed and w.sum()<.9:w[etf]+=min(cap,max(0.,1-float(w.sum())))
    return w

def buy_commitment(qty,marks,cash,weights,fee,cfg,policy):
    qty=np.asarray(qty);marks=np.asarray(marks);weights=np.asarray(weights)
    value=qty*np.where(np.isfinite(marks),marks,0.);nav=float(cash+value.sum())
    errors=weights*nav-value;gate=np.full(len(qty),cfg.get('buy_min_error',cfg.get('execution_min_error',.01)))
    stable=(weights>1e-10)&(qty>=1)
    gate[stable]=np.maximum(gate[stable],policy.get('stable_gate',0.))
    eligible=np.isfinite(marks)&(marks>0)&(errors>1e-10)&(errors>=gate*nav)
    factor=1. if cfg.get('quantity_reference')=='limit' else cfg['execution_buy_band']
    return float(errors[eligible].sum()*factor*(1+fee))

def validate_cached_files(root,expected):
    root=Path(root).resolve()
    for name,wanted in expected.items():
        path=(root/name).resolve()
        if not path.is_relative_to(root):raise ValueError('cache identity path outside input root')
        with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
        if actual!=wanted:raise ValueError('cache identity changed: '+name)


def completed_science(folder):
    """A missing validation report must never reopen completed calculations."""
    folder=Path(folder)
    return (folder/'VERIFIED.json').exists() or ((folder/'HISTORICAL_FREEZE.json').exists() and (folder/'FORWARD_RESULTS.json').exists())
