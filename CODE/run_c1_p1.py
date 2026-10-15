"""Single frozen P1 candidate replay/update entry; original Champion is untouched."""
from pathlib import Path
import argparse,sys
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parent/'c1_p1_capital_20261015'))
import repository_runtime as rt
from planner import CapitalPlanner

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--strategy',choices=['preopen','settled'],required=True)
    ap.add_argument('--period',choices=['historical','2026'],required=True)
    ap.add_argument('--name',required=True,help='new local output name; existing wallets are protected')
    ap.add_argument('--input-root');ap.add_argument('--input-manifest')
    ap.add_argument('--bps',type=float,default=10.);ap.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC')
    args=ap.parse_args()
    if not 0<=args.bps<10000:ap.error('bps must be finite in [0,10000)')
    rt.verify_calculation_sources()
    definition=rt.read(rt.ROOT/'MODEL/c1_p1_capital_20261015/strategies.json')
    settings=definition['strategies'][args.strategy]
    if rt.sha(rt.ROOT/definition['planner_path'])!=definition['planner_sha256']:raise ValueError('candidate planner changed')
    folder=rt.output_path(rt.ROOT/'DATA/local/outputs',args.name)
    p,w,_,cal,_,identities,_=rt.load_inputs(args.period,args.input_root,args.input_manifest)
    planner=CapitalPlanner(p['codes'],settings['policy'],settings['recipe'])
    result=rt.simulate(p,w,args.bps/10000.,settings['cfg'],cal,path=args.path,funding=args.strategy,
      planner=planner,allow_forward=args.period!='historical')
    if args.period!='historical':result=rt.trim_year(result)
    fingerprint=dict(strategy=args.strategy,period=args.period,bps=args.bps,path=args.path,
      settings=settings,inputs=identities,planner_sha256=definition['planner_sha256'])
    rt.save_result(result,folder,fingerprint,args.period)
    pd.DataFrame(planner.diagnostics).to_csv(folder/'p1_diagnostics.csv',index=False)
    completion=rt.read(folder/'COMPLETE.json')
    completion['files']['p1_diagnostics.csv']=rt.sha(folder/'p1_diagnostics.csv')
    rt.write(folder/'COMPLETE.json',completion)
    print('C1 P1 research replay:',folder,'multiple:',result['metrics']['asset_multiple'])

if __name__=='__main__':main()
