from pathlib import Path
import json,hashlib,pickle,pandas as pd
from odd_market import OddMarket,decide
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-oddlot-market-fill-integration-20261115';OLD=R/'DATA/local/tw-193-oddlot-evidence-calibration-20261114';prior=R/'RESULTS/tw-193-oddlot-evidence-calibration-20261114'
receipts=json.loads((O/'market_source_receipts.json').read_text(encoding='utf-8'));names={r['file'] for r in receipts}
for x in json.loads((prior/'source_receipts.json').read_text(encoding='utf-8')):
 p=OLD/x['raw_filename'];assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'];q=L/p.name
 if not q.exists():q.write_bytes(p.read_bytes())
 if q.name not in names:receipts.append(dict(market=x['market'],date=x['date'].replace('-',''),file=q.name,sha256=x['sha256'],status='OK',rows=x['rows'],url=x['url'],retrieved_utc=x['retrieved_utc'],reused=True));names.add(q.name)
(O/'market_source_receipts.json').write_text(json.dumps(receipts,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
market=OddMarket(L);orders=[]
paths=[R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_plain_slots15_v2',OLD/'corrected_001_slots15_v2',L/'corrected_011_slots15_v2',L/'corrected_101_slots15_v2']
for p in paths:
 a=pd.read_csv(p/'orders.csv.gz',dtype={'code':str});a=a[a.venue.str.startswith('ODD')].copy()
 for x in a.itertuples(index=False):
  q=market.quote(x.date,x.code,x.venue);v=decide(q,x.side,x.limit_price,x.quantity,'ASSUME_SYNTHETIC_EQUAL_SHARE');orders.append(dict(account=p.name,date=x.date,code=x.code,ticket_id=x.ticket_id,venue=x.venue,side=x.side,model_status=x.status,quantity=x.quantity,intent_notional=x.quantity*x.limit_price,quote_status=q['status'],decision=v['status'],proxy_quantity=v['proxy_quantity'],actual_fill='UNKNOWN',year=x.date[:4]))
d=pd.DataFrame(orders);d.to_csv(O/'intent_market_coverage.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});d['stock_day']=d.date+'|'+d.code;g=d.groupby(['account','year','quote_status']).agg(intents=('code','size'),stock_days=('stock_day','nunique'),intent_notional=('intent_notional','sum')).reset_index();g.to_csv(O/'coverage_year.csv',index=False,lineterminator='\n')
s=pd.read_csv(prior/'frozen_sample_orders.csv',dtype={'code':str});ss=[]
for x in s.itertuples():
 q=market.quote(x.date,x.code,x.venue);v=decide(q,x.side,x.limit_price,x.quantity,'ASSUME_SYNTHETIC_EQUAL_SHARE');ss.append(dict(date=x.date,code=x.code,side=x.side,venue=x.venue,quantity=x.quantity,limit=x.limit_price,model_status=x.status,quote_status=q['status'],**v))
pd.DataFrame(ss).to_csv(O/'sample_adapter_decisions.csv',index=False,lineterminator='\n')
old=R/'RESULTS/tw-193-fill-gap-factor-attribution-20261114';f=pd.read_csv(old/'factor_accounts.csv',dtype={'case':str});f['old_multiple']=f.multiple;f['old_result_status']=f.slippage.map({0:'UNAFFECTED_BY_10BPS_CLOCK_BUG',1:'WITHDRAWN_BAD_EVENT_CLOCK'})
for p in [prior/'corrected_account_metrics.csv',O/'corrected_account_metrics.csv']:
 a=pd.read_csv(p,dtype={'case':str})
 for x in a.to_dict('records'):
  for k,v in x.items():
   if k in f.columns and k!='case':f.loc[f.case==x['case'],k]=v
annual=[];hashes={}
for k in f.case:
 if k in ('001','111'):p=OLD/f'corrected_{k}_slots15_v2'
 elif k in ('011','101'):p=L/f'corrected_{k}_slots15_v2'
 else:p=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112'/('subshare_plain_slots15_v2' if k=='000' else 'subshare_M_slots15_v2') if k in ('000','111') else R/'DATA/local/tw-193-fill-gap-factor-attribution-20261114'/f'factor_{k}_slots15_v2'
 raw=(p/'result.pkl').read_bytes();r=pickle.loads(raw);hashes[k]=hashlib.sha256(raw).hexdigest();f.loc[f.case==k,'turnover']=sum(r['turnover']);f.loc[f.case==k,'end_cash']=r['cash'][-1];f.loc[f.case==k,'unfilled']=sum(x['status']!='FILLED' for x in r['orders'])
 daily=pd.read_csv(p/'daily_account.csv')
 for year,v in r['metrics']['annual_returns'].items():
  g=daily[daily.date.str.startswith(str(year))];annual.append({'case':k,'year':year,'annual_return':v,'mean_cash':float((g.cash/g.nav).mean()),'fees':float(g.fees.sum()),'end_nav':float(g.nav.iloc[-1]),'mean_preopen_buying_power':float(g.confirmed_buying_power_preopen.mean())})
pd.DataFrame(annual).to_csv(O/'valid_factor_annual.csv',index=False,lineterminator='\n');(O/'account_hashes.json').write_text(json.dumps(hashes,indent=2)+'\n',encoding='utf-8',newline='\n')
f.to_csv(O/'valid_factor_accounts.csv',index=False,lineterminator='\n')
print('cached',len(receipts));print(d.groupby(['account','quote_status']).agg(intents=('code','size'),notional=('intent_notional','sum')).to_string());print(f[['case','old_multiple','multiple','cagr','mdd']].to_string(index=False))
