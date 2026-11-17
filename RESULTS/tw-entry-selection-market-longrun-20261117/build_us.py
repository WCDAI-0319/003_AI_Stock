from pathlib import Path
from datetime import datetime,time
from zoneinfo import ZoneInfo
import json,hashlib
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name;dates=np.load(L/'dates.npy');ny=ZoneInfo('America/New_York');tw=ZoneInfo('Asia/Taipei');series={};receipts=[]
for symbol in ['SOX','COMP']:
 p=R/'DATA/local/preopen-us-risk-research-20261110'/f'{symbol}.json';d=json.loads(p.read_bytes());rows=[];bad=[]
 for r in d['data']['tradesTable']['rows']:
  day=datetime.strptime(r['date'],'%m/%d/%Y').date().isoformat()
  if day>'2025-12-31':continue
  if not all(float(r[k].replace(',','').lstrip('$'))>0 for k in ['open','high','low']):bad.append(day);continue
  rows.append((day,float(r['close'].replace(',','').lstrip('$'))))
 rows.sort();series[symbol]={b[0]:b[1]/a[1]-1 for a,b in zip(rows,rows[1:])};receipts.append(dict(symbol=symbol,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),excluded_zero_OHLC=bad,first_publication='UNKNOWN_PROXY'))
sessions=sorted(set(series['SOX'])&set(series['COMP']));positions={x:i for i,x in enumerate(sessions)};clock=[];features={k:np.full(len(dates),np.nan) for k in ['us_abs1','us_abs3','us_relative1','us_relative3']};j=-1;previous=-1
for t in range(len(dates)-1):
 decision=str(dates[t+1]);cutoff=datetime.combine(datetime.fromisoformat(decision).date(),time(8,25),tw)
 while j+1<len(sessions) and sessions[j+1]<decision:j+=1
 row=dict(signal_date=str(dates[t]),decision_date=decision,cutoff=cutoff.isoformat(),status='NO_NEW_SESSION',session=sessions[j] if j>=0 else None)
 if j>=0 and j!=previous:
  closed=datetime.combine(datetime.fromisoformat(sessions[j]).date(),time(16),ny).astimezone(tw);assert closed<cutoff;row.update(status='NEW_CLOSED_PROXY',us_closed=closed.isoformat())
  for h in [1,3]:
   if j>=h-1:
    a=np.prod([1+series['SOX'][x] for x in sessions[j-h+1:j+1]])-1;b=np.prod([1+series['COMP'][x] for x in sessions[j-h+1:j+1]])-1;features['us_abs'+str(h)][t]=(a+b)/2;features['us_relative'+str(h)][t]=a-b
 previous=j;clock.append(row)
for k,x in features.items():np.save(L/(k+'.npy'),x.astype('float32'))
pd.DataFrame(clock).to_csv(O/'US_INFORMATION_CLOCK.csv',index=False,lineterminator='\n');(O/'US_SOURCE_IDENTITY.json').write_text(json.dumps(receipts,indent=2)+'\n',encoding='utf-8',newline='\n');print('US FEATURE CLOCK COMPLETE',len(clock))
