from pathlib import Path
from datetime import datetime,timezone
import sys,json,hashlib,urllib.request,re
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';C=L/'three_gap_primary_20261105';C.mkdir(exist_ok=True);sys.path.insert(0,str(R/'tools'))
from rights_primary_sources_20261027 import NoRedirect,extract_html
read=lambda p:json.loads(p.read_text(encoding='utf8'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def fetch(url,label):
 assert url.startswith('https://') and not any(x in url for x in ['mops.twse','login','token='])
 for p in L.rglob('*.receipt.json'):
  try:v=read(p)
  except (ValueError,UnicodeError):continue
  if isinstance(v,dict) and v.get('url')==url:return dict(reuse=True,receipt=str(p.relative_to(R)),original=v)
 stem=C/label;receipt=stem.with_suffix('.receipt.json');assert not receipt.exists();v=dict(url=url,label=label,started_utc=datetime.now(timezone.utc).isoformat(),request_attempts=1,status='STARTED',no_retry=True)
 save(receipt,v)
 try:
  with urllib.request.build_opener(NoRedirect()).open(url,timeout=20) as response:body=response.read(4*1024*1024+1);v.update(http_status=response.status,encoding=response.headers.get_content_charset() or 'utf8',content_type=response.headers.get_content_type())
  assert len(body)<=4*1024*1024,'SIZE_LIMIT';stem.with_suffix('.body').write_bytes(body);v.update(sha256=hashlib.sha256(body).hexdigest(),bytes=len(body))
  if 'html' in v['content_type']:
   html=body.decode(v['encoding'],errors='strict');parsed=extract_html(html);assert not parsed['access_restricted'],'ACCESS_RESTRICTED_DO_NOT_RETRY';save(stem.with_suffix('.extracted.json'),parsed);stem.with_suffix('.text').write_text(parsed['text'],encoding='utf8')
  v['status']='RETRIEVED_PRIMARY_OR_OFFICIAL_PUBLIC_NAVIGATION_PENDING_QUALIFICATION'
 except Exception as err:v.update(status='UNAVAILABLE_DO_NOT_RETRY',error_type=type(err).__name__,error=str(err),http_status=getattr(err,'code',v.get('http_status')))
 save(receipt,v);return v
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');url,label=sys.argv[1:3];out=fetch(url,label);print(json.dumps(out,ensure_ascii=False))
 if not out.get('reuse') and out['status'].startswith('RETRIEVED') and 'html' in out['content_type']:
  s=(C/label).with_suffix('.body').read_text(encoding=out['encoding']);print('\n'.join(line[:1800] for line in s.splitlines() if re.search(r'<script[^>]+src|form |action=|data-api|ajax|newsList|startDate|endDate|keyword|api/',line,re.I)))
