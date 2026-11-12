from pathlib import Path
import pandas as pd,numpy as np,pickle
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112';old=R/'DATA/local/tw-193-validation-and-trade-quality-20261112';cap=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112'
paths={'15_plain':old/'base_OHLC_fractional','none_plain':L/'uncapped_plain_v2'}
for s in 'LMH':paths['15_'+s]=cap/f'base_{s}_1000000_preopen_v2';paths['none_'+s]=L/f'uncapped_{s}_v2'
for s in ['plain','M']:
 for n in [15,30,45,60]:paths[f'{s}_slots{n}']=L/f'uncapped_{s}_slots{n}_v2'
d=pd.read_csv(O/'peak_holdings.csv',dtype={'code':str});out=[]
for name,path in paths.items():
 if name not in set(d.account):continue
 r=pickle.loads((path/'result.pkl').read_bytes());orders=pd.DataFrame(r['orders']);x=d[d.account.eq(name)].copy();day=x.peak_date.iloc[0];orders=orders[orders.date<=day];snapfile=(L/'baseline15_trace'/'preopen_state.csv.gz') if name=='15_plain' else (path/'preopen_state.csv.gz');targets={};streaks={}
 if snapfile.exists():
  snap=pd.read_csv(snapfile,dtype={'code':str});targets=snap[snap.date.eq(day)].set_index('code').target_weight.to_dict();axis={str(v):i for i,v in enumerate(r['dates'])};sub=snap[(snap.date<=day)&(snap.prior_units>1e-8)&(snap.target_weight<=1e-12)]
  for code,group in sub.groupby('code'):
   ix=sorted(axis[str(v)] for v in group.date);end=axis[day]
   if ix[-1]==end:
    start=end
    for i in reversed(ix[:-1]):
     if i!=start-1:break
     start=i
    streaks[code]=end-start+1
 for _,h in x.iterrows():
  k=orders[orders.code.astype(str)==h.code];buy=k[k.side.eq('BUY')&k.status.isin(['FILLED','PARTIAL'])];sell=k[k.side.eq('SELL')];last=sell.iloc[-1] if len(sell) else None
  status=str(last.status) if last is not None else 'NO_OBSERVED_SELL_ORDER';reason='FRACTIONAL_SYNTHETIC_RESIDUE' if h.quantity<1 else 'ODD_UNFILLED_PROXY' if status=='ODD_VOLUME_UNKNOWN' else 'LIMIT_NOT_FILLED_OR_UNKNOWN' if status in ['UNFILLED','LIMIT_NOT_TOUCHED'] else 'LOW_VOLUME_PROXY' if 'VOLUME' in status else 'UNKNOWN_NEEDS_TARGET_AND_ENTITLEMENT'
  bd=str(buy.date.iloc[-1]) if len(buy) else '';out.append(dict(account=name,date=day,code=h.code,quantity=h.quantity,value=h.value,nav_weight=h.weight,mark=h.mark,under_one_share=h.quantity<1,below_0_1pct_nav=h.weight<.001,last_buy=bd,last_sell_date=str(last.date) if last is not None else '',last_sell_status=status,days_since_last_buy=(pd.Timestamp(day)-pd.Timestamp(bd)).days if bd else None,diagnostic_class=reason,target_weight=targets.get(h.code,'UNKNOWN'),zero_target_held_trading_days=streaks.get(h.code,0) if h.code in targets else 'UNKNOWN',sellable_shares='UNKNOWN',pending_entitlement='UNKNOWN'))
pd.DataFrame(out).to_csv(O/'peak_residual_diagnostics.csv',index=False)
