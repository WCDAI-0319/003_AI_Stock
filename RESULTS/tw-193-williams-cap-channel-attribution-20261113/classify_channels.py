"""Classify submitted/fill tickets and capped intents by known prior holding and signal."""
from pathlib import Path
import sys,pickle
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-williams-cap-channel-attribution-20261113';P=R/'DATA/local/tw-193-williams-entry-risk-cap-gate-20261113';B=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112';sys.path.insert(0,str(R/'CODE'));import target_research_20261026 as tr
exp=tr.Experiment();panel,raw,cal,off,full,features,long,ids=tr.context(exp,'original_A_strong_recycle','historical');dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);axis={v:i for i,v in enumerate(codes)};di={v:i for i,v in enumerate(dates)};etf=axis['0050'];assert dates[-1]=='2025-12-31';labels={}
def label(day,code):
 if code=='0050':return 'ETF'
 if day not in labels:labels[day]=tr.classify(features,off+di[day]-1,etf)[1]
 return str(labels[day][axis[code]])
paths={'baseline':B/'subshare_plain_slots15_v2'}
for risk in ('0500','1500'):
 paths['both_'+risk]=P/f'williams_r{risk}_g0_plain_slots15_v3'
 for ch in ('stock_only','etf_only'):paths[ch+'_'+risk]=L/f'williams_r{risk}_{ch}_plain_slots15_v3'
orders_out=[];caps_out=[];full_rows=[]
for name,path in paths.items():
 r=pickle.loads((path/'result.pkl').read_bytes());o=pd.DataFrame(r['orders']);f=pd.DataFrame(r['fills']);sfile=path/'sizing_targets.csv.gz'
 if sfile.exists():s=pd.read_csv(sfile,dtype={'code':str})[['date','code','qty','original_weight']].rename(columns={'original_weight':'target_weight'})
 else:s=pd.read_csv(path/'preopen_state.csv.gz',dtype={'code':str})[['date','code','prior_units','target_weight']].rename(columns={'prior_units':'qty'})
 snap={(z.date,z.code):(float(z.qty),float(z.target_weight)) for z in s.itertuples(index=False)};risk={str(x['date']):x for x in r['risk']};episodes=pd.read_csv(L/'independent_episodes'/name/'position_episodes.csv.gz',dtype={'code':str});epby={k:g for k,g in episodes.groupby('code')}
 def attrs(day,code):
  qty,weight=snap.get((day,code),(0.,0.));lab=label(day,code);rec=float(risk[day].get('strong_recycled_exposure',0))>1e-12 and lab=='STRONG' and weight>1e-12;g=epby.get(code);start=''
  if g is not None:
   match=g[(g.start_date<=day)&(g.end_date.fillna('9999-12-31')>=day)]
   if len(match):start=str(match.iloc[0].start_date)
  return ('0050' if code=='0050' else ('add' if qty>1e-10 else 'first')),lab,rec,start
 buy=o[o.side.eq('BUY')].copy();fb=f[f.side.eq('BUY')].copy();assert not buy.duplicated(['date','ticket_id']).any();assert not fb.duplicated(['date','ticket_id']).any();buy=buy.merge(fb[['date','ticket_id','quantity','notional','fee']].rename(columns={'quantity':'filled_qty','notional':'fill_notional','fee':'fill_fee'}),on=['date','ticket_id'],how='left').fillna({'filled_qty':0.,'fill_notional':0.,'fill_fee':0.})
 for x in buy.itertuples(index=False):
  kind,lab,rec,start=attrs(x.date,x.code);orders_out.append(dict(account=name,date=x.date,year=x.date[:4],code=x.code,phase=kind,strength=lab,strong_recycle=rec,episode_start=start,ticket_id=x.ticket_id,submitted_qty=x.quantity,filled_qty=x.filled_qty,unfilled_qty=x.quantity-x.filled_qty,fill_notional=x.fill_notional,fee=x.fill_fee))
 afile=path/'entry_cap_diagnostics.csv.gz'
 if afile.exists():
  try:a=pd.read_csv(afile,dtype={'code':str})
  except pd.errors.EmptyDataError:a=pd.DataFrame()
  for x in a.itertuples(index=False):
   kind,lab,rec,start=attrs(x.date,x.code);caps_out.append(dict(account=name,date=x.date,year=x.date[:4],code=x.code,phase=kind,strength=lab,strong_recycle=rec,episode_start=start,wanted_qty=x.wanted_qty,allowed_qty=x.allowed_qty,cut_qty=x.cut_qty,cut_mark_value=x.cut_qty*x.mark))
 print(name,'done',flush=True)
o=pd.DataFrame(orders_out);a=pd.DataFrame(caps_out);keys=['account','year','code','phase','strength','strong_recycle','episode_start'];o.groupby(keys,dropna=False).agg(tickets=('ticket_id','count'),submitted_qty=('submitted_qty','sum'),filled_qty=('filled_qty','sum'),unfilled_qty=('unfilled_qty','sum'),fill_notional=('fill_notional','sum'),fee=('fee','sum')).reset_index().to_csv(O/'execution_channels.csv',index=False);a.groupby(keys,dropna=False).agg(intents=('wanted_qty','count'),wanted_qty=('wanted_qty','sum'),allowed_qty=('allowed_qty','sum'),cut_qty=('cut_qty','sum'),cut_mark_value=('cut_mark_value','sum')).reset_index().to_csv(O/'cap_channels.csv',index=False)
