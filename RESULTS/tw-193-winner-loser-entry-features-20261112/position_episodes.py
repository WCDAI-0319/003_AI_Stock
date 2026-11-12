"""Rebuild position episodes from saved events; preserve every fractional residual."""
import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13';P=R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz';EXPECTED='81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if sha(P)!=EXPECTED:raise ValueError('panel mismatch')
 with np.load(P,allow_pickle=False) as z:dates=z['dates'].astype(str);codes=z['codes'].astype(str);actions=z['actions'].copy()
 ci={c:i for i,c in enumerate(codes)};f=pd.read_csv(L/'fills.csv.gz',dtype={'code':str});h=pd.read_csv(L/'holdings.csv.gz',dtype={'code':str});days={day:g for day,g in f.groupby('date',sort=False)};marks={day:g for day,g in h.groupby('date',sort=False)};active={};episodes=[];buy_map=[];last_end={};maxdiff=0.
 for day_i,day0 in enumerate(dates):
  day=str(day0)
  for code,e in active.items():
   factor=float(actions[day_i,ci[code]])
   if not np.isfinite(factor) or factor<=0:raise ValueError('invalid action')
   if abs(factor-1)>1e-12:e['quantity']*=factor;e['action_days']+=1
  if day in days:
   g=days[day]
   if (g.event_time.diff().dropna()<-1e-9).any():raise ValueError('event sequence')
   for r in g.itertuples(index=False):
    if r.side=='BUY':
     if r.code not in active:
      e={'episode_id':len(episodes)+1,'code':r.code,'start_date':day,'end_date':'','quantity':0.,'buy_cost':0.,'sell_proceeds':0.,'buy_tickets':0,'sell_tickets':0,'action_days':0,'same_day_reentry':last_end.get(r.code)==day};episodes.append(e);active[r.code]=e
     e=active[r.code];e['quantity']+=float(r.quantity);e['buy_cost']+=float(r.notional)+float(r.fee);e['buy_tickets']+=1
     buy_map.append({'episode_id':e['episode_id'],'code':r.code,'signal_date':r.signal_date,'date':day,'ticket_id':int(r.ticket_id),'quantity':float(r.quantity),'notional':float(r.notional)})
    elif r.side=='SELL':
     if r.code not in active:raise ValueError('sell without position')
     e=active[r.code];e['quantity']-=float(r.quantity);e['sell_proceeds']+=float(r.notional)-float(r.fee);e['sell_tickets']+=1
     if e['quantity']< -1e-6:raise ValueError('negative position')
     if e['quantity']<=1e-10:e['quantity']=0.;e['end_date']=day;last_end[r.code]=day;del active[r.code]
    else:raise ValueError('side')
  expected={} if day not in marks else {r.code:float(r.quantity) for r in marks[day].itertuples(index=False)}
  for code in set(expected)|set(active):
   diff=abs(expected.get(code,0.)-(active[code]['quantity'] if code in active else 0.));maxdiff=max(maxdiff,diff)
   if diff>max(1e-5,abs(expected.get(code,0.))*1e-10):raise ValueError('position mismatch '+day+' '+code)
 final=h[h.date=='2025-12-31'].set_index('code')
 for e in episodes:
  e['status']='OPEN' if e['quantity']>1e-10 else 'CLOSED';e['end_mark_value']=e['quantity']*float(final.loc[e['code'],'mark']) if e['status']=='OPEN' else 0.;e['model_return']=(e['sell_proceeds']+e['end_mark_value'])/e['buy_cost']-1;e['calendar_days']=(pd.Timestamp(e['end_date'] or '2025-12-31')-pd.Timestamp(e['start_date'])).days
 d=pd.DataFrame(episodes);m=pd.DataFrame(buy_map);d.to_csv(O/'position_episodes.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});m.to_csv(O/'episode_buy_tickets.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});groups=m.groupby(['signal_date','code']).episode_id.nunique();a=pd.read_csv(L/'stock_attribution.csv',dtype={'code':str}).set_index('code').net_pnl;v=(d.sell_proceeds+d.end_mark_value-d.buy_cost).groupby(d.code).sum().subtract(a,fill_value=0)
 result={'episodes':len(d),'closed_episodes':int((d.status=='CLOSED').sum()),'open_episodes':int((d.status=='OPEN').sum()),'same_day_exit_and_reentry':int(d.same_day_reentry.sum()),'buy_signal_code_pairs_in_multiple_episodes':int((groups>1).sum()),'buy_tickets':len(m),'max_daily_units_abs_diff':maxdiff,'max_stock_pnl_abs_diff':float(v.abs().max()),'fractional_residues':'kept, never deemed closed merely because below one unit','source_actions':'synthetic model unit factors, not certified actual rights'}
 (O/'episode_reconciliation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
