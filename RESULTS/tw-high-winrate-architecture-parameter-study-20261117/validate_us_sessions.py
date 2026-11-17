from pathlib import Path
from datetime import datetime
import json,numpy as np,pandas as pd
from bisect import bisect_right
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
series={};excluded={}
for symbol in ['SOX','COMP']:
 payload=json.loads((R/'DATA/local/preopen-us-risk-research-20261110'/f'{symbol}.json').read_bytes());rows=[];clean=[];bad=[]
 for row in payload['data']['tradesTable']['rows']:
  day=datetime.strptime(row['date'],'%m/%d/%Y').date().isoformat()
  if day>'2025-12-31':continue
  item=(day,float(row['close'].replace(',','').lstrip('$')));rows.append(item)
  if all(float(row[k].replace(',','').lstrip('$'))>0 for k in ['open','high','low']):clean.append(item)
  else:bad.append(day)
 def returns(z):
  z=sorted(z);return {b[0]:b[1]/a[1]-1 for a,b in zip(z,z[1:])}
 series[symbol]=(returns(rows),returns(clean));excluded[symbol]=sorted(bad)
with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:tw=z['dates'].astype(str)
def flags(clean,h,q):
 sox=series['SOX'][clean];comp=series['COMP'][clean];sessions=sorted(set(sox)&set(comp));sx=np.array([sox[d] for d in sessions]);co=np.array([comp[d] for d in sessions]);rate=np.full(len(sessions),np.nan)
 for j in range(h-1,len(sessions)):rate[j]=((np.prod(1+sx[j-h+1:j+1])-1)+(np.prod(1+co[j-h+1:j+1])-1))/2
 out={};previous=None
 for day in tw:
  j=bisect_right(sessions,str(day))-1
  while j>=0 and sessions[j]>=str(day):j-=1
  if j<0 or sessions[j]==previous:out[str(day)]=False;continue
  previous=sessions[j];end=j if sessions[j]<='2021-12-31' else bisect_right(sessions,'2021-12-31');past=rate[max(0,end-252):end];past=past[np.isfinite(past)]
  out[str(day)]=bool(len(past)>=60 and np.isfinite(rate[j]) and rate[j]<=np.quantile(past,q))
 return out
checks=[]
for h in [1,3,4,5]:
 for q in [.2,.3,.4,.5,.6]:
  a=flags(0,h,q);b=flags(1,h,q);diff=[d for d in a if a[d]!=b[d]]
  checks.append(dict(horizon=h,quantile=q,changed_alert_days=diff))
# A source correction without a changed policy mask is an exact logical equivalence.
result=dict(excluded_zero_OHLC_placeholders=excluded,training_and_outer_clock_end='2025-12-31',comparisons=checks,all_flags_equal=all(not r['changed_alert_days'] for r in checks),actual_fill='UNKNOWN')
(O/'US_SESSION_VALIDATION.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
print('VALID US SESSION COMPARISON',result['all_flags_equal'],[(x['horizon'],x['quantile'],x['changed_alert_days']) for x in checks if x['changed_alert_days']])
