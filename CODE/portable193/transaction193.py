"""Private date lock and crash-safe idempotent local result commit."""
import hashlib, json, os, shutil, tempfile
from pathlib import Path

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def verify(dest,request):
    marker=json.loads((dest/'commit193.json').read_bytes())
    if marker['schema']!='strategy193.transaction.v1': raise ValueError('transaction schema mismatch')
    files={p.name for p in dest.iterdir() if p.is_file() and p.name!='commit193.json'}
    if files!=set(marker['files']): raise ValueError('transaction file inventory mismatch')
    for name,value in marker['files'].items():
        if sha(dest/name)!=value: raise ValueError('transaction file hash mismatch: '+name)
    if marker['request']!=request: raise ValueError('session already exists with different inputs')

def transact(root,day,request,compute):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    lockroot=root/'.locks';lockroot.mkdir(exist_ok=True);lock=lockroot/day
    try: lock.mkdir()
    except FileExistsError as exc: raise ValueError('session locked; inspect previous run') from exc
    temp=None
    try:
        dest=root/day
        if dest.exists():
            verify(dest,request)
            return 'NOOP'
        temp=Path(tempfile.mkdtemp(prefix='.'+day+'-',dir=root))
        compute(temp)
        if any(not p.is_file() for p in temp.iterdir()): raise ValueError('unexpected transaction entry')
        files={p.name:sha(p) for p in temp.iterdir()}
        marker={'schema':'strategy193.transaction.v1','request':request,'files':files}
        (temp/'commit193.json').write_text(json.dumps(marker,sort_keys=True,separators=(',',':')),encoding='utf-8')
        os.rename(temp,dest); temp=None
        return 'COMMITTED'
    finally:
        if temp is not None: shutil.rmtree(temp)
        lock.rmdir()
