"""Reuse independent mathematical replay; checkpoint each complete wallet."""
from concurrent.futures import ProcessPoolExecutor,as_completed
import hashlib,multiprocessing,sys
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;PRIOR=ROOT/'c1_risk_2341_20261014'
sys.path.insert(0,str(PRIOR));sys.path.insert(0,str(OUT))
from run_study import read,write,sha,stamp
from run_forward import freeze_check
from data import load_panel
from verify_ledgers import verify_case,near
DATA={}

def init(hist,forward,cal,fcal):
    DATA.update(hist=hist,forward=forward,cal=cal,fcal=fcal)
    for p in [hist,forward]:
        for a in p.values():a.setflags(write=False)

def task(job):
    group,folder,s=job
    cfg=s.get('cfg',{});case=dict(name=folder.name,integer=True,cost_bps=s.get('bps',10),funding=s['funding'],path=s.get('path','OHLC'),cap=s.get('cap',cfg.get('max_orders')))
    r=verify_case(case,DATA['forward'] if group=='forward' else DATA['hist'],DATA['fcal'] if group=='forward' else DATA['cal'],folder)
    d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
    near(d.primary_buy_reservation+d.parking_buy_reservation,d.planned_buy_commitment,'separate pre-open reservations')
    near(d.unreserved_buying_power_preopen,np.maximum(0,d.confirmed_buying_power_preopen-d.planned_buy_commitment),'unreserved cash')
    assert (d.planned_buy_commitment<=d.confirmed_buying_power_preopen+2e-5).all()
    if group=='forward':
        m=read(folder/'metrics_2026.json');y=d[d.date>='2026-01-01'];path=np.r_[1e6,y.nav]
        rr=path[1:]/path[:-1]-1
        near(m['asset_multiple'],path[-1]/1e6,'2026 standalone multiple')
        near(m['max_drawdown'],np.min(path/np.maximum.accumulate(path)-1),'2026 DD')
        near(m['annualized_volatility'],np.std(rr,ddof=1)*np.sqrt(252),'2026 volatility')
        near(m['sharpe'],np.mean(rr)/np.std(rr,ddof=1)*np.sqrt(252),'2026 Sharpe')
        near(m['mean_unreserved_buying_power_fraction'],np.mean(y.unreserved_buying_power_preopen/np.r_[1e6,y.nav[:-1]]),'2026 free buying power')
        assert len(y)==186 and y.date.iloc[-1]=='2026-10-12'
    r.update(group=group,complete_sha256=sha(folder/'COMPLETE.json'),verifier_sha256=sha(PRIOR/'verify_ledgers.py'),wrapper_sha256=sha(Path(__file__)))
    return r

def main():
    frozen=freeze_check();assert read(OUT/'FORWARD_COMPLETE.json')['retuning'] is False
    hist=load_panel(ROOT/'cache/history_ca_aligned.npz');forward=load_panel(ROOT/'c1_forward_corrected_20261013/evaluation_panel.npz')
    cal=read(ROOT/'c1_corrected_20261013/CALENDAR.json')['dates'];fcal=read(ROOT/'c1_forward_corrected_20261013/CALENDAR.json')['dates']
    checkpoint=OUT/'VERIFICATION_CHECKPOINT.json';passed=read(checkpoint)['passed'] if checkpoint.exists() else []
    jobs=[];done={(x['group'],x['name']):x for x in passed}
    for group in ['published','rolling','forward']:
        for folder in sorted((OUT/group).iterdir()):
            if not (folder/'COMPLETE.json').exists():continue
            c=read(folder/'COMPLETE.json');assert all(sha(folder/n)==h for n,h in c['files'].items())
            if (group,folder.name) in done:
                r=done[group,folder.name];assert r['complete_sha256']==sha(folder/'COMPLETE.json')
                assert r['verifier_sha256']==sha(PRIOR/'verify_ledgers.py') and r['wrapper_sha256']==sha(Path(__file__))
            else:jobs.append((group,folder,read(folder/'CASE.json')))
    expected=len(passed)+len(jobs);assert expected==22,expected
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn'),initializer=init,initargs=(hist,forward,cal,fcal)) as pool:
        for future in as_completed([pool.submit(task,j) for j in jobs]):
            passed.append(future.result());write(checkpoint,dict(passed=passed,total=expected))
            print(f"VERIFIED {len(passed)}/{expected} {passed[-1]['group']}/{passed[-1]['name']}",flush=True)
    compact=[]
    for group in ['search','sensitivity']:
        for folder in sorted((OUT/group).iterdir()):
            if not (folder/'COMPLETE.json').exists():continue
            c=read(folder/'COMPLETE.json');assert all(sha(folder/n)==h for n,h in c['files'].items())
            s=read(folder/'CASE.json');d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');m=read(folder/'metrics.json')
            path=np.r_[1e6,d.nav];rr=path[1:]/path[:-1]-1
            near(m['asset_multiple'],path[-1]/1e6,'compact wealth');near(m['max_drawdown'],np.min(path/np.maximum.accumulate(path)-1),'compact MDD')
            near(m['annualized_volatility'],np.std(rr,ddof=1)*np.sqrt(252),'compact volatility')
            assert int(d.order_count.max())<=s['cfg']['max_orders'] and d.date.iloc[-1]=='2025-12-31'
            compact.append(dict(group=group,name=folder.name,complete_sha256=sha(folder/'COMPLETE.json'),wealth_and_DD_from_saved_NAV=True))
    # Original benchmark records are reused, not recomputed or silently replaced.
    b=ROOT/'c1_corrected_20261013/history/benchmark0050_10bps'
    bc=read(b/'COMPLETE.json');assert all(sha(b/n)==h for n,h in bc['files'].items())
    assert read(ROOT/'c1_corrected_20261013/VERIFIED.json')['passed']
    write(OUT/'BENCHMARK_HISTORY_REUSE.json',dict(folder=str(b),complete_sha256=sha(b/'COMPLETE.json'),
        verified_sha256=sha(ROOT/'c1_corrected_20261013/VERIFIED.json'),metrics=read(b/'metrics.json')))
    bf=read(OUT/'BENCHMARK_FORWARD_REUSE.json');assert sha(Path(bf['folder'])/'COMPLETE.json')==bf['complete_sha256']
    freeze_check();write(OUT/'VERIFIED.json',dict(passed=True,completed_at=stamp(),ledger_count=expected,full_ledgers=passed,
         compact_cases=compact,compact_scope='record hash and savedNAV KPIs, not order replay',freeze_sha256=sha(OUT/'FREEZE.json'),
         borrowed_verifier_sha256=sha(PRIOR/'verify_ledgers.py'),wrapper_sha256=sha(Path(__file__)),
         broker_contract_or_intraday_bank_timing_certified=False,corporate_entitlements_certified=False,virgin2026=False))

if __name__=='__main__':main()
