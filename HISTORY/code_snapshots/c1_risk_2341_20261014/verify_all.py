import json,hashlib,sys
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(OUT))
from data import load_panel,sha
from run_research import read,write
from verify_ledgers import verify_case,near

def main():
    freeze=read(OUT/'FREEZE.json')
    for file,h in freeze['code_hashes'].items():assert sha(OUT/file)==h,file
    for file,h in read(OUT/'INPUT_IDENTITY.json')['originals'].items():assert sha(file)==h,file
    with np.load(OUT/'historical_features.npz',allow_pickle=False) as z:
        for k,h in read(OUT/'FEATURE_CACHE.json')['array_hashes'].items():assert hashlib.sha256(z[k].tobytes()).hexdigest()==h
    hist=load_panel(ROOT/'cache/history_ca_aligned.npz');cal=read(ROOT/'c1_corrected_20261013/CALENDAR.json')['dates']
    forward=load_panel(ROOT/'c1_forward_corrected_20261013/evaluation_panel.npz');fcal=read(ROOT/'c1_forward_corrected_20261013/CALENDAR.json')['dates']
    evidence=[]
    for group in ['published','risk_ledgers','rolling','forward']:
        for folder in sorted((OUT/group).iterdir()):
            if (folder/'REUSED.json').exists():continue
            if not (folder/'COMPLETE.json').exists():continue
            spec=read(folder/'CASE.json')
            case=dict(name=folder.name,integer=True,cost_bps=spec.get('bps',10),funding=spec['funding'],path=spec.get('path','OHLC'),cap=spec['cap'])
            item=verify_case(case,forward if group=='forward' else hist,fcal if group=='forward' else cal,folder)
            item['group']=group;evidence.append(item);print('VERIFIED '+group+'/'+folder.name,flush=True)
    for group in ['search','sensitivity']:
        for folder in sorted((OUT/group).iterdir()):
            c=read(folder/'COMPLETE.json');assert all(sha(folder/n)==h for n,h in c['files'].items())
            d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');m=read(folder/'metrics.json')
            near(m['asset_multiple'],d.nav.iloc[-1]/1e6,'compact wealth multiple')
            nav=np.r_[1e6,d.nav.to_numpy()];near(m['max_drawdown'],np.min(nav/np.maximum.accumulate(nav)-1),'compactDD')
            assert int(d.order_count.max())<=read(folder/'CASE.json')['cap']
    write(OUT/'VERIFIED.json',dict(passed=True,full_ledgers=evidence,ledger_count=len(evidence),original_sources_unchanged=True,
       feature_cache_verified=True,freeze_sha256=sha(OUT/'FREEZE.json'),virgin2026=False,syntheticcorporateactions=True,
       buyingpower_notbroker_certification=True,bankintraday_times_notcertified=True))

if __name__=='__main__':main()
