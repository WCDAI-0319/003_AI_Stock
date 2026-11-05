"""One-shot evidence capture for this authorized source investigation, no retry.

Not an unattended collector. Previously saved receipts are reused, never fetched
again. The operational adapter must validate returned schema/date separately.
"""
import concurrent.futures
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request

BASE=Path(__file__).resolve().parent/'current_official_20261105/probes'

def fetch(name,url):
    if not url.startswith(('https://openapi.twse.com.tw/','https://www.twse.com.tw/','https://wwwc.twse.com.tw/','https://mopsfin.twse.com.tw/','https://www.tpex.org.tw/','https://mopsov.twse.com.tw/')):
        raise ValueError('not an explicitly allowed primary public source')
    BASE.mkdir(parents=True,exist_ok=True);body=BASE/(name+'.body');receipt=BASE/(name+'.receipt.json')
    if receipt.exists():
        row=json.loads(receipt.read_text(encoding='utf8'))
        if row['url']!=url or hashlib.sha256(body.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('saved receipt mismatch')
        return dict(name=name,reused=True,**row)
    start=datetime.now(timezone.utc).isoformat()
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'AIStockOfflineResearch/1.0'})
        with urllib.request.urlopen(req,timeout=25) as response:
            data=response.read();status=response.status;ctype=response.headers.get('Content-Type');final=response.url
        error=None
    except urllib.error.HTTPError as e:
        data=e.read();status=e.code;ctype=e.headers.get('Content-Type');final=e.url;error=str(e)
    except Exception as e:
        data=b'';status=None;ctype=None;final=url;error=type(e).__name__+': '+str(e)
    body.write_bytes(data)
    row=dict(url=url,final_url=final,started_utc=start,finished_utc=datetime.now(timezone.utc).isoformat(),http_status=status,
        content_type=ctype,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),error=error,retries=0)
    receipt.write_text(json.dumps(row,indent=2)+'\n',encoding='utf8',newline='\n')
    return dict(name=name,reused=False,**row)

if __name__=='__main__':
    pairs=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(lambda x:fetch(*x),pairs):print(json.dumps(row,ensure_ascii=True),flush=True)
