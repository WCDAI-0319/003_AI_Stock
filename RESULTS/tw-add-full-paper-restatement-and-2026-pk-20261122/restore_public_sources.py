"""Recover the frozen public TWSE bytes into a fresh cloud capture directory."""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request,urlopen


def restore(destination):
    receipts=json.loads(Path(__file__).with_name('RESTATEMENT_PUBLIC_INPUTS.json').read_bytes())
    destination.mkdir(parents=True,exist_ok=True)
    recovered={}
    for name,source in receipts.items():
        url=source['url']
        target=urlsplit(url)
        if target.scheme!='https' or target.hostname not in {'www.twse.com.tw','openapi.twse.com.tw'}:
            raise ValueError('unexpected official URL for '+name)
        body=destination/(name+'.body')
        if body.is_file():
            payload=body.read_bytes()
        else:
            with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as response:
                if response.status!=200 or urlsplit(response.url).hostname!=target.hostname:
                    raise ValueError('official source response differs for '+name)
                payload=response.read(16*1024*1024)
        if sha256(payload).hexdigest()!=source['sha256']:
            raise ValueError('official bytes have changed since archived capture: '+name)
        if not body.is_file():
            body.write_bytes(payload)
            recovered[name]=dict(url=url,sha256=source['sha256'],fetched_utc=datetime.now(timezone.utc).isoformat())
        (destination/(name+'.receipt.json')).write_text(json.dumps(source,indent=2)+'\n',encoding='utf8')
    (destination/'RESTORE_RECEIPT.json').write_text(json.dumps(recovered,indent=2)+'\n',encoding='utf8')
    print(len(receipts),'verified official payloads;',len(recovered),'newly downloaded')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    restore(parser.parse_args().destination)
