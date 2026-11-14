"""Map frozen orders to same-date same-venue official aggregate quotes."""
from pathlib import Path
import json,hashlib
import pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local/tw-193-oddlot-evidence-calibration-20261114';s=pd.read_csv(O/'frozen_sample_orders.csv',dtype={'code':str});receipts=json.loads((O/'source_receipts.json').read_text(encoding='utf-8'));lookup={(x['market'],x['date']):x for x in receipts};rows=[]
def num(s):
 try:return float(str(s).replace(',',''))
 except (ValueError,TypeError):return None
for x in s.itertuples(index=False):
 matches=[]
 for market in ('TWSE','TPEX'):
  rec=lookup[(market,x.date)];assert rec['status']=='OK';body=(L/rec['raw_filename']).read_bytes();assert hashlib.sha256(body).hexdigest()==rec['sha256'];a=json.loads(body);table=a.get('tables',[a])[0]
  for row in table['data']:
   if row[0]==x.code:matches.append((market,rec,row))
 assert len(matches)==1,(x.date,x.code,len(matches));market,rec,row=matches[0];intraday=x.venue=='ODD_INTRADAY'
 if intraday and market=='TWSE':volume,trades,first,last,high,low=map(num,[row[2],row[3],row[5],row[6],row[7],row[8]])
 elif intraday:volume,trades,first,last,high,low=map(num,[row[7],row[9],row[4],row[2],row[5],row[6]])
 else:volume,trades,last=map(num,[row[2],row[3],row[5]]);first=high=low=last
 observed=None if not volume or high is None or low is None else (low<=x.limit_price if x.side=='BUY' else high>=x.limit_price)
 rows.append(dict(date=x.date,signal_date=x.signal_date,ticket_id=x.ticket_id,code=x.code,side=x.side,venue=x.venue,model_quantity=x.quantity,model_limit=x.limit_price,model_status=x.status,market=market,market_volume_shares=volume,market_trades=trades,market_first_price=first,market_last_or_auction=last,market_high=high,market_low=low,observed_price_at_or_better=observed,model_qty_over_observed_volume=x.quantity/volume if volume else None,source_url=rec['url'],source_sha256=rec['sha256'],queue_and_counterfactual='UNKNOWN',unit_mapping='SYNTHETIC_TO_ACTUAL_UNKNOWN'))
d=pd.DataFrame(rows);d.to_csv(O/'sample_official_evidence.csv',index=False,lineterminator='\n');print('orders',len(d),'unique match',len(d),'market volume>0',(d.market_volume_shares>0).sum(),'observed compatible',d.observed_price_at_or_better.sum());print(d[['date','code','side','venue','model_limit','model_status','market_last_or_auction','market_low','market_high','market_volume_shares','observed_price_at_or_better']].to_string(index=False))
