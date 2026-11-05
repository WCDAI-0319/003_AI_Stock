from pathlib import Path
from datetime import datetime,timezone
import sys,json,hashlib,urllib.request,urllib.parse
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';C=L/'three_gap_primary_20261105';sys.path.insert(0,str(R/'tools'));from rights_primary_sources_20261027 import NoRedirect
sys.stdout.reconfigure(encoding='utf8');read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
companies=read(C/'gfortune_public_dividend_companies.body')['data'];company=next(x for x in companies if x['aEXNO'].strip()=='6477');assert company['aCOMP']=='8H'
js=(C/'gfortune_public_agency_js.body').read_text(encoding='utf8');assert 'rowId: "aCOMP"' in js and '$.post("/DEV/GetB2", { id: id }' in js
url='https://www.gfortune.com.tw/DEV/GetB2'
for p in L.rglob('*.receipt.json'):
 try:v=read(p)
 except (ValueError,UnicodeError):continue
 assert not (isinstance(v,dict) and v.get('url')==url),'Already requested source not repeated'
stem=C/'gfortune_public_anji_detail';rp=stem.with_suffix('.receipt.json');assert not rp.exists();payload=urllib.parse.urlencode({'id':company['aCOMP']}).encode('ascii');receipt=dict(url=url,method='POST_PUBLIC_READ_ONLY_DIVIDEND_MODAL',request_fields={'id':company['aCOMP']},company_code='6477',public_company_directory_sha256=sha(C/'gfortune_public_dividend_companies.body'),public_client_sha256=sha(C/'gfortune_public_agency_js.body'),request_attempts=1,status='STARTED',started_utc=datetime.now(timezone.utc).isoformat(),user_cookies_or_credentials_accessed=False,no_retry=True)
def save():rp.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
save()
try:
 with urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(url,data=payload,headers={'Content-Type':'application/x-www-form-urlencoded'},method='POST'),timeout=20) as response:body=response.read(4*1024*1024+1);receipt.update(http_status=response.status,encoding=response.headers.get_content_charset() or 'utf8')
 assert len(body)<=4*1024*1024;stem.with_suffix('.body').write_bytes(body);receipt.update(sha256=sha(stem.with_suffix('.body')),bytes=len(body),status='RETRIEVED_PUBLIC_REGISTRAR_TERMS_PENDING_YEAR_AND_UNIT_REVIEW');data=json.loads(body);assert isinstance(data,list)
 print(json.dumps(data,ensure_ascii=False))
except Exception as err:receipt.update(status='UNAVAILABLE_DO_NOT_RETRY',error_type=type(err).__name__,error=str(err),http_status=getattr(err,'code',receipt.get('http_status')))
save();print(json.dumps(receipt,ensure_ascii=False))
