"""Read saved TWSE STOCK_DAY responses and match the five supplied annual rows."""
from pathlib import Path
import json,hashlib,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;Q=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112/official'
def main():
 d=pd.read_csv(O/'five_case_raw_trace.csv',dtype={'code':str});rows=[]
 for x in d.itertuples(index=False):
  month=x.date[:7].replace('-','')+'01';p=Q/(x.code+'_'+month+'.json');body=p.read_bytes();j=json.loads(body);assert j['stat']=='OK';roc=str(int(x.date[:4])-1911)+'/'+x.date[5:7]+'/'+x.date[8:10];a=next(r for r in j['data'] if r[0]==roc)
  rows.append({'date':x.date,'code':x.code,'official_url':'https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY?date='+month+'&stockNo='+x.code+'&response=json','official_sha256':hashlib.sha256(body).hexdigest(),'official_field_volume':'成交股數','official_volume_shares':int(a[1].replace(',','')),'raw_volume':x.raw_volume,'volume_equal':float(a[1].replace(',',''))==x.raw_volume,'official_open':float(a[3].replace(',','')),'official_high':float(a[4].replace(',','')),'official_low':float(a[5].replace(',','')),'official_close':float(a[6].replace(',','')),'ohlc_equal':all(abs(float(a[i].replace(',',''))-getattr(x,'raw_'+k))<1e-8 for i,k in [(3,'open'),(4,'high'),(5,'low'),(6,'close')]),'synthetic_unit_to_real_shares':'UNKNOWN'})
 q=pd.DataFrame(rows);assert q.volume_equal.all() and q.ohlc_equal.all();q.to_csv(O/'official_five_case_check.csv',index=False,lineterminator='\n')
if __name__=='__main__':main()
