"""Replay a fixed integration candidate; identical completed receipts are reused."""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_integrate_20261016'))
import integrate_study as s
p=argparse.ArgumentParser();p.add_argument('--name',default='selected');p.add_argument('--period',choices=['historical','2026'],default='historical');p.add_argument('--bps',type=int,choices=[5,10,25],default=10);p.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC');p.add_argument('--input-root');p.add_argument('--input-manifest');a=p.parse_args()
if a.name=='selected':params=s.rt.read(s.OUT/'HISTORICAL_FREEZE.json')['selected']['params']
else:params=next(c['params'] for c in s.rt.read(s.DEST/'DECLARATION.json')['new_cases'] if c['name']==a.name)
s.Experiment(a.input_root,a.input_manifest).run_case('preopen','INTEGRATE',params,period=a.period,bps=a.bps,path=a.path)
