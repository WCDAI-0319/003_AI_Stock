"""Extend an immutable asof cache using only its last known observations.

This fixes array layout, not revenue freshness, eligibility or execution rules.
The original frozen signal implementation retains its120-day freshness guard.
No source records, current snapshot or future revenue observations are loaded.
"""
import sys
from pathlib import Path
import numpy as np
from common_actions import OUT, ROOT, read, sha

FIELDS=('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at')


def extend(panel, cache):
    dates=np.asarray(panel['dates']).astype(str)
    old_dates=np.asarray(cache['dates']).astype(str)
    codes=np.asarray(panel['codes']).astype(str)
    n=len(old_dates)
    assert n>0 and len(dates)>=n
    np.testing.assert_equal(dates[:n],old_dates)
    np.testing.assert_equal(codes,np.asarray(cache['codes']).astype(str))
    assert np.all(dates[1:]>dates[:-1])
    assert set(cache)=={'dates','codes',*FIELDS}
    known=np.asarray(cache['revenue_available_at'][-1]).astype(str)!=''
    available=np.asarray(cache['revenue_available_at'][-1]).astype(str)
    assert np.all(available[known]<=old_dates[-1])
    for key in FIELDS:
        assert np.asarray(cache[key]).shape==(n,len(codes))
    joined={}
    extra=len(dates)-n
    for key in FIELDS:
        last=np.asarray(cache[key])[-1:]
        tail=np.repeat(last,extra,axis=0)
        if key=='revenue_age_days' and extra:
            tail=np.full((extra,len(codes)),np.nan)
            tail[:,known]=(dates[n:].astype('datetime64[D]')[:,None]-
                           available[known].astype('datetime64[D]')[None,:]).astype(float)
        joined[key]=np.concatenate([cache[key],tail],axis=0)
        np.testing.assert_equal(joined[key][:n],cache[key])
    return {**panel,**joined}


def install():
    """Supply only the original frozen cache path to the frozen caller."""
    sys.path.insert(0,str(ROOT/'research_70x'))
    sys.path.insert(0,str(ROOT/'src'))
    import revenue_asof
    original=revenue_asof.inject
    expected=(ROOT/'research_70x/revenue_asof_history.npz').resolve()
    frozen=read(OUT/'FREEZE.json')
    assert sha(expected)==frozen['revenue_cache_sha256']

    def inject(panel,path=None):
        if path is None:
            return original(panel,path)
        assert Path(path).resolve()==expected
        with np.load(path,allow_pickle=False) as cache:
            return extend(panel,dict(cache))
    revenue_asof.inject=inject

