"""Only three original-probe F0/H2 continuous historical accounts."""
from pathlib import Path
from datetime import datetime,timezone
import sys,time,argparse
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
import study_cost as cost
from recovery import RecoveryPlanner,SceneController
rt=cost.rt;TASK='c1-h2-20261019';D=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK;NAMES=['RISK_probe','risk_quota6','risk_quota6_original']
def decl():return rt.read(D/'DECLARATION.json')
def sources():
    paths=[Path(__file__),Path(__file__).with_name('recovery.py'),ROOT/'CODE/run_h2.py',ROOT/'CODE/c1_buy_wallet_20261016/hooks.py']
    return dict(cost.sources(),**{p.relative_to(ROOT).as_posix():rt.sha(p) for p in paths})
def references():
    d=decl();assert d['sources']==sources() and d['candidates']==[dict(name=n,params=dict(risk='probe',capital=c)) for n,c in zip(NAMES,['p3','quota6','quota6_original'])]
    assert d['max_new_historical_wallets']==3 and d['bps']==35 and d['path']=='OHLC' and d['forward_simulations']==0 and len(d['references'])==4
    rows=[]
    for x in d['references']:
        p=ROOT/x['folder'];r=rt.read(p/'receipt.json');assert rt.sha(p/'receipt.json')==x['receipt_sha256'] and r['id']==x['id'] and r['bps']==35 and r['period']=='historical' and r['full']
        assert r['fingerprint']['path']=='OHLC' and r['funding']=='preopen'
        for n,h in r['files'].items():assert rt.sha(p/n)==h
        for n,h in r['fingerprint']['sources'].items():assert rt.sha(ROOT/n)==h
        rows.append(dict(r,scenario='F0',name=x['name'],comparison_role='benchmark' if x['name']=='0050' else 'F0',reused=True,folder=x['folder'],cached_wins_vs0050=x['cached_wins_vs0050'],cached_ticket_fill_rate=x['cached_ticket_fill_rate']))
    for x in d['cached_reports'].values():assert rt.sha(ROOT/x['path'])==x['sha256']
    return rows
def run(exp,candidate):
    panel,w,_,cal,_,ids,_=exp.data('historical');settings=exp.catalog['strategies']['preopen']['settings'];parent=next(r for r in decl()['references'] if r['name']==candidate['name'])
    fp=dict(task=TASK,name=candidate['name'],params=candidate['params'],scenario='H2',period='historical',bps=35,funding='preopen',path='OHLC',initial_capital=1000000,sources=sources(),inputs=ids,settings=settings,recipe=exp.baselines['preopen']['recipe'],f0=parent,declaration_sha256=rt.sha(D/'DECLARATION.json'))
    key=cost.digest(fp)[:24];folder=OUT/key
    if (folder/'receipt.json').exists():
        row=rt.read(folder/'receipt.json');assert row['fingerprint']==fp
        for n,h in row['files'].items():assert rt.sha(folder/n)==h
        print('REUSE',candidate['name'],key,flush=True);return row
    if folder.exists() and any(folder.iterdir()):raise ValueError('preserve incomplete wallet and diagnose')
    begin=time.monotonic();c=SceneController(exp.make_controller('preopen','INTEGRATE',candidate['params'],'historical'),len(panel['codes']));p=RecoveryPlanner(exp.make_planner('preopen','INTEGRATE',candidate['params'],'historical'),c)
    result=rt.simulate(panel,w,.0035,settings['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=c,planner=p,record_ledgers=True,allow_forward=False)
    m=rt.ledger_storage.metric(result);assert m['max_daily_orders']<=15 and m['minimum_projected_balance']>=-1e-5
    folder.mkdir(parents=True);rt.save_result(result,folder,fp,'historical');pd.DataFrame(result['risk']).to_csv(folder/'controller_daily.csv',index=False);pd.DataFrame(p.diagnostics).to_csv(folder/'planner_daily.csv',index=False);pd.DataFrame(p.events).to_csv(folder/'recovery_events.csv.gz',index=False)
    row=dict(id=key,name=candidate['name'],params=candidate['params'],scenario='H2',period='historical',bps=35,funding='preopen',full=True,folder=folder.relative_to(ROOT).as_posix(),fingerprint=fp,metrics=m,multiple=m['asset_multiple'],annual=result['metrics']['annual_returns'],seconds=time.monotonic()-begin,reused=False,files={x.name:rt.sha(x) for x in folder.iterdir() if x.is_file()})
    rt.write(folder/'receipt.json',row);print('DONE',row['name'],round(row['multiple'],9),round(row['seconds'],2),flush=True)
    with (D/'TASK.md').open('a',encoding='utf8',newline='') as f:f.write(f"\nHistoricalH2 {row['name']} complete {row['multiple']:.9f}x, receipt{key}; no oldwallet/2026 replay.\n")
    return row
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['historical'],default='historical');ap.parse_args();references();OUT.mkdir(parents=True,exist_ok=True);exp=cost.old.Experiment();rows=[]
    for candidate in decl()['candidates']:rows.append(run(exp,candidate));rt.write(OUT/'HISTORICAL.json',rows)
    assert len(rows)==3 and '2026' not in exp.inputs
    rt.write(OUT/'HISTORICAL_FREEZE.json',dict(task=TASK,utc=datetime.now(timezone.utc).isoformat(),sources=sources(),declaration_sha256=rt.sha(D/'DECLARATION.json'),historical_index_sha256=rt.sha(OUT/'HISTORICAL.json'),new_historical_wallets=3,forward_loaded=False,forward_simulations=0,existing_2026_exposed=True,new_unseen_observations=0,strategy_selection_changed=False))
    print('COMPLETE3 historicalH2',flush=True)
if __name__=='__main__':main()
