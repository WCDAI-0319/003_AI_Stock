"""2+3 ->4 ->1. Historical selection precedes any 2026 loading. Resumable."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;BASE=ROOT/'c1_corrected_20261013'
sys.path.insert(0,str(BASE));sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(OUT))
from data import load_panel,sha
from engine_risk import simulate
from risk_rules import Controller,causal_features
import run_c1 as storage
storage.OUT=OUT
read=storage.read;write=storage.write

GFILE=Path('C:/Users/User/Desktop/OPEN_AI/TW_Stock/DATA/derived/job4_corrective_gcond_jev_20260927/g_closure/CURRENT_REBUILT/daily_g_ledger.csv')

def recipes():
    a=[dict(name='baseline',kind='baseline'),dict(name='g_original',kind='g_direct'),
       dict(name='g_price_staged',kind='g_price',staged=True),
       dict(name='market_fast',kind='market'),dict(name='market_staged',kind='market',staged=True),
       dict(name='portfolio_fast',kind='portfolio'),dict(name='portfolio_staged',kind='portfolio',staged=True),
       dict(name='wallet_staged',kind='portfolio',staged=True,relative_source='wallet')]
    b=[dict(name='rotate25',kind='rotate',staged=True,etf_fraction=.25),
       dict(name='rotate50',kind='rotate',staged=True,etf_fraction=.5),
       dict(name='lowvol50',kind='lowvol',staged=True,etf_fraction=.5),
       dict(name='wallet_rotate25',kind='rotate',staged=True,etf_fraction=.25,relative_source='wallet'),
       dict(name='wallet_rotate50',kind='rotate',staged=True,etf_fraction=.5,relative_source='wallet')]
    return a,b

def declare():
    a,b=recipes()
    return dict(stages={'23':a,'4':b},caps=[15,20,25,30],funding=['preopen','settled'],
      stage1_intent_budgets='all{8,10,13,15,20,25,30}<=cap;expandedhistoricalonlytoavoidartificialnon-nestedcomparison',stage1_execution=['original','risk_marketable'],
      stage1_shortlist='for EACH funding: baseline + highest asset_multiple nonbaseline across23/4',
      stage1_selection='maximum2017-2025 asset_multiple among operational caps<=allowedcap, ties name; independent per allowedcap/funding',
      rolling='annual2020-2025: ALL13 families in commoncap15/intent8 training pool using2017-through-prior-year only; one continuous wallet per actual cap. This validates family selection, not full-history tuned intent parameters',
      g_decision='use previous Taiwan trading session ledger to ensure strictly before today09:00; no09:00 exactboundary claim',
      historical_only=True,price_reference='previous close only',new_parameters_predeclared=True,
      full_baseline_reuse=True,benchmark_reuse=True,code_prior_results_in_sample=True,
      selection_metric='compound return first; no posthoc yearly rule',
      path='OHLC',cost_bps=10,sensitivity='selected rules:OHLC5/25bps andOLHC10bps',
      forward='only after FREEZE.json; already-exposed2026 diagnostic through2026-10-12; no newG fabricated')

def inputs():
    i=read(BASE/'INPUT_IDENTITY.json');p=load_panel(ROOT/'cache/history_ca_aligned.npz')
    with np.load(i['target_source'],allow_pickle=False) as z:w=z['targets']
    assert hashlib.sha256(w.tobytes()).hexdigest()==i['target_sha256']
    assert str(p['dates'][-1])=='2025-12-31'
    cal=read(BASE/'CALENDAR.json')['dates']
    g=pd.read_csv(GFILE,dtype={'decision_date':str}).set_index('decision_date').reindex(p['dates'])
    caps=pd.to_numeric(g.current_cap,errors='coerce').to_numpy();known=np.isfinite(caps)
    caps=np.nan_to_num(caps,nan=0.)
    # Original ledger decisions are at09:00. Previous-session lag is deliberately conservative.
    caps=np.r_[0.,caps[:-1]];known=np.r_[False,known[:-1]]
    pd.DataFrame(dict(date=p['dates'],g_cap=caps,g_known=known)).to_csv(OUT/'g_preopen_aligned.csv',index=False)
    if (OUT/'historical_features.npz').exists():
        assert read(OUT/'FEATURE_CACHE.json')['version']=='v2-adjusted-before-carry'
        with np.load(OUT/'historical_features.npz',allow_pickle=False) as z:features=dict(z)
    else:features=causal_features(p,w)
    return p,w,features,cal,caps,known

def name(r,funding,cap,budget,execution='original',bps=10,path='OHLC'):
    return f"{r['name']}_{funding}_cap{cap}_intent{budget}_{execution}_{path}_{bps}bps"

def result_metrics(r):
    m=storage.metric(r)
    if r['risk']:
        d=pd.DataFrame(r['risk']);m.update(mean_target_exposure=float(d.target_exposure.mean()),
           risk_days=int(d.risk_active.sum()),unknown_g_days=int((~d.g_known).sum()),
           exposure_excess_over_target_mean=float(np.maximum(r['exposure']-d.target_exposure,0).mean()),
           exposure_excess_gt10pct_days=int((r['exposure']-d.target_exposure>.10).sum()))
    return m

def compact_save(r,folder,case):
    folder.mkdir(parents=True,exist_ok=True)
    daily=pd.DataFrame({k:v for k,v in r.items() if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(r['dates'])})
    daily.rename(columns={'dates':'date'},inplace=True)
    daily.to_csv(folder/'daily_account.csv',index=False)
    pd.DataFrame(r['risk']).to_csv(folder/'risk_daily.csv',index=False)
    pd.DataFrame(list(r['stock_contribution'].items()),columns=['code','net_pnl']).sort_values('net_pnl',ascending=False).to_csv(folder/'stock_attribution.csv',index=False)
    m=result_metrics(r);write(folder/'metrics.json',m);write(folder/'annual_returns.json',r['metrics']['annual_returns'])
    write(folder/'drawdown_episodes.json',r['metrics']['drawdown_episodes'])
    write(folder/'CASE.json',case)
    write(folder/'COMPLETE.json',dict(case=case,files={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='COMPLETE.json'}))
    return m

def run_case(p,w,f,cal,g,k,r,funding,cap=15,budget=8,execution='original',stage='23',bps=10,path='OHLC',full=False,folder_root='search'):
    n=name(r,funding,cap,budget,execution,bps,path);folder=OUT/folder_root/n
    case=dict(name=n,recipe=r,funding=funding,cap=cap,budget=budget,execution=execution,stage=stage,bps=bps,path=path)
    if (folder/'COMPLETE.json').exists():
        c=read(folder/'COMPLETE.json');assert all(sha(folder/x)==h for x,h in c['files'].items())
        for key in ['name','recipe','funding','cap','budget','execution','bps','path']:
            assert c['case'][key]==case[key],key
        return dict(**case,**read(folder/'metrics.json'))
    cfg=dict(read(BASE/'C1_FIXED_RULE.json')['signal_config'],max_orders=cap,action_budget=budget)
    recipe=dict(r,execution=execution)
    clock=time.perf_counter()
    out=simulate(p,w,bps/10000,cfg,cal,path=path,funding=funding,
        controller=Controller(f,p['codes'],recipe,g,k),record_ledgers=full)
    m=compact_save(out,folder,case) if not full else full_save(out,folder,case)
    print(f"{n}: {m['asset_multiple']:.6f}x DD={m['max_drawdown']:.2%} ({time.perf_counter()-clock:.1f}s)",flush=True)
    return dict(**case,**m)

def full_save(r,folder,case):
    storage.save(r,folder,case)
    pd.DataFrame(r['risk']).to_csv(folder/'risk_daily.csv',index=False)
    m=result_metrics(r);write(folder/'metrics.json',m);write(folder/'CASE.json',case)
    write(folder/'COMPLETE.json',dict(case=case,files={p.name:sha(p) for p in folder.iterdir() if p.is_file() and p.name!='COMPLETE.json'}))
    return m

def baseline_rows():
    rows=[]
    for funding in ['preopen','settled']:
        n=f'integer_{funding}_OHLC_10bps';folder=BASE/'history'/n
        rows.append(dict(name=name(recipes()[0][0],funding,15,8),recipe=recipes()[0][0],funding=funding,cap=15,budget=8,
                         execution='original',stage='baseline',bps=10,path='OHLC',reused_from=str(folder),**read(folder/'metrics.json')))
    return rows

def choose(rows):
    return sorted(rows,key=lambda x:(-x['asset_multiple'],x['name']))[0]

def case_directory(row):
    return Path(row['reused_from']) if 'reused_from' in row else OUT/'search'/row['name']

class Scheduled:
    def __init__(self,features,codes,g,k,schedule,dates,initial):
        self.f=features;self.codes=codes;self.g=g;self.k=k;self.schedule=schedule;self.dates=dates
        self.current=initial;self.controller=Controller(features,codes,dict(initial['recipe'],execution=initial['execution']),g,k)
    def decide(self,t,w,prior_nav,base):
        y=str(self.dates[t])[:4];selected=self.schedule.get(y,self.current)
        if selected['name']!=self.current['name']:
            old=self.controller
            self.current=selected;self.controller=Controller(self.f,self.codes,dict(selected['recipe'],execution=selected['execution']),self.g,self.k)
            self.controller.nav=old.nav;self.controller.peak=old.peak
            self.controller.recovery.cap=old.recovery.cap
            self.controller.switch=old.switch
        cfg=dict(base,action_budget=self.current['budget'])
        # Controller state belongs to the wallet; known annual switches do not reset holdings/cash.
        out,session_cfg,risk=self.controller.decide(t,w,prior_nav,cfg)
        risk['selected_setting']=self.current['name']
        risk['economic_intent_budget']=self.current['budget']
        return out,session_cfg,risk

def rolling(p,w,f,cal,g,k,rows):
    outputs=[]
    cfg=read(BASE/'C1_FIXED_RULE.json')['signal_config']
    for funding in ['preopen','settled']:
        for cap in [15,20,25,30]:
            pool=[x for x in read(OUT/'STAGE23_ROWS.json')+read(OUT/'STAGE4_ROWS.json') if x['funding']==funding]
            schedule={};records=[]
            for year in range(2020,2026):
                scored=[]
                for x in pool:
                    d=pd.read_csv(case_directory(x)/'daily_account.csv',usecols=['date','nav'])
                    s=d.loc[d.date<str(year),'nav'].iloc[-1]/1e6
                    scored.append((s,x['name'],x))
                best=sorted(scored,key=lambda v:(-v[0],v[1]))[0]
                schedule[str(year)]=best[2];records.append(dict(year=year,training_end=f'{year-1}-12-31',selected=best[1],training_multiple=best[0]))
            initial=next(x for x in pool if x['recipe']['kind']=='baseline' and x['budget']==8 and x['execution']=='original')
            folder=OUT/'rolling'/f'{funding}_cap{cap}';write(folder/'SELECTION.json',records)
            if not (folder/'COMPLETE.json').exists():
                r=simulate(p,w,.001,dict(cfg,max_orders=cap),cal,funding=funding,
                    controller=Scheduled(f,p['codes'],g,k,schedule,p['dates'],initial),record_ledgers=True)
                m=full_save(r,folder,dict(funding=funding,cap=cap,schedule=records,validation='knownhistoricalrolling'))
                print(f"ROLLING {funding} cap{cap}: {m['asset_multiple']:.6f}x",flush=True)
            else:m=read(folder/'metrics.json')
            outputs.append(dict(funding=funding,cap=cap,**m))
    pd.DataFrame(outputs).to_csv(OUT/'rolling_comparison.csv',index=False)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['23','4','1','freeze','rolling','publish','regression'],required=True)
    args=ap.parse_args();decl=declare()
    if (OUT/'DECLARATION.json').exists():assert read(OUT/'DECLARATION.json')==decl
    else:write(OUT/'DECLARATION.json',decl)
    p,w,f,cal,g,k=inputs()
    identity={str(x):sha(x) for x in [BASE/'engine_corrected.py',BASE/'C1_FIXED_RULE.json',ROOT/'cache/history_ca_aligned.npz',GFILE]}
    if not (OUT/'INPUT_IDENTITY.json').exists():write(OUT/'INPUT_IDENTITY.json',dict(originals=identity,target_sha256=hashlib.sha256(w.tobytes()).hexdigest()))
    else:assert read(OUT/'INPUT_IDENTITY.json')['originals']==identity
    if args.stage=='regression':
        for mode in ['preopen','settled']:
            cfg=read(BASE/'C1_FIXED_RULE.json')['signal_config']
            r=simulate(p,w,.001,cfg,cal,funding=mode,controller=Controller(f,p['codes'],recipes()[0][0],g,k),record_ledgers=False)
            ref=pd.read_csv(BASE/'history'/f'integer_{mode}_OHLC_10bps/daily_account.csv')
            for key in ['nav','cash','bank_cash','exposure','order_count','fill_count','fees','turnover']:
                np.testing.assert_array_equal(r[key],ref[key].to_numpy(),err_msg=key+' CSV roundtrip') if key in ['order_count','fill_count'] else np.testing.assert_allclose(r[key],ref[key],rtol=2e-15,atol=1e-7,err_msg=key)
            print('Baseline daily regression PASS '+mode,flush=True)
        write(OUT/'REGRESSION.json',dict(pass_=True,cases=2,tolerance='CSV float roundtrip2e-15'))
        return
    if args.stage in ['23','4']:
        selected=recipes()[0][1:] if args.stage=='23' else recipes()[1]
        rows=baseline_rows() if args.stage=='23' else []
        for recipe in selected:
            for mode in ['preopen','settled']:
                rows.append(run_case(p,w,f,cal,g,k,recipe,mode,stage=args.stage))
                write(OUT/'PROGRESS.json',dict(stage=args.stage,last_case=rows[-1]['name'],completed=len(rows),loaded_2026=False))
        write(OUT/f'STAGE{args.stage}_ROWS.json',rows)
        pd.DataFrame([{k:v for k,v in r.items() if k!='recipe'} for r in rows]).to_csv(OUT/f'stage{args.stage}_comparison.csv',index=False)
    if args.stage=='1':
        previous=read(OUT/'STAGE23_ROWS.json')+read(OUT/'STAGE4_ROWS.json');rows=[];shortlist={}
        for mode in ['preopen','settled']:
            best=choose([x for x in previous if x['funding']==mode and x['recipe']['kind']!='baseline'])
            shortlist[mode]=[recipes()[0][0],best['recipe']]
        write(OUT/'STAGE1_SHORTLIST.json',shortlist)
        for mode in ['preopen','settled']:
            for cap in [15,20,25,30]:
                for recipe in shortlist[mode]:
                    for budget in [b for b in [8,10,13,15,20,25,30] if b<=cap]:
                        for execution in ['original','risk_marketable']:
                            if recipe['kind']=='baseline' and execution!='original':continue
                            n=name(recipe,mode,cap,budget,execution)
                            reused=next((x for x in previous if x['name']==n),None)
                            if reused:
                                row=dict(reused,stage='1')
                            else:row=run_case(p,w,f,cal,g,k,recipe,mode,cap,budget,execution,'1')
                            rows.append(row);write(OUT/'PROGRESS.json',dict(stage='1',last_case=n,completed=len(rows),loaded_2026=False))
        write(OUT/'STAGE1_ROWS.json',rows);pd.DataFrame([{k:v for k,v in r.items() if k!='recipe'} for r in rows]).to_csv(OUT/'stage1_comparison.csv',index=False)
    if args.stage=='rolling':rolling(p,w,f,cal,g,k,read(OUT/'STAGE1_ROWS.json'))
    if args.stage=='freeze':
        rows=read(OUT/'STAGE1_ROWS.json');selected=[]
        for mode in ['preopen','settled']:
            for cap in [15,20,25,30]:selected.append(dict(choose([x for x in rows if x['funding']==mode and x['cap']<=cap]),action_limit=cap))
        write(OUT/'FREEZE.json',dict(selected=selected,selected_on='2017-2025_only',forward_loaded=False,virgin2026=False,
            code_hashes={x.name:sha(x) for x in OUT.glob('*.py')},input_identity=read(OUT/'INPUT_IDENTITY.json'),declaration_sha256=sha(OUT/'DECLARATION.json')))
        pd.DataFrame([{k:v for k,v in r.items() if k!='recipe'} for r in selected]).to_csv(OUT/'selected_historical.csv',index=False)
    if args.stage=='publish':
        for row in read(OUT/'STAGE23_ROWS.json')+read(OUT/'STAGE4_ROWS.json'):
            if row['recipe']['kind']=='baseline':continue
            full=run_case(p,w,f,cal,g,k,row['recipe'],row['funding'],15,8,'original','risk_ledgers',full=True,folder_root='risk_ledgers')
            np.testing.assert_allclose(full['asset_multiple'],row['asset_multiple'],rtol=1e-12)
        for row in read(OUT/'FREEZE.json')['selected']:
            recipe=row['recipe'];mode=row['funding'];cap=row['cap'];budget=row['budget'];ex=row['execution']
            if row.get('reused_from'):
                write(OUT/'published'/row['name']/'REUSED.json',dict(original_folder=row['reused_from'],files_sha256=read(Path(row['reused_from'])/'COMPLETE.json')['files']))
            else:
                full=run_case(p,w,f,cal,g,k,recipe,mode,cap,budget,ex,'published',full=True,folder_root='published')
                np.testing.assert_allclose(full['asset_multiple'],row['asset_multiple'],rtol=1e-12)
            for bps,path in [(5,'OHLC'),(25,'OHLC'),(10,'OLHC')]:
                run_case(p,w,f,cal,g,k,recipe,mode,cap,budget,ex,'sensitivity',bps,path,full=False,folder_root='sensitivity')
    for x,h in identity.items():assert sha(x)==h,x

if __name__=='__main__':main()
