"""Validate exported bytes and relative paths, never rerun research wallets."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha,verify_calculation_sources

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check-originals',action='store_true');args=ap.parse_args()
    m=read(ROOT/'HISTORY/COPY_MANIFEST.json');assert m['files']
    checked=0
    for x in m['files']:
        path=(ROOT/x['destination']).resolve();assert path.is_relative_to(ROOT)
        assert path.stat().st_size==x['bytes'] and sha(path)==x['sha256'],x['destination']
        if args.check_originals:
            original=Path(x['source']);assert sha(original)==x['sha256'],x['source']
        checked+=1
    catalog=verify_calculation_sources()
    index=read(ROOT/'RESULTS/LEDGER_INDEX.json')['mapping'];assert len(index)==16
    for x in index:
        for key in ['historical_folder','forward_folder']:
            folder=(ROOT/x[key]).resolve();assert folder.is_relative_to(ROOT) and (folder/'COMPLETE.json').exists()
    groups=ROOT/'RESULTS/c1_execution_activation_20261014/ledgers';counts={}
    for group in ['published','forward','rolling','benchmark','sensitivity']:
        counts[group]=0
        for folder in sorted((groups/group).iterdir()):
            if not folder.is_dir():continue
            completion=read(folder/'COMPLETE.json')
            for n,h in completion['files'].items():assert sha(folder/n)==h,(folder,n)
            counts[group]+=1
    assert counts==dict(published=4,forward=10,rolling=8,benchmark=2,sensitivity=6),counts
    assert read(ROOT/'RESULTS/c1_execution_activation_20261014/VERIFIED.json')['ledger_count']==22
    assert len(catalog['strategies'])==4
    for name in ['README.md','AGENTS.md','CENTRAL/CURRENT_STATUS.md','MODEL/LATEST_MODEL.md','DATA/DATA_CATALOG.md','requirements.txt']:
        assert (ROOT/name).is_file(),name
    print(f"PACKAGE PASS: {checked} copied source identities,17 unchanged calculation files,4 frozen profiles,22 full research wallets,2 benchmarks,6 compact sensitivities; originals_checked={args.check_originals}; no simulation")

if __name__=='__main__':main()
