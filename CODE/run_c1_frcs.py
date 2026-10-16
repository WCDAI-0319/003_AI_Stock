"""Replay frozen independent FRCS candidates; no cross-Job combinations."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_frcs_20261016'));import study as s
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--job',choices=['RISK','CAPITAL','SELECT'],required=True);ap.add_argument('--funding',choices=['preopen','settled'],required=True);ap.add_argument('--period',choices=['historical','2026'],required=True);ap.add_argument('--bps',choices=[5,10,25],type=int,default=10);ap.add_argument('--input-root');ap.add_argument('--input-manifest');a=ap.parse_args()
    frozen=s.rt.read(s.DEST/'HISTORICAL_FREEZE.json');assert frozen['sources']==s.sources()
    rows=s.rt.read(s.DEST/'HISTORICAL.json')+s.rt.read(s.DEST/'VALIDATION.json');p=frozen['selection'][a.job][a.funding]['best_new']['params']
    if not a.input_root and not a.input_manifest:
        r=next((r for r in rows if r['job']==a.job and r['funding']==a.funding and r['params']==p and r['period']==a.period and r['bps']==a.bps and r['path']=='OHLC' and not r['fingerprint']['plan']),None)
        if r:
            for n,h in r['files'].items():assert s.rt.sha(ROOT/r['folder']/n)==h
            print(json.dumps(dict(status='REUSE',folder=r['folder'],multiple=r['multiple'],best_new_not_automatic_champion=True)));return
    r=s.Experiment(a.input_root,a.input_manifest).run_case(a.funding,a.job,p,period=a.period,bps=a.bps)
    print(json.dumps(dict(folder=r['folder'],multiple=r['multiple'],status='RESEARCH_REPLAY')))
if __name__=='__main__':main()
