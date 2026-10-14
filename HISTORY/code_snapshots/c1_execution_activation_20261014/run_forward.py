"""One predeclared 2026 diagnostic batch after historical freeze; never select."""
from concurrent.futures import ProcessPoolExecutor,as_completed
import hashlib,multiprocessing,sys
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;PRIOR=ROOT/'c1_forward_corrected_20261013'
sys.path.insert(0,str(OUT));sys.path.insert(0,str(ROOT/'c1_risk_2341_20261014'))
from run_study import read,write,sha,stamp,settings,leaf,initialize,SHARED,storage,metrics
from data import load_panel
from engine_activation import simulate
from execution_policy import Planner,LocalRisk
from risk_rules import causal_features
from engine_cash import performance

def freeze_check():
    frozen=read(OUT/'FREEZE.json')
    for name,h in frozen['code_hashes'].items():assert sha(OUT/name)==h,name
    for name,h in frozen['input_identity']['originals'].items():assert sha(name)==h,name
    assert frozen['loaded2026'] is False
    return frozen

def trim_year(r):
    mask=r['dates']>='2026-01-01'
    out={k:v[mask] if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(mask) else v for k,v in r.items()}
    if r['risk']:out['risk']=[x for x in r['risk'] if x['date']>='2026-01-01']
    out['metrics']=performance(out['dates'],out['nav'],1e6,initial_date='2025-12-31')
    return out

def compute_forward(s):
    folder=OUT/'forward'/leaf(s)
    if (folder/'COMPLETE.json').exists():
        c=read(folder/'COMPLETE.json');assert c['settings']==s
        assert c['freeze_sha256']==sha(OUT/'FREEZE.json')
        assert all(sha(folder/n)==h for n,h in c['files'].items())
        return dict(settings=s,name=leaf(s),folder=str(folder),metrics=read(folder/'metrics_2026.json'),reused=True)
    if folder.exists() and any(folder.iterdir()):raise RuntimeError('Preserve incomplete wallet '+str(folder))
    p=Planner(SHARED['panel']['codes'],s['policy']) if s['policy'] else None
    risk=LocalRisk(SHARED['features'],SHARED['panel']['codes'],s['risk'],offset=2193) if s['risk'] else None
    r=simulate(SHARED['panel'],SHARED['weights'],s['bps']/10000,s['cfg'],SHARED['calendar'],funding=s['funding'],path=s['path'],
               controller=risk,planner=p,record_ledgers=True,allow_forward=True)
    storage.save(r,folder,s);write(folder/'metrics.json',metrics(r))
    pd.DataFrame(r['risk']).to_csv(folder/'risk_daily.csv',index=False)
    trimmed=trim_year(r);m=metrics(trimmed)
    write(folder/'metrics_2026.json',m);write(folder/'annual_returns_2026.json',trimmed['metrics']['annual_returns'])
    pd.read_csv(folder/'daily_account.csv').query("date >= '2026-01-01'").to_csv(folder/'daily_account_2026.csv',index=False)
    write(folder/'CASE.json',s)
    write(folder/'COMPLETE.json',dict(settings=s,freeze_sha256=sha(OUT/'FREEZE.json'),input_identity=read(OUT/'FORWARD_INPUT_IDENTITY.json'),
          completed_at=stamp(),full_ledgers=True,files={x.name:sha(x) for x in folder.iterdir() if x.is_file() and x.name!='COMPLETE.json'}))
    return dict(settings=s,name=leaf(s),folder=str(folder),metrics=m,reused=False)

