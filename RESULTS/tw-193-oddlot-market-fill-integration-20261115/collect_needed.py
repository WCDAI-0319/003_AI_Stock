from pathlib import Path
import pandas as pd,json,urllib.request,urllib.parse,hashlib,datetime,concurrent.futures,threading
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-oddlot-market-fill-integration-20261115';L.mkdir(parents=True,exist_ok=True);OLD=R/'DATA/local/tw-193-oddlot-evidence-calibration-20261114'
paths=[R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_plain_slots15_v2',OLD/'corrected_001_slots15_v2'];s=[]
for p in paths:
 o=pd.read_csv(p/'orders.csv.gz',dtype={'code':str});o=o[o.venue.str.startswith('ODD')];o['account']=p.name;s.append(o)
need=pd.concat(s);need.to_csv(O/'needed_orders.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});days=sorted(need.date.unique());blocked={};records=[];lock=threading.Lock()
def get(market,day):
 d=day.replace('-','');intra=day>='2020-10-26';fname=f'{market}_{d}.json';p=L/fname
 if not p.exists() and (OLD/fname).exists():p.write_bytes((OLD/fname).read_bytes())
 url=('https://www.twse.com.tw/exchangeReport/'+('TWTC7U' if intra else 'TWT53U')+'?'+urllib.parse.urlencode(dict(response='json',date=d,selectType='ALL'))) if market=='TWSE' else ('https://www.tpex.org.tw/www/zh-tw/afterTrading/'+('oddQuote' if intra else 'odd')+'?'+urllib.parse.urlencode(dict(date=day.replace('-','/'),type='Daily',response='json')))
 rec=dict(market=market,date=day,url=url,file=fname,retrieved_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 try:
  if market in blocked:raise RuntimeError('HOST_STOPPED_AFTER_DENIAL:'+blocked[market])
  if p.exists():body=p.read_bytes();rec['reuse']=True
  else:
   with urllib.request.urlopen(url,timeout=12) as resp:body=resp.read();rec['http']=resp.status
   p.write_bytes(body)
  rec.update(sha256=hashlib.sha256(body).hexdigest(),bytes=len(body));a=json.loads(body);t=a.get('tables',[a])[0];reported=str(a.get('date','')).replace('/','').replace('-','');assert reported==d or reported==str(int(d[:4])-1911)+d[4:];assert str(a['stat']).upper()=='OK';rows=t['data'];assert rows;rec.update(status='OK',rows=len(rows));return rec,{str(x[0]):x for x in rows}
 except Exception as e:
  rec.update(status='UNKNOWN',error=repr(e));
  if '403' in repr(e) or (p.exists() and b'FOR SECURITY' in p.read_bytes().upper()):blocked[market]=repr(e)
  return rec,{}
def one(day):
 rec,table=get('TWSE',day);result=[rec];wanted=set(need[need.date.eq(day)].code);missing=wanted-set(table)
 if missing and rec['status']=='OK':
  q,_=get('TPEX',day);result.append(q)
 return result
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for i,rs in enumerate(pool.map(one,days)):
  records.extend(rs)
  if i%100==0:print('days',i+1,'of',len(days),'responses',len(records),'unknown',sum(x['status']!='OK' for x in records),flush=True)
(O/'market_source_receipts.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print('DONE',len(days),len(records),sum(x['status']!='OK' for x in records),flush=True)
