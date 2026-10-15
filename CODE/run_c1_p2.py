"""Replay an explicit P2 research candidate; preserve current Champion and outputs."""
from pathlib import Path
import argparse,sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_p2_annual_20261015'))
import run_research as study

def main():
    definition=study.rt.read(ROOT/'MODEL/c1_p2_annual_20261015/strategies.json')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--profile',choices=list(definition['strategies']),required=True)
    ap.add_argument('--period',choices=['historical','2026'],required=True);ap.add_argument('--bps',type=float,default=10.)
    ap.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC');ap.add_argument('--input-root');ap.add_argument('--input-manifest')
    args=ap.parse_args()
    if not 0<=args.bps<10000:ap.error('finite bps in [0,10000) required')
    assert study.sources()==definition['sources'],'candidate calculation source changed'
    assert study.rt.sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py')==definition['p1_planner_sha256']
    class Configured(study.Experiment):
        def data(self,period):
            if period not in self.inputs:self.inputs[period]=study.rt.load_inputs(period,args.input_root,args.input_manifest)
            return self.inputs[period]
    exp=Configured();profile=definition['strategies'][args.profile]
    bps=int(args.bps) if args.bps.is_integer() else args.bps
    row=exp.run(profile['funding'],profile['recipe'],period=args.period,bps=bps,path=args.path,full=True)
    print(json.dumps(dict(profile=args.profile,period=args.period,output=row['folder'],multiple=row['multiple'],wins=row.get('wins')),ensure_ascii=False))

if __name__=='__main__':main()
