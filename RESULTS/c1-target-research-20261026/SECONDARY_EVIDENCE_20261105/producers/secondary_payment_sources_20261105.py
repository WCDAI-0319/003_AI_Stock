"""User-approved complete public payment table acquisition, once per URL.

Only payment-date research assumptions; never label this source primary.
"""
from pathlib import Path
import json,hashlib,sys,urllib.request
from datetime import datetime,timezone
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';C=L/'approved_secondary_payment_v1'
sys.path.insert(0,str(R/'tools'));from rights_primary_sources_20261027 import NoRedirect,extract_html
ROLE='SECONDARY_PUBLIC_TABLE_TOOL_EXTRACT_ASSUMPTION_V1'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def fetch(url,label):
 assert url.startswith('https://')
 C.mkdir(exist_ok=True);stem=C/hashlib.sha256(url.encode()).hexdigest()[:24];rp=stem.with_suffix('.receipt.json')
 if rp.exists():return read(rp)
 for p in L.rglob('*.receipt.json'):
  v=read(p)
  if v.get('url')==url:
   # Reuse the actual prior bytes/denial, never retry old request.
   return dict(v,previous_receipt=str(p.relative_to(R)),reused=True)
 receipt=dict(label=label,url=url,source_role=ROLE,authority='DIRECT_USER_APPROVAL_20261105',requested_at_utc=datetime.now(timezone.utc).isoformat(),request_attempts=1,status='STARTED',cache_stem=str(stem.relative_to(R)).replace('\\','/'))
 save(rp,receipt)
 try:
  with urllib.request.build_opener(NoRedirect()).open(url,timeout=20) as response:
   body=response.read(4*1024*1024+1);receipt.update(http_status=response.status,encoding=response.headers.get_content_charset() or 'utf8')
  if len(body)>4*1024*1024:raise ValueError('SIZE_LIMIT')
  stem.with_suffix('.body').write_bytes(body);receipt.update(sha256=sha(stem.with_suffix('.body')),hash_basis='RAW_HTTP_BODY_BYTES',bytes=len(body))
  parsed=extract_html(body.decode(receipt['encoding'],errors='replace'));assert not parsed['access_restricted'],'ACCESS_RESTRICTED'
  save(stem.with_suffix('.extracted.json'),parsed);receipt['status']='SAVED_APPROVED_SECONDARY_TABLE_NOT_YET_EVENT_ADMITTED'
 except Exception as exc:receipt.update(status='UNAVAILABLE_DO_NOT_RETRY',http_status=getattr(exc,'code',receipt.get('http_status')),error_type=type(exc).__name__,error=str(exc))
 save(rp,receipt);return receipt
if __name__=='__main__':
 r=fetch(sys.argv[1],sys.argv[2]);print(json.dumps(r,ensure_ascii=True))
 if r.get('cache_stem') and r['status'].startswith('SAVED'):
  p=R/(r['cache_stem']+'.extracted.json');v=read(p);print(json.dumps(v['rows'],ensure_ascii=True))
