"""Daily code-deduplicated order and holdings evidence from saved account ledgers."""
from pathlib import Path
import pickle
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112'
old=R/'DATA/local/tw-193-validation-and-trade-quality-20261112';cap=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112'
paths={'15_plain':old/'base_OHLC_fractional/result.pkl','none_plain':L/'uncapped_plain_v2/result.pkl'}
for scenario in 'LMH':
 paths['15_'+scenario]=cap/f'base_{scenario}_1000000_preopen_v2/result.pkl';paths['none_'+scenario]=L/f'uncapped_{scenario}_v2/result.pkl'
rows=[];daily=[];annual=[];peak=[]
for name,path in paths.items():
 r=pickle.loads(path.read_bytes());days=pd.DataFrame({'date':r['dates'],'holdings':r['count'],'nav':r['nav'],'tickets':r['order_count'],'fills':r['fill_count']})
 orders=pd.DataFrame(r['orders']);fills=pd.DataFrame(r['fills']);held=pd.DataFrame(r['holdings'])
 for title,df in [('ordered_codes',orders),('filled_codes',fills)]:
  vals=df.groupby('date').code.nunique();days[title]=days.date.map(vals).fillna(0).astype(int)
 days['prior_holdings']=days.holdings.shift(1,fill_value=0);days['year']=days.date.str[:4];days['account']=name
 m=r['metrics'];rows.append(dict(account=name,multiple=m['asset_multiple'],cagr=m['cagr'],mdd=m['max_drawdown'],max_holdings=int(days.holdings.max()),max_tickets=int(days.tickets.max()),max_ordered_codes=int(days.ordered_codes.max()),pct_days_over15_codes=(days.ordered_codes>15).mean(),peak_holdings_date=days.loc[days.holdings.idxmax(),'date']))
 for yr,g in days.groupby('year'):
  row={'account':name,'year':yr,'trading_days':len(g),'annual_return':m['annual_returns'][yr]}
  for col in ('prior_holdings','holdings','ordered_codes','filled_codes','tickets','fills'):
   for q in (0.5,0.9,0.95,0.99):row[f'{col}_p{int(q*100)}']=g[col].quantile(q)
   row[col+'_max']=g[col].max();row[col+'_mean']=g[col].mean()
  row['ordered_codes_over15_days']=int((g.ordered_codes>15).sum());annual.append(row)
 day=days.loc[days.holdings.idxmax(),'date'];subset=held[held.date.eq(day)].copy();subset['account']=name;subset['peak_date']=day;peak.append(subset)
 daily.append(days)
pd.DataFrame(rows).to_csv(O/'paired_summary.csv',index=False);pd.concat(daily).to_csv(O/'daily_distribution.csv.gz',index=False,compression={'method':'gzip','mtime':0});pd.DataFrame(annual).to_csv(O/'yearly_distribution.csv',index=False);pd.concat(peak).to_csv(O/'peak_holdings.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False));print('yearly percentile, none_plain');print(pd.DataFrame(annual).query("account=='none_plain'")[['year','holdings_p50','holdings_p95','holdings_max','ordered_codes_p95','ordered_codes_max']].to_string(index=False))
