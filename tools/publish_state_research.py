"""Publish new receipts once; exact baseline and freeze bytes remain unchanged."""
from pathlib import Path
import sys,json,shutil
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
import study_state as s
def put(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def main():
    rows=s.rt.read(s.OUT/'HISTORICAL.json')+s.rt.read(s.OUT/'FORWARD_DIAGNOSTIC.json');index=[]
    for row in rows:
        if row.get('reused'):continue
        source=ROOT/row['folder'];s.checked(row);dest=s.DEST/'ledgers'/row['id']
        if not dest.exists():shutil.copytree(source,dest)
        for n,h in row['files'].items():assert s.rt.sha(dest/n)==h
        assert s.rt.sha(source/'receipt.json')==s.rt.sha(dest/'receipt.json')
        index.append(dict(id=row['id'],folder=dest.relative_to(ROOT).as_posix(),source_folder=row['folder'],receipt_sha256=s.rt.sha(dest/'receipt.json')))
    for name in ['HISTORICAL.json','HISTORICAL_FREEZE.json','FORWARD_DIAGNOSTIC.json']:
        target=s.DEST/name
        if target.exists():assert target.read_bytes()==(s.OUT/name).read_bytes()
        else:shutil.copyfile(s.OUT/name,target)
    put(s.DEST/'LEDGER_INDEX.json',index)
    put(s.DEST/'REUSED_REFERENCES.json',s.references('historical')+s.references('2026'))
    print('PUBLISHED',len(index),'new wallets; baseline wallets reused')
if __name__=='__main__':main()