def main():
    frozen=freeze_check()
    cases=[x['settings'] for x in frozen['selected']+frozen['risk_references']]
    for x in frozen['selected']:
        s=x['settings']
        for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:cases.append(settings(s['cfg'],s['funding'],s['policy'],s['risk'],bps,path))
    cases=list({leaf(s):s for s in cases}.values())
    declaration=dict(cases=cases,initial_capital=1000000,start_mode='fresh_wallet_with2025-12-31quote_anchor',actual_cutoff='2026-10-12',
        observed_sessions=186,not2017to2026cumulative=True,virgin_holdout=False,previously_exposed=True,optimizer=False,retuning=False,
        risk_market_price_warmup='existing historical full causal features;walletrelative20unknown until21prior NAVs',
        selection_locked=sha(OUT/'FREEZE.json'),benchmark='reuse original verified identical 0050 wallet',declared_after_freeze_before_prices=True)
    if (OUT/'FORWARD_DECLARATION.json').exists():assert read(OUT/'FORWARD_DECLARATION.json')==declaration
    else:write(OUT/'FORWARD_DECLARATION.json',declaration)
    # Record identities before reading any 2026 observation in this new round.
    identities=dict(combined_sha256=sha(ROOT/'cache/combined.npz'),targets_file_sha256=sha(PRIOR/'shared_targets.npz'),
        target_values_sha256='55e2dac655eaa1ab373cbc9b8fc6b12bee0ff116646c9aa53de87eee06fc3627',
        feature_source_sha256=sha(ROOT/'c1_risk_2341_20261014/risk_rules.py'),runner_sha256=sha(Path(__file__)),
        freeze_sha256=sha(OUT/'FREEZE.json'),calendar_sha256=sha(PRIOR/'CALENDAR.json'))
    assert identities['combined_sha256']=='c2588ef32909f98aec82ac77d4d013969f060537939bc4c563a104b4667f90d5'
    if (OUT/'FORWARD_INPUT_IDENTITY.json').exists():assert read(OUT/'FORWARD_INPUT_IDENTITY.json')==identities
    else:write(OUT/'FORWARD_INPUT_IDENTITY.json',identities)
    full=load_panel(ROOT/'cache/combined.npz')
    with np.load(PRIOR/'shared_targets.npz',allow_pickle=False) as z:weights=z['targets']
    assert hashlib.sha256(weights.tobytes()).hexdigest()==identities['target_values_sha256']
    assert hashlib.sha256(weights[:2194].tobytes()).hexdigest()==frozen['input_identity']['target_sha']
    assert full['dates'][2193]=='2025-12-31' and full['dates'][-1]=='2026-10-12'
    features=causal_features(full,weights)
    with np.load(ROOT/'c1_risk_2341_20261014/historical_features.npz',allow_pickle=False) as z:
        for k in features:np.testing.assert_equal(features[k][:2194],z[k],err_msg='causal-prefix:'+k)
    panel={k:v if k=='codes' else v[2193:] for k,v in full.items()}
    features={k:v[2193:] for k,v in features.items()};weights=weights[2193:]
    calendar=read(PRIOR/'CALENDAR.json')['dates']
    np.savez_compressed(OUT/'forward_features.npz',**features)
    ident={k:frozen['input_identity'][k] for k in ['panel_sha','target_sha','engine_sha','planner_sha']}
    rows=[]
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn'),initializer=initialize,initargs=(panel,weights,features,calendar,ident)) as pool:
        for future in as_completed([pool.submit(compute_forward,s) for s in cases]):
            rows.append(future.result());write(OUT/'FORWARD_PROGRESS.json',dict(completed=len(rows),total=len(cases),retuning=False))
            s=rows[-1]['settings'];m=rows[-1]['metrics']
            print(f"FORWARD {s['funding']} risk={s['risk'].get('name','none')} {s['bps']}bps {s['path']} return={m['total_return']:.4%}",flush=True)
    benchmark=PRIOR/'history/benchmark0050_10bps'
    completion=read(benchmark/'COMPLETE.json');assert all(sha(benchmark/n)==h for n,h in completion['files'].items())
    verified=read(PRIOR/'VERIFIED.json')
    assert verified['passed']
    write(OUT/'BENCHMARK_FORWARD_REUSE.json',dict(folder=str(benchmark),complete_sha256=sha(benchmark/'COMPLETE.json'),
             verifier_receipt_sha256=sha(PRIOR/'VERIFIED.json'),metrics=read(benchmark/'metrics_2026.json')))
    rows.sort(key=lambda x:x['name']);write(OUT/'FORWARD_ROWS.json',rows)
    pd.DataFrame([dict(name=x['name'],funding=x['settings']['funding'],bps=x['settings']['bps'],path=x['settings']['path'],
         risk=x['settings']['risk'].get('name','none'),**x['metrics']) for x in rows]).to_csv(OUT/'forward_comparison.csv',index=False)
    freeze_check();write(OUT/'FORWARD_COMPLETE.json',dict(completed_at=stamp(),cases=len(rows),actual_cutoff='2026-10-12',
           freeze_sha256=sha(OUT/'FREEZE.json'),retuning=False,virgin_holdout=False,verification_pending=True))

if __name__=='__main__':main()
