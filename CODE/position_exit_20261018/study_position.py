"""At most three historical X_local wallets, fixed before any new result."""
from pathlib import Path
from datetime import datetime,timezone
import sys,time,json,argparse,shutil
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
import study_state as prior
from local_exit import PositionController,PositionPlanner,guard_baseline
from state_execution import choose
rt=prior.rt;TASK='c1-position-exit-confirmation-20261018';D=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
NAMES=['RISK_probe','risk_quota6','risk_quota6_original']
def decl():return rt.read(D/'DECLARATION.json')
def sources():
    return dict(prior.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in [Path(__file__),Path(__file__).with_name('local_exit.py'),ROOT/'CODE/run_position_exit.py',ROOT/'CODE/src/signals.py',ROOT/'CODE/c1_independent_cash/signals_cash.py']})
def refs(period):
    rows=[]
    for r in decl()['references']:
        if r['period']!=period:continue
        folder=ROOT/r['folder'];assert rt.sha(folder/'receipt.json')==r['receipt_sha256']
        row=rt.read(folder/'receipt.json')
        for n,h in row['files'].items():assert rt.sha(folder/n)==h,(folder,n)
        rows.append(dict(row,name=r['name'],scenario=r['scenario'],period=period,folder=r['folder'],reused=True))
    return rows
def shared(exp,period,cache):
    if period not in cache:
        panel,w,_,cal,_,ids,_=exp.data(period);full,f,offset,_=exp.features(period)
        assert np.array_equal(full['dates'][offset:],panel['dates'])
        b=guard_baseline(full);assert np.allclose(b['index'],f['index'],rtol=1e-12,atol=1e-12,equal_nan=True)
        cache[period]=(panel,w,cal,ids,full,f,offset,b)
    return cache[period]
def run(exp,candidate,period,cache):
    panel,w,cal,ids,full,f,offset,b=shared(exp,period,cache);settings=exp.catalog['strategies']['preopen']['settings'];cfg=settings['cfg']
    expected=dict(family='mixture',mixture='m10_20_60',lookback=60,trend=60,market_trend=60,price_min=5.,liquidity_min=20e6,revenue='i1_i2',activity='none',lifecycle='buffer3_fixed',refill='partial')
    assert all(cfg[k]==v for k,v in expected.items()),'unknown core path; do not guess exit provenance'
    recipe=exp.baselines['preopen']['recipe'];assert recipe['kind']=='dynamic' and recipe['source']=='core_market' and recipe['long']=={'power':1.25}
    fp=dict(task=TASK,name=candidate['name'],params=candidate['params'],scenario='X_local',period=period,bps=35,funding='preopen',path='OHLC',initial_capital=1000000,sources=sources(),inputs=ids,settings=settings,recipe=recipe,declaration_sha256=rt.sha(D/'DECLARATION.json'))
    key=prior.cost.digest(fp)[:24];folder=OUT/key
    if (folder/'receipt.json').exists():
        row=rt.read(folder/'receipt.json');assert row['fingerprint']==fp
        for n,h in row['files'].items():assert rt.sha(folder/n)==h
        print('REUSE',candidate['name'],period,key,flush=True);return row
    if folder.exists() and any(folder.iterdir()):raise ValueError('preserve incomplete wallet and diagnose')
    start=time.monotonic();c=PositionController(exp.make_controller('preopen','INTEGRATE',candidate['params'],period),f,panel['codes'],full,b,offset)
    p=PositionPlanner(exp.make_planner('preopen','INTEGRATE',candidate['params'],period),c)
    r=rt.simulate(panel,w,.0035,cfg,cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=c,planner=p,record_ledgers=True,allow_forward=period=='2026')
    if period=='2026':r=rt.trim_year(r)
    m=rt.ledger_storage.metric(r);assert m['max_daily_orders']<=15 and m['minimum_projected_balance']>=-1e-5
    folder.mkdir(parents=True);rt.save_result(r,folder,fp,period);prior.save_audit(r,p,folder,panel)
    pd.DataFrame(p.events).to_csv(folder/'position_exit_events.csv.gz',index=False)
    row=dict(id=key,name=candidate['name'],params=candidate['params'],scenario='X_local',period=period,bps=35,funding='preopen',full=True,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=m,multiple=m['asset_multiple'],annual=r['metrics']['annual_returns'],seconds=time.monotonic()-start,reused=False,files={x.name:rt.sha(x) for x in folder.iterdir() if x.is_file()})
    rt.write(folder/'receipt.json',row);print('DONE',row['name'],period,round(row['multiple'],9),round(row['seconds'],2),'deferred',int(sum(x['deferred'] for x in p.events)),flush=True)
    with (D/'TASK.md').open('a',encoding='utf-8',newline='') as out:out.write(f"\nNew {period} {row['name']} complete {row['multiple']:.9f}x, receipt{key}; original guards and Controller intact.\n")
    return row
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical','2026'],required=True);args=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    period=args.phase;rows=[];exp=prior.cost.old.Experiment();cache={};reference=refs(period)
    if period=='historical':
        for c in decl()['candidates']:
            rows.append(run(exp,c,period,cache));rt.write(OUT/'HISTORICAL.json',rows)
        assert '2026' not in exp.inputs and len(rows)==3
        bm=next(r for r in reference if r['name']=='0050')['annual'];selected=[choose([next(r for r in reference if r['name']==n and r['scenario']=='F0'),next(r for r in rows if r['name']==n)],bm) for n in NAMES]
        rt.write(OUT/'HISTORICAL_FREEZE.json',dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),sources=sources(),declaration_sha256=rt.sha(D/'DECLARATION.json'),historical_index_sha256=rt.sha(OUT/'HISTORICAL.json'),selections=selected,benchmark=bm,forward_loaded=False,existing_2026_exposed=True,new_unseen_observations=0))
        print('FROZEN',[(r['name'],r['scenario'],round(r['multiple'],6)) for r in selected],flush=True)
    else:
        frozen=rt.read(OUT/'HISTORICAL_FREEZE.json');assert frozen['sources']==sources() and frozen['declaration_sha256']==rt.sha(D/'DECLARATION.json') and frozen['historical_index_sha256']==rt.sha(OUT/'HISTORICAL.json')
        for r in frozen['selections']:
            rows.append(run(exp,next(c for c in decl()['candidates'] if c['name']==r['name']),period,cache) if r['scenario']=='X_local' else next(x for x in reference if x['name']==r['name'] and x['scenario']=='F0'))
            rt.write(OUT/'FORWARD_DIAGNOSTIC.json',rows)
        print('FORWARD DIAGNOSTIC',[(r['name'],r['scenario'],round(r['multiple'],6)) for r in rows],flush=True)
if __name__=='__main__':main()
