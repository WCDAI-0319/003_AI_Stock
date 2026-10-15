"""Reproduce target/actual tracking diagnosis, reusing cached targets and wallets."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
import repository_runtime as rt

def main():
    out=rt.ROOT/'RESULTS/c1-p1-capital-order-20261015'
    manifest=rt.read(rt.ROOT/'DATA/SOURCE_MANIFEST.json')
    external=Path(rt.read(rt.ROOT/'DATA/local/paths.json')['external_root'])
    assets={}
    for name in ['historical_targets','historical_panel']:
        p=external/manifest['assets'][name]['relative_path']
        assert rt.sha(p)==manifest['assets'][name]['sha256'];assets[name]=p
    with np.load(assets['historical_targets'],allow_pickle=False) as z:targets=z['targets']
    with np.load(assets['historical_panel'],allow_pickle=False) as z:codes=z['codes'].astype(str);dates=z['dates'].astype(str)
    codeidx={c:i for i,c in enumerate(codes)};dateidx={d:i for i,d in enumerate(dates)}
    search=rt.read(out/'SEARCH.json');validation=rt.read(out/'VALIDATION.json');rows=[]
    for r in search:
        if r['recipe'] not in ['', 'ranked_cash']:continue
        folder=rt.ROOT/r['folder']
        if r['recipe']:
            row=next(x for x in validation if x['funding']==r['funding'] and x.get('full') and x['period']=='historical' and not x['fingerprint']['schedule'])
            folder=rt.ROOT/row['folder']
        holdings=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str});actual=np.zeros_like(targets)
        for h in holdings.itertuples():actual[dateidx[h.date],codeidx[h.code]]=h.weight
        gap=np.abs(targets[:-1]-actual[:-1]).sum(axis=1);label='P1' if r['recipe'] else 'original'
        pd.DataFrame({'date':dates[1:],'tracking_gap':gap}).to_csv(out/(r['funding']+'_'+label+'_tracking.csv'),index=False)
        rows.append(dict(strategy=r['funding']+'/'+label,mean_preopen_L1_tracking_gap=float(gap.mean()),year2024=float(gap[np.char.startswith(dates[1:],'2024')].mean())))
    pd.DataFrame(rows).to_csv(out/'tracking_comparison.csv',index=False)
    print('TRACKING diagnosis exported; no simulation')

if __name__=='__main__':main()
