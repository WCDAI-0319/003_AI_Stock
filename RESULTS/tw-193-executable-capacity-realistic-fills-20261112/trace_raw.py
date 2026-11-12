"""Trace five ex-post volume outliers to immutable supplied raw annual CSVs."""
from pathlib import Path
import hashlib,json,zipfile
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-validation-and-trade-quality-20261112/base_OHLC_fractional';MAN=R/'DATA/ORIGINAL_SOURCE_MANIFEST.json'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 old=R/'RESULTS/tw-193-validation-and-trade-quality-20261112/capacity_stock_days.csv.gz';cap=pd.read_csv(old,dtype={'code':str});cap=cap[(cap.account=='base')&(cap.turnover_share_of_daily_volume>1)].copy();assert len(cap)==5
 raw={};manifest=json.loads(MAN.read_bytes())
 for year in sorted(set(cap.date.str[:4])):
  p=R.parent.parent/'Initial_Files'/('yearly_'+year+'.zip');expected=next(x['sha256'] for x in manifest if x['path'].endswith('yearly_'+year+'.zip'));assert sha(p)==expected
  with zipfile.ZipFile(p) as z:
   with z.open('yearly_'+year+'.csv') as h:d=pd.read_csv(h,dtype={'code':str,'date':str})
  for row in cap[cap.date.str[:4].eq(year)].itertuples():
   found=d[(d.date==row.date.replace('-',''))&(d.code==row.code)];assert len(found)==1;raw[(row.date,row.code)]=(found.iloc[0],expected)
 with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:panel={k:z[k].copy() for k in ['dates','codes','volume','open','high','low','close','actions']}
 dates=list(panel['dates'].astype(str));codes=list(panel['codes'].astype(str));fills=pd.read_csv(L/'fills.csv.gz',dtype={'code':str});rows=[]
 for x in cap.itertuples():
  a,h=raw[(x.date,x.code)];t=dates.index(x.date);j=codes.index(x.code);ff=fills[(fills.date==x.date)&(fills.code==x.code)];rr={'date':x.date,'code':x.code,'name':a['name'],'zip_sha256':h,'raw_volume':float(a.volume),'panel_volume':float(panel['volume'][t,j]),'raw_open':float(a.open),'raw_high':float(a.high),'raw_low':float(a.low),'raw_close':float(a.close),'action_factor_today':float(panel['actions'][t,j]),'model_filled_qty':ff.quantity.sum(),'model_buy_qty':ff.loc[ff.side=='BUY','quantity'].sum(),'model_sell_qty':ff.loc[ff.side=='SELL','quantity'].sum(),'board_qty':ff.loc[ff.venue=='BOARD','quantity'].sum(),'odd_qty':ff.loc[ff.venue!='BOARD','quantity'].sum(),'model_notional':ff.notional.sum(),'ratio':ff.quantity.sum()/float(a.volume),'volume_equal':float(a.volume)==float(panel['volume'][t,j]),'price_equal':all(abs(float(a[k])-float(panel[k][t,j]))<1e-8 for k in ['open','high','low','close']),'quantity_times_price_max_error':float((ff.quantity*ff.price-ff.notional).abs().max()),'provenance':'supplied annual CSV; exchange product coverage and initial acquisition metadata UNKNOWN','unit':'CSV header volume; nominal price per share inferred; official direct per-date response not independently read','real_share_mapping':'UNKNOWN: prior synthetic actions alter research units'};rows.append(rr)
 pd.DataFrame(rows).to_csv(O/'five_case_raw_trace.csv',index=False,lineterminator='\n');print(pd.DataFrame(rows)[['date','code','raw_volume','model_filled_qty','ratio','board_qty','odd_qty','volume_equal','price_equal','action_factor_today']].to_string(index=False))
if __name__=='__main__':main()
