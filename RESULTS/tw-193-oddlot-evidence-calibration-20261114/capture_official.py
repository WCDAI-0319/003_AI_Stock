from pathlib import Path
import urllib.request,urllib.parse,urllib.error,json,hashlib,datetime
R=Path(__file__).resolve().parents[2]; O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-oddlot-evidence-calibration-20261114';L.mkdir(parents=True,exist_ok=True)
dates=['2017-04-11','2020-01-02','2020-10-23','2020-10-26','2021-01-04','2021-01-05'];records=[]
for day in dates:
 for market in ('TWSE','TPEX'):
  intra=day>='2020-10-26';d=day.replace('-','')
  if market=='TWSE':url='https://www.twse.com.tw/exchangeReport/'+('TWTC7U' if intra else 'TWT53U')+'?'+urllib.parse.urlencode({'response':'json','date':d,'selectType':'ALL'})
  else:url='https://www.tpex.org.tw/www/zh-tw/afterTrading/'+('oddQuote' if intra else 'odd')+'?'+urllib.parse.urlencode({'date':day.replace('-','/'),'type':'Daily','response':'json'})
  rec={'date':day,'market':market,'venue':'INTRADAY' if intra else 'AFTERHOURS','url':url,'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
  try:
   with urllib.request.urlopen(url,timeout=20) as resp:body=resp.read();rec.update(http_status=resp.status,content_type=resp.headers.get('Content-Type'))
   filename=market+'_'+d+'.json';(L/filename).write_bytes(body);rec.update(raw_filename=filename,sha256=hashlib.sha256(body).hexdigest(),bytes=len(body));obj=json.loads(body);rec['reported_date']=str(obj.get('date'));rec['source_stat']=str(obj.get('stat'));table=obj.get('tables',[obj])[0];rec['reported_table_date']=str(table.get('date',obj.get('date')));rec['rows']=len(table.get('data',[]));assert d in rec['reported_date'].replace('/','').replace('-','') or (int(d[:4])-1911).__str__()+d[4:] in rec['reported_table_date'].replace('/','')
   assert rec['rows']>0 and rec['source_stat'].upper()=='OK';rec['status']='OK'
  except Exception as e:rec.update(status='ERROR',error=repr(e))
  records.append(rec);print(market,day,rec['status'],rec.get('rows'),rec.get('error',''),flush=True)
(O/'source_receipts.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
