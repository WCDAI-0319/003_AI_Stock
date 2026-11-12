"""Independently reconstruct end and model intra-day holdings from prior units, action factors and ordered fills."""
from pathlib import Path
from collections import defaultdict
import pickle
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112';old=R/'DATA/local/tw-193-validation-and-trade-quality-20261112';cap=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112'
with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z: dates=z['dates'].astype(str);codes=z['codes'].astype(str);actions=z['actions'].copy()
paths={'15_plain':old/'base_OHLC_fractional','none_plain':L/'uncapped_plain_v2'}
for s in 'LMH':paths['15_'+s]=cap/f'base_{s}_1000000_preopen_v2';paths['none_'+s]=L/f'uncapped_{s}_v2'
for s in ['plain','M']:
 for n in (15,30,45,60):paths[f'{s}_slots{n}']=L/f'uncapped_{s}_slots{n}_v2'
rows=[];detail=[]
for name,path in paths.items():
 r=pickle.loads((path/'result.pkl').read_bytes());fills=defaultdict(list);hold=defaultdict(list);orders=defaultdict(list)
 for x in r['fills']:fills[str(x['date'])].append(x)
 for x in r['holdings']:hold[str(x['date'])].append(x)
 for x in r['orders']:orders[str(x['code'])].append(x)
 q=np.zeros(len(codes));peakcount=0;peakdate='';peakqty=None;err=0
 for i,day in enumerate(dates):
  before=int(np.count_nonzero(q>1e-8));q*=actions[i];intraday=int(np.count_nonzero(q>1e-8));snapshot=q.copy()
  for f in fills[day]:
   j=int(f['index']);q[j]+=float(f['quantity'])*(1 if f['side']=='BUY' else -1)
   n=int(np.count_nonzero(q>1e-8))
   if n>intraday:intraday=n;snapshot=q.copy()
  if intraday>peakcount:peakcount=intraday;peakdate=day;peakqty=snapshot.copy()
  by={str(x['code']):float(x['quantity']) for x in hold[day]};expected=np.zeros(len(codes))
  for h in hold[day]:expected[np.flatnonzero(codes==str(h['code']))[0]]=h['quantity']
  delta=float(np.max(np.abs(q-expected)));err=max(err,delta)
  if delta>max(1e-5,float(np.max(np.abs(expected)))*1e-10):raise AssertionError((name,day,delta))
  rows.append(dict(account=name,date=day,prior_holdings=before,intraday_model_peak=intraday,close_holdings=int(np.count_nonzero(q>1e-8))))
 for j in np.flatnonzero(peakqty>1e-8):
  code=codes[j];prior=[x for x in orders[code] if x['date']<=peakdate];b=[x for x in prior if x['side']=='BUY'];s=[x for x in prior if x['side']=='SELL'];last=s[-1] if s else None
  detail.append(dict(account=name,peak_date=peakdate,code=code,model_peak_quantity=peakqty[j],recent_buy_date=b[-1]['date'] if b else '',last_sell_date=last['date'] if last else '',last_sell_status=last['status'] if last else '',last_sell_qty=last['quantity'] if last else None,available_actual_and_pending_entitlement='UNKNOWN'))
 print(name,'intraday_peak',peakcount,peakdate,'maxdiff',err,flush=True)
pd.DataFrame(rows).to_csv(O/'intraday_holdings_daily.csv.gz',index=False,compression={'method':'gzip','mtime':0});pd.DataFrame(detail).to_csv(O/'intraday_peak_detail.csv',index=False)
