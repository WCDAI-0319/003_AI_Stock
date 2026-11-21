"""Alternative calibration on names actually in the native point-in-time core."""
import numpy as np
import pandas as pd

from replacement import HORIZON


def estimate(panel, f, etf, weights, broad):
    score,_,risk,_=broad
    dates=panel["dates"].astype(str)
    n=len(dates)
    index=f["index"][:n]
    closed=panel["close"]
    volume=panel["volume"]
    eligible=np.asarray(panel["eligible"],bool) & (weights>1e-12)
    eligible[:,etf]=False
    valid=(np.isfinite(closed)&(closed>0)&np.isfinite(volume)&(volume>0)
           &np.isfinite(index)&(index>0))
    index=np.where(valid,index,np.nan)
    with np.errstate(invalid="ignore",divide="ignore"):
        move=index[HORIZON:]/index[:-HORIZON]-1.
        excess=np.clip(move-move[:,etf,None],-.35,.35)
    score_bin=np.searchsorted([-.08,-.02,.02,.08],score)
    weight_bin=np.searchsorted([.12,.22],weights)
    macro=f["r20"][:n,etf]
    context=(macro>=0).astype(int)
    coarse=score_bin+5*context[:,None]
    group=3*coarse+weight_bin
    totals=np.zeros(30)
    counts=np.zeros(30,dtype=int)
    days=np.zeros(30,dtype=int)
    prediction=np.full(score.shape,np.nan)
    source_rows=[]
    matured=0
    for j,date in enumerate(dates):
        if j>=HORIZON and date<="2021-12-31":
            at=j-HORIZON
            mask=eligible[at]&np.isfinite(score[at])&np.isfinite(excess[at])&np.isfinite(macro[at])
            tags=group[at,mask]
            bucket=np.bincount(tags,minlength=30)
            days+=bucket>0
            counts+=bucket
            totals+=np.bincount(tags,weights=excess[at,mask],minlength=30)
            matured+=bool(tags.size)
        parent_n=counts.reshape(10,3).sum(axis=1)
        grand=np.divide(totals.reshape(10,3).sum(axis=1),parent_n,
                        out=np.full(10,np.nan),where=parent_n>=60)
        smoothed=(totals+40*np.repeat(grand,3))/(counts+40)
        usable=(counts>=60)&(days>=20)
        known=np.where(usable,smoothed,np.nan)
        if matured>=120 and np.isfinite(macro[j]):
            prediction[j]=np.where(np.isfinite(score[j]),known[group[j]],np.nan)
        source_rows.append(dict(date=date,matured_signal_days=matured,usable_buckets=int(usable.sum()),
                                matched_rows=int(counts.sum())))
    return score,prediction,risk,pd.DataFrame(source_rows)
