"""Independent odd-lot data and explicit research fill eligibility. No broker fills."""
from pathlib import Path
import json,math
class OddMarket:
 def __init__(self,folder):self.folder=Path(folder);self.cache={}
 def quote(self,day,code,venue):
  if venue not in ('ODD_AFTERHOURS','ODD_INTRADAY'):raise ValueError('odd venue required')
  if venue=='ODD_INTRADAY' and day<'2020-10-26':return {'status':'VENUE_NOT_YET_AVAILABLE'}
  if (day,venue) not in self.cache:
   found={};errors=[]
   for m in ('TWSE','TPEX'):
    p=self.folder/(m+'_'+day.replace('-','')+'.json')
    if not p.exists():errors.append(m+':MISSING');continue
    try:
     a=json.loads(p.read_bytes());d=str(a.get('date','')).replace('/','').replace('-','');want=day.replace('-','');assert d in (want,str(int(want[:4])-1911)+want[4:]);assert str(a['stat']).upper()=='OK';t=a.get('tables',[a])[0];assert (len(t['fields'])==10) if venue=='ODD_AFTERHOURS' else (len(t['fields']) in (13,14))
     for r in t['data']:
      def n(i):
       try:return float(str(r[i]).replace(',',''))
       except (ValueError,TypeError):return None
      if venue=='ODD_AFTERHOURS':v,last,hi,lo=n(2),n(5),n(5),n(5)
      elif m=='TWSE':v,last,hi,lo=n(2),n(6),n(7),n(8)
      else:v,last,hi,lo=n(7),n(2),n(5),n(6)
      if str(r[0]) in found:found[str(r[0])]={'status':'AMBIGUOUS_MARKET'};continue
      found[str(r[0])]={'status':'NO_MARKET_TRADE' if v==0 else 'QUOTE_AVAILABLE','market':m,'volume':v,'last':last,'high':hi,'low':lo,'venue':venue,'source':p.name}
    except Exception as e:errors.append(m+':INVALID:'+type(e).__name__)
   self.cache[(day,venue)]=(found,errors)
  f,errors=self.cache[(day,venue)];return f.get(str(code),{'status':'SOURCE_MISSING' if errors else 'CODE_ABSENT','details':'|'.join(errors)})
def decide(quote,side,limit,quantity,unit_mode='UNVERIFIED',participation=.05):
 if side not in ('BUY','SELL') or not (0<participation<=1):raise ValueError('invalid assumption')
 if not (math.isfinite(quantity) and quantity==math.floor(quantity) and 1<=quantity<=999):return {'status':'INVALID_ODD_QUANTITY','proxy_quantity':0,'actual_fill':'UNKNOWN'}
 status=quote['status']
 if status=='NO_MARKET_TRADE':return {'status':status,'proxy_quantity':0,'actual_fill':'UNKNOWN'}
 if status!='QUOTE_AVAILABLE':return {'status':status,'proxy_quantity':None,'actual_fill':'UNKNOWN'}
 p=quote['last'];v=quote['volume']
 if p is None or v is None or not math.isfinite(p) or p<=0:return {'status':'SOURCE_INVALID','proxy_quantity':None,'actual_fill':'UNKNOWN'}
 compatible=p<=limit if side=='BUY' else p>=limit
 if not compatible:return {'status':'LAST_PRICE_INCOMPATIBLE','proxy_quantity':0,'actual_fill':'UNKNOWN'}
 if unit_mode!='ASSUME_SYNTHETIC_EQUAL_SHARE':return {'status':'UNIT_MAPPING_UNKNOWN','proxy_quantity':None,'actual_fill':'UNKNOWN'}
 q=min(quantity,math.floor(v*participation));return {'status':'PRICE_COMPATIBLE_QUEUE_UNKNOWN','proxy_quantity':q,'proxy_price':p,'partial_proxy':q<quantity,'proxy_clock':'SESSION_END_ASSUMPTION','actual_fill':'UNKNOWN'}
