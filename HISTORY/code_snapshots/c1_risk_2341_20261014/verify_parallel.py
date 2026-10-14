"""Same frozen independent replay; parallel remaining wallets, checkpoint each.
Passed sequential receipts are retained, never recomputed. Prices load once in
the coordinator and are passed to workers; no worker reopens raw/cache prices.
"""
from concurrent.futures import ProcessPoolExecutor,as_completed
import multiprocessing,hashlib,sys
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(OUT))
from data import load_panel,sha
from run_research import read,write
from verify_ledgers import verify_case,near
DATA={}

def init(hist,forward,cal,fcal):
    DATA.update(hist=hist,forward=forward,cal=cal,fcal=fcal)
    for k in ['hist','forward']:
        for v in DATA[k].values():v.setflags(write=False)

def task(job):
    group,folder,spec=job;case=dict(name=folder.name,integer=True,cost_bps=spec.get('bps',10),funding=spec['funding'],path=spec.get('path','OHLC'),cap=spec['cap'])
    item=verify_case(case,DATA['forward'] if group=='forward' else DATA['hist'],DATA['fcal'] if group=='forward' else DATA['cal'],folder)
    item.update(group=group,complete_sha256=sha(folder/'COMPLETE.json'),verifier_sha256=sha(OUT/'verify_ledgers.py'))
    return item

def main():
    frozen=read(OUT/'FREEZE.json')
    for file,h in frozen['code_hashes'].items():assert sha(OUT/file)==h,file
    for file,h in read(OUT/'INPUT_IDENTITY.json')['originals'].items():assert sha(file)==h,file
    with np.load(OUT/'historical_features.npz',allow_pickle=False) as z:
        for k,h in read(OUT/'FEATURE_CACHE.json')['array_hashes'].items():assert hashlib.sha256(z[k].tobytes()).hexdigest()==h
    hist=load_panel(ROOT/'cache/history_ca_aligned.npz');cal=read(ROOT/'c1_corrected_20261013/CALENDAR.json')['dates']
    forward=load_panel(ROOT/'c1_forward_corrected_20261013/evaluation_panel.npz');fcal=read(ROOT/'c1_forward_corrected_20261013/CALENDAR.json')['dates']
    checkpoint=OUT/'VERIFICATION_CHECKPOINT.json'
    passed=read(checkpoint)['passed'] if checkpoint.exists() else []
    completed={(x['group'],x['name']) for x in passed};jobs=[]
    for group in ['published','risk_ledgers','rolling','forward']:
        for folder in sorted((OUT/group).iterdir()):
            if not (folder/'COMPLETE.json').exists():continue
            c=read(folder/'COMPLETE.json');assert all(sha(folder/n)==h for n,h in c['files'].items())
            if (group,folder.name) in completed:
                receipt=next(x for x in passed if x['group']==group and x['name']==folder.name)
                assert receipt['complete_sha256']==sha(folder/'COMPLETE.json')
                assert receipt['verifier_sha256']==sha(OUT/'verify_ledgers.py')
            else:jobs.append((group,folder,read(folder/'CASE.json')))
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn'),initializer=init,initargs=(hist,forward,cal,fcal)) as pool:
        futures=[pool.submit(task,job) for job in jobs]
        for future in as_completed(futures):
            passed.append(future.result());write(checkpoint,dict(passed=passed,total=58,prices_loaded_once_percoordinator=True))
            print(f"VERIFIED {len(passed)}/58 "+passed[-1]['group']+'/'+passed[-1]['name'],flush=True)
    for group in ['search','sensitivity']:
        for folder in sorted((OUT/group).iterdir()):
            c=read(folder/'COMPLETE.json');assert all(sha(folder/n)==h for n,h in c['files'].items())
            d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');m=read(folder/'metrics.json')
            near(m['asset_multiple'],d.nav.iloc[-1]/1e6,'compact wealth multiple')
            nav=np.r_[1e6,d.nav.to_numpy()];near(m['max_drawdown'],np.min(nav/np.maximum.accumulate(nav)-1),'compactDD')
            assert int(d.order_count.max())<=read(folder/'CASE.json')['cap']
    assert len(passed)==58
    write(OUT/'VERIFIED.json',dict(passed=True,full_ledgers=passed,ledger_count=58,input_identity_files_unchanged=True,
       feature_cache_verified=True,freeze_sha256=sha(OUT/'FREEZE.json'),virgin2026=False,
       buyingpower_notbroker_certification=True,bankintraday_times_notcertified=True,
       reused_sequential_pass_receipts=True,verification_wrapper_sha256=sha(Path(__file__))))

if __name__=='__main__':main()
