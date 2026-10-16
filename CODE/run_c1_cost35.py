"""35bps fixed replay: existing published receipt first; no changes to old strategy entry points."""
from pathlib import Path
import argparse,sys,json
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
import study_cost as s

def main():
    p=argparse.ArgumentParser();p.add_argument('--name',choices=['P3','CAPITAL_quota6','RISK_probe','risk_quota6','risk_quota6_original','0050'],default='risk_quota6_original');p.add_argument('--period',choices=['historical','2026'],default='historical');a=p.parse_args()
    file=s.DEST/('HISTORICAL.json' if a.period=='historical' else 'FORWARD_DIAGNOSTIC.json')
    if file.exists():
        row=next(r for r in s.rt.read(file) if r['name']==a.name);assert row['fingerprint']['sources']==s.sources()
        for n,h in row['files'].items():assert s.rt.sha(ROOT/row['folder']/n)==h
        print(json.dumps(dict(status='REUSE_PUBLISHED',id=row['id'],folder=row['folder'],metrics=row['metrics'],simulations_run=0),ensure_ascii=False));return
    exp=s.old.Experiment();s.validate_parents(exp);candidate=dict(name='0050') if a.name=='0050' else next(c for c in s.decl()['candidates'] if c['name']==a.name)
    if a.period=='2026' and not (s.DEST/'HISTORICAL_FREEZE.json').exists():raise ValueError('historical ranking must be frozen first')
    s.run(exp,candidate,a.period)
if __name__=='__main__':main()
