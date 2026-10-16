"""Replay frozen P4 protocols; exact published results are reused without simulation."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p4_walkforward_20261016'));import study_p4 as s
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--funding',choices=['preopen','settled'],required=True)
    ap.add_argument('--method',choices=s.METHODS);ap.add_argument('--period',choices=['historical','2026'],required=True)
    ap.add_argument('--bps',choices=[5,10,25],type=int,default=10);ap.add_argument('--input-root');ap.add_argument('--input-manifest');args=ap.parse_args()
    f=s.rt.read(s.DEST/'HISTORICAL_FREEZE.json');assert f['sources']==s.sources()
    method=args.method or f['selection'][args.funding]['row']['method']
    rows=s.rt.read(s.DEST/'HISTORICAL.json')+s.rt.read(s.DEST/'DIAGNOSTIC.json')
    if not args.input_root and not args.input_manifest:
        r=next((r for r in rows if r['funding']==args.funding and r['method']==method and r['period']==args.period and r['bps']==args.bps),None)
        if r:
            for n,h in r['files'].items():assert s.rt.sha(ROOT/r['folder']/n)==h
            print(json.dumps(dict(status='REUSE',folder=r['folder'],multiple=r['multiple'],full=r['full'])));return
    if args.period=='2026' and method!=f['selection'][args.funding]['row']['method']:ap.error('only frozen selected 2026 protocol is authorized')
    plan=f['selection'][args.funding]['next_plan'] if args.period=='2026' else f['plans'][args.funding][method]
    r=s.Experiment(args.input_root,args.input_manifest).run_plan(args.funding,plan,period=args.period,bps=args.bps)
    print(json.dumps(dict(status='RESEARCH_REPLAY',folder=r['folder'],multiple=r['multiple'])))
if __name__=='__main__':main()
