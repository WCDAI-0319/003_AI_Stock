"""Explicit P3 candidate replay/update. Exact configurations reuse completed output."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/c1_p3_annual_20261015'));import study_p3 as s
def main():
    model=s.rt.read(ROOT/'MODEL/c1_p3_annual_20261015/strategies.json')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--profile',choices=list(model['strategies']),required=True)
    ap.add_argument('--period',choices=['historical','2026'],required=True);ap.add_argument('--bps',type=float,default=10.)
    ap.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC');ap.add_argument('--input-root');ap.add_argument('--input-manifest');args=ap.parse_args()
    if not 0<=args.bps<10000:ap.error('finite bps in [0,10000) required')
    assert s.sources()==model['sources']
    assert s.rt.sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py')==model['p1_planner_sha']
    assert s.rt.sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py')==model['p2_alpha_sha']
    p=model['strategies'][args.profile];exp=s.Experiment(args.input_root,args.input_manifest)
    r=exp.run(p['funding'],p['recipe'],period=args.period,bps=int(args.bps) if args.bps.is_integer() else args.bps,path=args.path,full=True)
    print(json.dumps(dict(profile=args.profile,period=args.period,folder=r['folder'],multiple=r['multiple'],wins=r.get('wins')),ensure_ascii=False))
if __name__=='__main__':main()
