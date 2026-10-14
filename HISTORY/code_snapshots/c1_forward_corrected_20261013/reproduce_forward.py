"""Verified reuse entry point: reconcile complete identities before using results.

--recalculate reruns ONLY the declared frozen five wallets in memory using the
saved shared panel/targets; compares every daily accounting series with original
ledgers. It never replaces results or rebuilds features or targets.
"""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
import verify_forward as audit
import run_forward as runner
from engine_forward import simulate

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--recalculate',action='store_true');args=parser.parse_args()
    audit.main()
    if not args.recalculate:return
    out=Path(__file__).resolve().parent
    with np.load(out/'evaluation_panel.npz',allow_pickle=False) as z:panel=dict(z)
    with np.load(out/'shared_targets.npz',allow_pickle=False) as z:weights=z['targets'][2193:]
    calendar=audit.read(out/'CALENDAR.json')['dates']
    for case in audit.read(out/'SCENARIOS.json')['cases']:
        folder=out/'history'/case['name'];cfg=audit.read(folder/'COMPLETE.json')['fingerprint']['config']
        actual=weights
        if case.get('benchmark'):
            actual=np.zeros_like(weights);actual[:,list(panel['codes']).index('0050')]=1
        r=simulate(panel,actual,.001,cfg,calendar,path=case['path'],funding=case['funding'])
        daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
        for k,v in r.items():
            if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(daily) and k!='dates':
                col='holding_count' if k=='count' else k
                audit.near(daily[col],v,'reproduce '+k)
        m=runner.storage.metric(runner.trim_year(r));saved=audit.read(folder/'metrics_2026.json')
        for k,v in m.items():
            if isinstance(v,(float,int)) and not isinstance(v,bool):audit.near(saved[k],v,'reproduce metric '+k)
            else:assert saved[k]==v,k
        print('REPRODUCED_EXACT '+case['name'],flush=True)

if __name__=='__main__':main()
