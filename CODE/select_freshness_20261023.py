"""Audit modeled financial clocks without certifying original announcement vintages."""
import numpy as np

LABELS={0:'NO_RECORD',1:'FRESH_CONFIRMED',2:'FRESH_OTHER',3:'FRESH_INCOMPLETE',4:'STALE'}

def lag_rows(values):
    a=np.asarray(values)
    return np.concatenate([np.zeros_like(a[:1]),a[:-1]])

def financial_labels(dates,available,age,current,prior):
    dates=np.asarray(dates).astype('datetime64[D]');available=np.asarray(available).astype(str)
    age,current,prior=[np.asarray(x,float) for x in [age,current,prior]]
    if age.shape!=available.shape or age.shape!=current.shape or age.shape!=prior.shape or age.ndim!=2 or len(age)!=len(dates):raise ValueError('financial axes')
    known=available!=''
    expected=np.full(age.shape,np.nan)
    for j,date in enumerate(dates):
        expected[j,known[j]]=(date-available[j,known[j]].astype('datetime64[D]')).astype(float)
    if np.any(known!=np.isfinite(age)) or np.any(known&((expected<0)|(age!=expected))):raise ValueError('financial clock mismatch/future timestamp')
    fresh=known&(age>=0)&(age<=120)
    complete=np.isfinite(current)&np.isfinite(prior)
    confirmed=fresh&complete&(current>0)&(current>prior)
    return np.select([confirmed,fresh&complete,fresh,known],[1,2,3,4],default=0).astype(np.int8)
