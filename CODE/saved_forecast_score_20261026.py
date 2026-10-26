"""Prequential historical scoring of existing predictions; no fitting or strategy."""
import numpy as np
import pandas as pd


def score_months(prediction,labels,months):
    p,y,m=np.asarray(prediction,float),np.asarray(labels,float),np.asarray(months,str)
    if p.ndim!=1 or p.shape!=y.shape or p.shape!=m.shape or not np.isfinite(p).all() or not np.isfinite(y).all():
        raise ValueError('Aligned finite saved forecasts/known labels required')
    zero=float(y@y);error=float((y-p)@(y-p));ics=[];monthly=[]
    for month in sorted(set(m)):
        take=m==month;pp,yy=p[take],y[take];ic=None
        if len(pp)>=3:
            pr=pd.Series(pp).rank(method='average').to_numpy();yr=pd.Series(yy).rank(method='average').to_numpy()
            if np.std(pr)>0 and np.std(yr)>0:ic=float(np.corrcoef(pr,yr)[0,1]);ics.append(ic)
        monthly.append(dict(formation_month=month,rows=int(take.sum()),ic=ic,squared_error=float(((yy-pp)**2).sum()),zero_squared_error=float((yy**2).sum())))
    r2=1-error/zero if zero>0 else None;mean=float(np.mean(ics)) if ics else None
    return dict(rows=len(y),months=len(monthly),months_with_ic=len(ics),r2_zero=r2,mean_monthly_ic=mean,
                diagnostic_support=bool(r2 is not None and mean is not None and r2>0 and mean>0),
                monthly=monthly,limits='Saved causal historical forecasts, not newOOS. PooledR2 vszeroETFrelative-log forecast and equalmonth meanrankIC; neither is significance, calibration certificate or executable profit.')
