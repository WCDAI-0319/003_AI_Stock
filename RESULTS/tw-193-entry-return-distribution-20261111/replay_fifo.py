"""Replay saved research fills with exact historical synthetic unit actions; no strategy rerun."""
import hashlib,json,collections
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
LED=ROOT/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13'
PANEL=ROOT/'DATA/local/c1-data-integrity-repair-20261021/panel.npz'
EXPECTED='81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if sha(PANEL)!=EXPECTED:raise ValueError('historical panel hash mismatch')
 fills=pd.read_csv(LED/'fills.csv.gz',dtype={'code':str}); holdings=pd.read_csv(LED/'holdings.csv.gz',dtype={'code':str})
 if fills.duplicated(['date','ticket_id']).any() or holdings.duplicated(['date','code']).any():raise ValueError('duplicate input identity')
 with np.load(PANEL,allow_pickle=False) as z:dates=z['dates'].astype(str);codes=z['codes'].astype(str);actions=z['actions'].copy()
 ci={x:i for i,x in enumerate(codes)};byday={d:g for d,g in fills.groupby('date',sort=False)};hday={d:g for d,g in holdings.groupby('date',sort=False)}
 lots=[];queues=collections.defaultdict(collections.deque);sells=[];matches=[];errors=[];factors=0
 for di,day in enumerate(dates):
  day=str(day)
  if day>'2025-12-31':break
  for code,q in list(queues.items()):
   if not q:continue
   factor=float(actions[di,ci[code]])
   if not np.isfinite(factor) or factor<=0:raise ValueError('invalid action')
   if abs(factor-1)>1e-12:
    factors+=1
    for l in q:l['remaining']*=factor;l['synthetic_action_days']+=1
  g=byday.get(day)
  if g is not None:
   if (g.event_time.diff().dropna() < -1e-9).any():raise ValueError('fill order is not chronological')
   for r in g.itertuples(index=False):
    n=float(r.quantity);fee=float(r.fee);gross=float(r.notional)
    if abs(gross-n*float(r.price))>max(1e-5,abs(gross)*1e-10):raise ValueError('notional mismatch')
    if r.side=='BUY':
     lot=dict(lot_id=len(lots)+1,code=r.code,entry_date=day,entry_ticket=int(r.ticket_id),entry_qty=n,entry_cost=gross+fee,buy_fee=fee,remaining=n,proceeds=0.,sell_fee=0.,exit_date='',synthetic_action_days=0,matching_unknown=False)
     lots.append(lot);queues[r.code].append(lot)
    elif r.side=='SELL':
     left=n;allocated=0.
     while left>1e-7 and queues[r.code]:
      lot=queues[r.code][0];take=min(left,lot['remaining']);portion=take/n
      lot['proceeds']+=gross*portion-fee*portion;lot['sell_fee']+=fee*portion;lot['remaining']-=take;left-=take;allocated+=take
      matches.append(dict(date=day,code=r.code,ticket_id=int(r.ticket_id),lot_id=lot['lot_id'],quantity=take,gross=gross*portion,fee=fee*portion))
      if lot['remaining']<1e-7:lot['remaining']=0.;lot['exit_date']=day;queues[r.code].popleft()
     if left>1e-6:errors.append({'date':day,'code':r.code,'type':'SELL_EXCEEDS_FIFO','quantity':left})
     sells.append(dict(date=day,code=r.code,ticket_id=int(r.ticket_id),quantity=n,allocated=allocated,unmatched=max(0.,left)))
    else:raise ValueError('unexpected side')
  expected={} if day not in hday else {x.code:float(x.quantity) for x in hday[day].itertuples(index=False)}
  actual={c:sum(l['remaining'] for l in q) for c,q in queues.items() if q}
  for code in set(expected)|set(actual):
   delta=actual.get(code,0.)-expected.get(code,0.)
   if abs(delta)>max(1e-5,abs(expected.get(code,0.))*1e-10):errors.append({'date':day,'code':code,'type':'POSITION_MISMATCH','quantity':delta})
 if errors:
  (OUT/'reconciliation_errors.json').write_text(json.dumps(errors,ensure_ascii=False,indent=2),encoding='utf-8')
  raise ValueError(f'{len(errors)} mismatches; see reconciliation_errors.json')
 final=holdings[holdings.date=='2025-12-31'].set_index('code')
 for l in lots:
  l['entry_year']=int(l['entry_date'][:4]);l['status']='CLOSED' if l['remaining']==0 else 'OPEN'
  l['marked_value']=0. if l['status']=='CLOSED' else l['remaining']*float(final.loc[l['code'],'mark'])
  l['net_return']=(l['proceeds']+l['marked_value'])/l['entry_cost']-1
  l['holding_days']=(pd.Timestamp(l['exit_date'] if l['exit_date'] else '2025-12-31')-pd.Timestamp(l['entry_date'])).days
 df=pd.DataFrame(lots);df.to_csv(OUT/'entry_lots.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
 pd.DataFrame(sells).to_csv(OUT/'sell_allocation.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
 pd.DataFrame(matches).to_csv(OUT/'fifo_matches.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
 closed=df[df.status=='CLOSED'].copy();edges=[-np.inf,0,.1,.3,.5,1,np.inf];labels=['negative','0_10','10_30','30_50','50_100','100_plus'];closed['bucket']=pd.cut(closed.net_return,edges,labels=labels,right=False)
 rows=[]
 for year in range(2017,2026):
  all_=df[df.entry_year==year];c=closed[closed.entry_year==year];row={'year':year,'buy_lots':len(all_),'closed':len(c),'open':len(all_)-len(c),'unmatched_lots':0,'rights_certification_unknown':len(all_),'win_rate':float((c.net_return>0).mean()) if len(c) else None,'median_return':float(c.net_return.median()) if len(c) else None,'mean_return':float(c.net_return.mean()) if len(c) else None,'median_holding_days':float(c.holding_days.median()) if len(c) else None,'mean_holding_days':float(c.holding_days.mean()) if len(c) else None}
  for label in labels:
   n=int((c.bucket==label).sum());row[label+'_count']=n;row[label+'_pct']=n/len(c) if len(c) else None
  rows.append(row)
 pd.DataFrame(rows).to_csv(OUT/'annual_distribution.csv',index=False,lineterminator='\n')
 five=closed[closed.net_return>=.05].copy();five['bucket_start_pct']=np.floor(five.net_return*20+1e-10).astype(int)*5;five_counts=five.groupby(['entry_year','bucket_start_pct']).size().rename('count').reset_index();five_counts['closed_denominator']=five_counts.entry_year.map(closed.groupby('entry_year').size());five_counts['share_of_closed']=five_counts['count']/five_counts.closed_denominator;five_counts.to_csv(OUT/'above_5pct_distribution.csv',index=False,lineterminator='\n')
 a=pd.read_csv(LED/'stock_attribution.csv',dtype={'code':str}).set_index('code').net_pnl
 attributed=df.groupby('code').apply(lambda g:(g.proceeds+g.marked_value-g.entry_cost).sum(),include_groups=False)
 diff=attributed.subtract(a,fill_value=0);maxdiff=float(diff.abs().max())
 check={'fills':len(fills),'buy_lots':len(df),'closed':len(closed),'open':int((df.status=='OPEN').sum()),'unmatched_lot_count':0,'corporate_entitlement_certified_lots':0,'corporate_entitlement_unknown_lots':len(df),'sell_tickets':len(sells),'unmatched_sell_qty':sum(x['unmatched'] for x in sells),'daily_position_mismatches':len(errors),'action_stock_days':factors,'closed_action_affected_lots':int((closed.synthetic_action_days>0).sum()),'max_stock_attribution_abs_diff':maxdiff,'stock_attribution_total_diff':float(diff.sum()),'panel_sha256':sha(PANEL),'fills_sha256':sha(LED/'fills.csv.gz'),'holdings_sha256':sha(LED/'holdings.csv.gz'),'classification':'SYNTHETIC_RETURN_UNITS_NOT_CERTIFIED_ENTITLEMENTS','fees':'35 bps per side as saved fills; no Fubon replacement','open_mark':'last close; no hypothetical exit fee','holding_days':'calendar days'}
 (OUT/'reconciliation.json').write_text(json.dumps(check,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(check,ensure_ascii=False,indent=2));print(pd.DataFrame(rows).to_string(index=False))
if __name__=='__main__':main()
