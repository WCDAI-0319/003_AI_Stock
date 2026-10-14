"""Check/reuse frozen C1 inputs; simulate only explicitly supplied new cases."""
import argparse,os,sys
from pathlib import Path
_ROOT=Path(__file__).resolve().parents[1]
sys.pycache_prefix=str(_ROOT/'DATA/local/pycache')
from repository_runtime import ROOT,read,sha,verify_calculation_sources,load_inputs,output_path,reuse_result,save_result,simulate,Planner,LocalRisk

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--period',choices=['historical','2026'],default='historical')
    ap.add_argument('--strategy',choices=['preopen','settled','preopen_risk','settled_risk'],default='preopen')
    ap.add_argument('--input-root',type=Path);ap.add_argument('--input-manifest',type=Path)
    ap.add_argument('--check-inputs',action='store_true',help='validate identities/shapes only; no simulation')
    ap.add_argument('--name',help='new result folder; required only if no exact completed result exists')
    ap.add_argument('--bps',type=int,choices=[5,10,25],default=10);ap.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC')
    args=ap.parse_args();os.environ.setdefault('PYTHONPYCACHEPREFIX',str(ROOT/'DATA/local/pycache'))
    catalog=verify_calculation_sources();s=dict(catalog['strategies'][args.strategy]['settings'],bps=args.bps,path=args.path)
    p,w,f,cal,offset,identity,manifest=load_inputs(args.period,args.input_root,args.input_manifest,bool(s['risk']))
    if args.check_inputs:
        print(f"INPUTS PASS: {p['dates'][0]}..{p['dates'][-1]}, rows={len(p['dates'])}, codes={len(p['codes'])}, declared input/calendar hashes and target dimensions verified; no simulation or PIT certification")
        return
    existing=reuse_result(s,args.period,manifest)
    if existing:
        print('EXACT COMPLETED RESULT REUSED; no recalculation: '+str(existing));return
    if not args.name:ap.error('--name required for a previously uncomputed case')
    folder=output_path(ROOT/'DATA/local/outputs',args.name)
    r=simulate(p,w,args.bps/10000,s['cfg'],cal,funding=s['funding'],path=s['path'],
       planner=Planner(p['codes'],s['policy']) if s['policy'] else None,
       controller=LocalRisk(f,p['codes'],s['risk'],offset=offset) if s['risk'] else None,
       record_ledgers=True,allow_forward=args.period=='2026')
    fp=dict(settings=s,source_freeze_sha256=catalog['source_freeze_sha256'],input_identities=identity,
        applied_cost_bps=args.bps,applied_path=args.path,initial_capital=1000000,fresh_wallet=True,
        cutoff=str(p['dates'][-1]),virgin_holdout=False,optimizer=False,verification_pending=True,independently_verified=False,
        wrapper_sha256=sha(Path(__file__)),runtime_sha256=sha(ROOT/'CODE/repository_runtime.py'))
    save_result(r,folder,fp,args.period);print('New research result saved; independent verification pending: '+str(folder))

if __name__=='__main__':main()
