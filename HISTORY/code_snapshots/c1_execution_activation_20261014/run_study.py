"""Historical-only execution/activation study. Shared inputs, resumable cases."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from datetime import datetime,timezone
import argparse,hashlib,itertools,json,multiprocessing,sys,time
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;BASE=ROOT/'c1_corrected_20261013';PREVIOUS=ROOT/'c1_risk_2341_20261014'
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(BASE));sys.path.insert(0,str(OUT))
from data import load_panel,sha
from engine_activation import simulate
from execution_policy import Planner,LocalRisk
import run_c1 as storage
storage.OUT=OUT
read=storage.read;write=storage.write
SHARED={}

def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def stamp():return datetime.now(timezone.utc).isoformat()
def basecfg():return read(BASE/'C1_FIXED_RULE.json')['signal_config']
def settings(cfg,funding,policy=None,risk=None,bps=10,path='OHLC'):
    cfg={k:v for k,v in cfg.items() if k!='id'}
    return dict(cfg=cfg,funding=funding,policy=policy or {},risk=risk or {},bps=bps,path=path)
def leaf(s):return hashlib.sha256(canonical(s).encode()).hexdigest()[:24]
def old_key(cfg,funding,bps=10,path='OHLC'):
    return canonical(dict(config={k:v for k,v in cfg.items() if k!='id'},funding=funding,path=path,fee_bps=bps,integer=True,
        odd_lots=True,overlay_family='baseline',target_blend0050=0.,target_sha256=SHARED['target_sha'],historical_panel_sha256=SHARED['panel_sha']))

def initialize(panel,weights,features,calendar,ident):
    SHARED.update(panel=panel,weights=weights,features=features,calendar=calendar,**ident)
    for v in panel.values():v.setflags(write=False)
    weights.setflags(write=False)
    for v in features.values():v.setflags(write=False)

def load_inputs():
    ident=read(BASE/'INPUT_IDENTITY.json');p=load_panel(ROOT/'cache/history_ca_aligned.npz')
    assert str(p['dates'][-1])=='2025-12-31'
    with np.load(ident['target_source'],allow_pickle=False) as z:w=z['targets']
    assert hashlib.sha256(w.tobytes()).hexdigest()==ident['target_sha256']
    with np.load(PREVIOUS/'historical_features.npz',allow_pickle=False) as z:f=dict(z)
    for k,h in read(PREVIOUS/'FEATURE_CACHE.json')['array_hashes'].items():assert hashlib.sha256(f[k].tobytes()).hexdigest()==h
    identity=dict(target_sha=ident['target_sha256'],panel_sha=sha(ROOT/'cache/history_ca_aligned.npz'),
       engine_sha=sha(OUT/'engine_activation.py'),planner_sha=sha(OUT/'execution_policy.py'))
    assert identity['panel_sha']==ident['historical_panel_sha256']
    calendar=read(BASE/'CALENDAR.json')['dates'];initialize(p,w,f,calendar,identity)
    return p,w,f,calendar,identity

def metrics(r):
    m=storage.metric(r)
    if 'confirmed_buying_power_preopen' in r:
        prior=np.r_[r['initial_nav'],r['nav'][:-1]]
        m.update(mean_confirmed_buying_power_fraction=float(np.mean(r['confirmed_buying_power_preopen']/prior)),
             mean_unreserved_buying_power_fraction=float(np.mean(r['unreserved_buying_power_preopen']/prior)),
             parking_buy_reservation_total=float(r['parking_buy_reservation'].sum()),parking_release_intents=int(r['parking_sell_intents'].sum()),
             mean_etf_parking_weight=float(np.mean(r['parking_value']/r['nav'])))
    if r['risk']:
        d=pd.DataFrame(r['risk']);m.update(risk_days=int(d.risk_active.sum()),mean_target_exposure=float(d.target_exposure.mean()),
            exposure_above_target10pct_days=int((r['exposure']-d.target_exposure>.10).sum()))
    return m

def save_compact(r,folder,s):
    folder.mkdir(parents=True,exist_ok=True)
    daily=pd.DataFrame({k:v for k,v in r.items() if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(r['dates'])}).rename(columns={'dates':'date','count':'holding_count'})
    daily.to_csv(folder/'daily_account.csv',index=False)
    pd.DataFrame(r['risk']).to_csv(folder/'risk_daily.csv',index=False)
    pd.DataFrame(list(r['stock_contribution'].items()),columns=['code','net_pnl']).sort_values('net_pnl',ascending=False).to_csv(folder/'stock_attribution.csv',index=False)
    m=metrics(r);write(folder/'metrics.json',m);write(folder/'annual_returns.json',r['metrics']['annual_returns']);write(folder/'drawdown_episodes.json',r['metrics']['drawdown_episodes'])
    write(folder/'CASE.json',s)
    write(folder/'COMPLETE.json',dict(settings=s,input_identity={k:SHARED[k] for k in ['panel_sha','target_sha','engine_sha','planner_sha']},
        full_ledgers=False,completed_at=stamp(),files={x.name:sha(x) for x in folder.iterdir() if x.is_file() and x.name!='COMPLETE.json'}))
    return m

def compute(job):
    s,full,group=job;folder=OUT/group/leaf(s)
    if (folder/'COMPLETE.json').exists():
        c=read(folder/'COMPLETE.json');assert c['settings']==s
        assert all(sha(folder/n)==h for n,h in c['files'].items())
        for k in ['panel_sha','target_sha','engine_sha']:assert c['input_identity'][k]==SHARED[k],k
        if s['policy'] or s['risk']:assert c['input_identity']['planner_sha']==SHARED['planner_sha']
        return dict(settings=s,name=leaf(s),folder=str(folder),metrics=read(folder/'metrics.json'),reused=True,full=full)
    if folder.exists() and any(folder.iterdir()):raise RuntimeError('Preserve incomplete case '+str(folder))
    c=dict(s['cfg']);p=Planner(SHARED['panel']['codes'],s['policy']) if s['policy'] else None
    risk=LocalRisk(SHARED['features'],SHARED['panel']['codes'],s['risk']) if s['risk'] else None
    r=simulate(SHARED['panel'],SHARED['weights'],s['bps']/10000,c,SHARED['calendar'],funding=s['funding'],path=s['path'],controller=risk,planner=p,record_ledgers=full)
    if full:
        folder.mkdir(parents=True,exist_ok=True);storage.save(r,folder,s)
        pd.DataFrame(r['risk']).to_csv(folder/'risk_daily.csv',index=False)
        m=metrics(r);write(folder/'metrics.json',m);write(folder/'CASE.json',s)
        write(folder/'COMPLETE.json',dict(settings=s,input_identity={k:SHARED[k] for k in ['panel_sha','target_sha','engine_sha','planner_sha']},full_ledgers=True,
             completed_at=stamp(),files={x.name:sha(x) for x in folder.iterdir() if x.is_file() and x.name!='COMPLETE.json'}))
    else:m=save_compact(r,folder,s)
    return dict(settings=s,name=leaf(s),folder=str(folder),metrics=m,reused=False,full=full)

def old_catalog():
    index={}
    for x in read(OUT/'REUSE_CATALOG.json')['entries']:
        if x['target_identity']['equals_frozen_original'] and x['panel_identity']['equals_frozen_historical']:
            index[canonical(x['signature_data'])]=x
    return index

def run_batch(pool,items,stage,full=False,group='search',reuse_old=True):
    items=list({leaf(s):s for s in items}.values());write(OUT/f'{stage}_JOBS.json',dict(stage=stage,cases=items,historical_only=True,declared_at=stamp()))
    catalog=old_catalog();rows=[];pending=[]
    for s in items:
        source=catalog.get(old_key(s['cfg'],s['funding'],s['bps'],s['path'])) if reuse_old and not s['policy'] and not s['risk'] else None
        if source and (not full or source['full_ledgers_available']):
            folder=Path(source['original_folder']);assert folder.exists()
            assert sha(folder/'COMPLETE.json')==source['complete_sha256']
            assert sha(folder/'metrics.json')==source['metrics_sha256']
            rows.append(dict(settings=s,name=leaf(s),folder=str(folder),metrics=source['metric'],reused=True,full=source['full_ledgers_available'],existing_source=True))
        else:pending.append((s,full,group))
    # Completed OWN cases are also reused by compute; no repeat simulation.
    futures={pool.submit(compute,job):job for job in pending}
    for future in as_completed(futures):
        try:rows.append(future.result())
        except Exception as e:
            write(OUT/'FAILED.json',dict(stage=stage,error=repr(e),job=futures[future],completed=[x['name'] for x in rows]))
            for f in futures:f.cancel()
            raise
        write(OUT/'PROGRESS.json',dict(stage=stage,completed=len(rows),total=len(items),last=rows[-1]['name'],loaded2026=False))
        if len(rows)%12==0 or len(rows)==len(items):print(f"{stage} {len(rows)}/{len(items)} best={max(x['metrics']['asset_multiple'] for x in rows):.3f}x",flush=True)
    rows.sort(key=lambda x:x['name']);write(OUT/f'{stage}_ROWS.json',rows)
    pd.DataFrame([dict(name=x['name'],funding=x['settings']['funding'],cap=x['settings']['cfg']['max_orders'],budget=x['settings']['cfg']['action_budget'],
                       buy_band=x['settings']['cfg']['execution_buy_band'],sell_band=x['settings']['cfg']['execution_sell_band'],priority=x['settings']['cfg']['priority'],
                       buy_min_error=x['settings']['cfg']['buy_min_error'],sell_min_error=x['settings']['cfg']['sell_min_error'],**x['metrics']) for x in rows]).to_csv(OUT/f'{stage}_comparison.csv',index=False)
    return rows

def top(rows,funding,allow,number=1):
    pool=[x for x in rows if x['settings']['funding']==funding and x['settings']['cfg']['max_orders']<=allow]
    return sorted(pool,key=lambda x:(-x['metrics']['asset_multiple'],x['name']))[:number]

def coarse():
    rows=[];base=basecfg()
    for mode,cap in itertools.product(['preopen','settled'],[15,20,25,30]):
        budgets=sorted({8,10,13,int(np.ceil(cap/2)),cap})
        for budget,buy,sell,priority,gate in itertools.product(budgets,[.99,1.],[1.,1.02],['balanced','sell_first'],['original','wide']):
            cfg=dict(base,max_orders=cap,action_budget=budget,execution_buy_band=buy,execution_sell_band=sell,priority=priority,
                     buy_min_error=.02 if gate=='original' else .04,sell_min_error=.01 if gate=='original' else .02)
            rows.append(settings(cfg,mode))
    return rows

def refine(rows):
    out=[]
    for mode,cap in itertools.product(['preopen','settled'],[15,20,25,30]):
        for x in top(rows,mode,cap,3):
            s=x['settings'];base=s['cfg'];buys=sorted({base['execution_buy_band'],base['execution_buy_band']-.005,base['execution_buy_band']+.005})
            sells=sorted({base['execution_sell_band'],base['execution_sell_band']-.005,base['execution_sell_band']+.005})
            for buy,sell in itertools.product(buys,sells):
                out.append(settings(dict(base,execution_buy_band=round(buy,3),execution_sell_band=round(sell,3)),mode))
    return out

def cash_cases(rows):
    policies=[{},dict(exit_first=True,exit_band=1.),dict(exit_first=True,exit_band=.99),
        dict(exit_first=True,exit_band=1.,stable_gate=.03),dict(exit_first=True,exit_band=.99,stable_gate=.04)]
    for max_,buffer in itertools.product([.1,.2],[0.,.02]):
        policies.append(dict(exit_first=True,exit_band=1.,stable_gate=.03,parking_max=max_,parking_buffer=buffer,parking_buy_band=1.))
    out=[]
    for mode,cap in itertools.product(['preopen','settled'],[15,20,25,30]):
        for x in top(rows,mode,cap,2):
            for policy in policies:out.append(settings(x['settings']['cfg'],mode,policy))
    return out

def local_risk_cases(rows):
    recipes=[dict(name='price_light',cut=.75,severe_cut=.5,confirmation=2,reentry_step=.25),
       dict(name='price_mid',cut=.5,severe_cut=.25,confirmation=2,reentry_step=.25),
       dict(name='local_lowvol_light',cut=.75,severe_cut=.5,confirmation=2,reentry_step=.25,lowvol=True,etf_mix=.25),
       dict(name='local_lowvol_mid',cut=.5,severe_cut=.25,confirmation=3,reentry_step=.25,lowvol=True,etf_mix=.5)]
    out=[]
    for mode,cap in itertools.product(['preopen','settled'],[15,20,25,30]):
        x=top(rows,mode,cap)[0]
        for recipe in recipes:out.append(settings(x['settings']['cfg'],mode,x['settings']['policy'],recipe))
    return out

def declaration():
    return dict(primary_period='2017-01-03..2025-12-31',initial_capital=1000000,cost_bps=10,path='OHLC',funding=['preopen','settled'],caps=[15,20,25,30],
      coarse='fulljoint:budget unique8/10/13/ceil(cap/2)/cap;BUY.99/1.0;SELL1.0/1.02;balanced/sell_first;NAV error gates2/1pct or4/2pct',
      refine='top3 per funding/allowedcap historical only:each BUY/SELL existing+-0.005, dedup; no2026seed',
      cash='top2 per funding/allowedcap:9fixed policies incl original/exit-first/exit-onlyband1/.99/stablegates/ETFparking10,20pct withbuffer0,2pct',
      risk='bestexecutionperfunding/allowedcap:4fixed local-only recipes; normalC1unchanged',
      rolling='common declared historical grid, annualchooseprior-yearprefixNAV, singlecontinuouswallet; fullperiod hypothesis exploration disclosed',
      choice='highesthistoricalasset_multiple;widerallowancecanretainnarrowoperationalcap',
      forward='freeze before2026price read;onefixedalready-exposeddiagnosticbatchthrough2026-10-12',
      reference='old219.644923and216.276017included,compatiblecasesreused;0050sameaccount/cost',new_raw_acquisition=False)

def regression():
    catalog=read(OUT/'REUSE_CATALOG.json')['entries']
    anchors=[]
    for goal in [219.64492279621692,216.27601660394296,97.392500]:
        x=min(catalog,key=lambda e:abs(e['metric']['asset_multiple']-goal));anchors.append(x)
    proofs=[]
    for x in anchors:
        cfg=x['actual_executable_config'];r=simulate(SHARED['panel'],SHARED['weights'],.001,cfg,SHARED['calendar'],funding=x['funding'],record_ledgers=False)
        d=pd.read_csv(Path(x['original_folder'])/'daily_account.csv',float_precision='round_trip')
        for k in ['nav','cash','bank_cash','fees','order_count','fill_count']:
            np.testing.assert_allclose(r[k],d[k],rtol=2e-15,atol=1e-7,err_msg=k)
        proofs.append(dict(folder=x['original_folder'],asset_multiple=r['metrics']['asset_multiple'],daily_exact_csv_tolerance='2e-15/1e-7'))
        print('DEFAULT ENGINE REGRESSION PASS '+str(r['metrics']['asset_multiple']),flush=True)
    write(OUT/'ENGINE_EQUIVALENCE.json',dict(passed=True,anchors=proofs,new_default_preserves_oldpolicy=True))

def main():
    a=argparse.ArgumentParser();a.add_argument('--phase',choices=['history','publish','regression'],default='history');args=a.parse_args()
    decl=declaration()
    if (OUT/'DECLARATION.json').exists():assert read(OUT/'DECLARATION.json')==decl
    else:write(OUT/'DECLARATION.json',decl)
    p,w,f,cal,ident=load_inputs()
    inputid=dict(**ident,existing_catalog_sha256=sha(OUT/'REUSE_CATALOG.json'),originals={str(x):sha(x) for x in [BASE/'C1_FIXED_RULE.json',PREVIOUS/'FREEZE.json',PREVIOUS/'engine_risk.py',ROOT/'cache/history_ca_aligned.npz']})
    if (OUT/'INPUT_IDENTITY.json').exists():
        prior=read(OUT/'INPUT_IDENTITY.json')
        if prior!=inputid:
            patch=read(OUT/'UNUSED_POLICY_CODE_PATCH.json')
            assert prior['planner_sha']==patch['old_planner_sha']
            assert all(prior[k]==inputid[k] for k in inputid if k!='planner_sha')
            write(OUT/'INPUT_IDENTITY.json',inputid)
    else:write(OUT/'INPUT_IDENTITY.json',inputid)
    if args.phase=='regression':regression();return
    assert read(OUT/'ENGINE_EQUIVALENCE.json')['passed']
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn'),initializer=initialize,initargs=(p,w,f,cal,ident)) as pool:
        if args.phase=='history':
            first=run_batch(pool,coarse(),'COARSE')
            second=run_batch(pool,refine(first),'REFINE')
            stage1=list({x['name']:x for x in first+second}.values());write(OUT/'STAGE1_ROWS.json',stage1)
            stage2=run_batch(pool,cash_cases(stage1),'CASH')
            execution=list({x['name']:x for x in stage1+stage2}.values());write(OUT/'EXECUTION_ROWS.json',execution)
            stage3=run_batch(pool,local_risk_cases(execution),'LOCAL_RISK')
            total=list({x['name']:x for x in execution+stage3}.values());write(OUT/'ALL_HISTORY_ROWS.json',total)
            selected=[];riskrefs=[]
            for mode,allow in itertools.product(['preopen','settled'],[15,20,25,30]):
                selected.append(dict(top(total,mode,allow)[0],action_limit=allow))
                riskrefs.append(dict(top(stage3,mode,allow)[0],action_limit=allow))
            write(OUT/'HISTORICAL_SELECTION.json',dict(selected=selected,risk_references=riskrefs,selected_by='2017-2025only',loaded2026=False))
            print('HISTORY STUDY COMPLETE; 2026notread',flush=True)
        else:
            selected=read(OUT/'FREEZE.json')['selected'];refs=read(OUT/'FREEZE.json')['risk_references']
            fullitems=list({x['name']:x['settings'] for x in selected+refs}.values())
            final=run_batch(pool,fullitems,'PUBLISHED',full=True,group='published')
            for x in final:
                expect=next(y for y in selected+refs if y['name']==x['name'])
                np.testing.assert_allclose(x['metrics']['asset_multiple'],expect['metrics']['asset_multiple'],rtol=1e-12)
            sens=[]
            for x in selected:
                s=x['settings']
                for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:sens.append(settings(s['cfg'],s['funding'],s['policy'],s['risk'],bps,path))
            run_batch(pool,sens,'SENSITIVITY',group='sensitivity')
    for file,h in inputid['originals'].items():assert sha(file)==h,file

if __name__=='__main__':main()
