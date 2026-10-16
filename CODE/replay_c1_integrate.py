"""Portable published-receipt replay; new data use the frozen calculation interfaces."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_integrate_20261016'))
import integrate_study as s

def main():
    p=argparse.ArgumentParser();p.add_argument('--name',default='selected');p.add_argument('--period',choices=['historical','2026'],default='historical');p.add_argument('--bps',type=int,choices=[5,10,25],default=10);p.add_argument('--path',choices=['OHLC','OLHC'],default='OHLC');p.add_argument('--input-root');p.add_argument('--input-manifest');a=p.parse_args()
    frozen=s.rt.read(s.DEST/'HISTORICAL_FREEZE.json');assert frozen['sources']==s.sources()
    if a.name=='selected':params=frozen['selected']['params']
    else:params=next(c['params'] for c in s.rt.read(s.DEST/'DECLARATION.json')['new_cases'] if c['name']==a.name)
    if not a.input_root and not a.input_manifest:
        rows=s.rt.read(s.DEST/'HISTORICAL.json')+s.rt.read(s.DEST/'VALIDATION.json')
        matches=[r for r in rows if r['params']==params and r['period']==a.period and r['bps']==a.bps and r['path']==a.path and not r['fingerprint']['plan']]
        if matches:
            r=matches[0];folder=ROOT/r['folder']
            for n,h in r['files'].items():assert s.rt.sha(folder/n)==h
            print(json.dumps(dict(status='REUSE_PUBLISHED',id=r['id'],folder=r['folder'],metrics=r['metrics'],simulations_run=0),ensure_ascii=False));return
    # New input must have an independently bound manifest; old source registry stays read-only.
    if a.input_root and not a.input_manifest:raise ValueError('new input root requires distinct input manifest')
    s.Experiment(a.input_root,a.input_manifest).run_case('preopen','INTEGRATE',params,period=a.period,bps=a.bps,path=a.path)
if __name__=='__main__':main()
