"""Frozen rules only.2026 already exposed; no selection from forward outcomes."""
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;BASE=ROOT/'c1_corrected_20261013';FORWARD=ROOT/'c1_forward_corrected_20261013'
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(BASE))
sys.path.insert(0,str(OUT))
from data import load_panel,sha
from engine_risk import simulate
from risk_rules import Controller,causal_features
from run_research import read,write,recipes,name,full_save
from engine_cash import performance
import run_c1 as storage
storage.OUT=OUT

def declared_jobs(frozen):
    jobs=[];excluded=[]
    for row in frozen['selected']:
        if row['recipe']['kind'].startswith('g'):
            excluded.append(dict(name=row['name'],reason='no2026G;do not fillGREEN or claimallcashvalidation'))
        else:jobs.append(dict(recipe=row['recipe'],funding=row['funding'],cap=row['cap'],budget=row['budget'],execution=row['execution'],role='historical_selected'))
    # All nonG stage23/4 are a predeclared diagnostic batch; NONE promoted using2026.
    a,b=recipes()
    for recipe in a[3:]+b:
        for funding in ['preopen','settled']:
            jobs.append(dict(recipe=recipe,funding=funding,cap=15,budget=8,execution='original',role='fixed_risk_diagnostic'))
    # Compare the best noG setting from each historical pool if its overall winner needs missingG.
    rows=read(OUT/'STAGE1_ROWS.json')
    for row in frozen['selected']:
        if row['recipe']['kind'].startswith('g'):
            pool=[x for x in rows if x['funding']==row['funding'] and x['cap']==row['cap'] and not x['recipe']['kind'].startswith('g')]
            best=sorted(pool,key=lambda x:(-x['asset_multiple'],x['name']))[0]
            jobs.append(dict(recipe=best['recipe'],funding=best['funding'],cap=best['cap'],budget=best['budget'],execution=best['execution'],role='historical_noG_alternative_NOT_Gfallback'))
    unique={name(x['recipe'],x['funding'],x['cap'],x['budget'],x['execution']):x for x in jobs}
    return dict(jobs=list(unique.values()),unavailable_G=excluded,selection_frozen_sha256=sha(OUT/'FREEZE.json'),
        initial_capital=1000000,year='2026singleyearfreshwallet',cutoff='2026-10-12',virgin_holdout=False,
        optimization=False,revenue='existingexpiredrevenuebecomesneutral;no2026newvintages',warmup='2025-12-31zero-positionanchor;historicalsignalswarmup')

def main():
    freeze=read(OUT/'FREEZE.json')
    for file,h in freeze['code_hashes'].items():assert sha(OUT/file)==h,file
    declaration=declared_jobs(freeze)
    if (OUT/'FORWARD_DECLARATION.json').exists():assert read(OUT/'FORWARD_DECLARATION.json')==declaration
    else:write(OUT/'FORWARD_DECLARATION.json',declaration)
    # The plan and named jobs are saved before the first2026 price read in this research version.
    p=load_panel(ROOT/'cache/combined.npz')
    with np.load(FORWARD/'shared_targets.npz',allow_pickle=False) as z:w=z['targets']
    assert hashlib.sha256(w[:2194].tobytes()).hexdigest()==read(OUT/'INPUT_IDENTITY.json')['target_sha256']
    assert str(p['dates'][-1])=='2026-10-12'
    f=causal_features(p,w);s=2193
    p={k:v if k=='codes' else v[s:] for k,v in p.items()};w=w[s:];f={k:v[s:] for k,v in f.items()}
    assert p['dates'][0]=='2025-12-31';g=np.zeros(len(w));known=np.zeros(len(w),dtype=bool)
    cal=read(FORWARD/'CALENDAR.json')['dates'];cfg=read(BASE/'C1_FIXED_RULE.json')['signal_config']
    rows=[]
    for job in declaration['jobs']:
        recipe=job['recipe'];n=name(recipe,job['funding'],job['cap'],job['budget'],job['execution']);folder=OUT/'forward'/n
        if (folder/'COMPLETE.json').exists():
            c=read(folder/'COMPLETE.json');assert all(sha(folder/x)==h for x,h in c['files'].items());m=read(folder/'metrics_2026.json')
        else:
            r=simulate(p,w,.001,dict(cfg,max_orders=job['cap'],action_budget=job['budget']),cal,
                funding=job['funding'],controller=Controller(f,p['codes'],dict(recipe,execution=job['execution']),g,known,feature_offset=s),allow_forward=True)
            full_save(r,folder,dict(**job,period='2026'))
            mask=r['dates']>='2026-01-01'
            trim={k:v[mask] if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(mask) else v for k,v in r.items()}
            trim['metrics']=performance(trim['dates'],trim['nav'],1e6,initial_date='2025-12-31')
            trim['risk']=r['risk'][1:]
            from run_research import result_metrics
            m=result_metrics(trim);write(folder/'metrics_2026.json',m)
            pd.read_csv(folder/'daily_account.csv').query("date >= '2026-01-01'").to_csv(folder/'daily_account_2026.csv',index=False)
            write(folder/'annual_returns_2026.json',trim['metrics']['annual_returns'])
            write(folder/'COMPLETE.json',dict(case=job,files={x.name:sha(x) for x in folder.iterdir() if x.is_file() and x.name!='COMPLETE.json'}))
            print(f"2026 {n}: {m['total_return']:.2%} DD={m['max_drawdown']:.2%}",flush=True)
        rows.append(dict(name=n,**job,**m))
    pd.DataFrame([{k:v for k,v in r.items() if k!='recipe'} for r in rows]).to_csv(OUT/'diagnostic_2026_comparison.csv',index=False)
    write(OUT/'FORWARD_COMPLETE.json',dict(cases=len(rows),cutoff='2026-10-12',retuning=False,unavailable_G=declaration['unavailable_G'],virgin_holdout=False))
    for file,h in freeze['code_hashes'].items():assert sha(OUT/file)==h,file

if __name__=='__main__':main()
