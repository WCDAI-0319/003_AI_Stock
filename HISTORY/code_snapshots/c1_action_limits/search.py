"""Shared historical C1 grid, independent order-cap selection and chained rolling."""
from pathlib import Path
from datetime import datetime,timezone
import argparse
import hashlib
import json
import shutil
import sys
import time
import traceback
import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;OLD=ROOT/'research_70x'
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(OLD))
from data import load_panel
from run_research import summary,save_result,qualify
from revenue_asof import inject
import signals70_stage2 as second
import signals70_stage4 as signals
import cap_adapter
import engine_cap

CAPS=[15,20,25,30]
PROFILES={'fast_price':('m10_20_60','none'),'mid_price':('m20_40_60','none'),
    'rev_i1_i2':('m10_20_60','i1_i2'),'rev_confirmed70':('m10_20_60','confirmed70')}
SIGNAL_FIELDS=['stage','family','mixture','n','period','lookback','price_min','liquidity_min','universe',
    'floor','exposure','market_trend','trend','weighting','revenue']
DEPS=[ROOT/'src/engine.py',ROOT/'src/data.py',ROOT/'src/signals.py',ROOT/'src/run_research.py',
    OLD/'signals70.py',OLD/'signals70_stage2.py',OLD/'signals70_stage4.py',OLD/'revenue_asof.py',
    OLD/'limit_adapter.py',OLD/'tracking_adapter.py',OUT/'engine_cap.py',OUT/'cap_adapter.py',OUT/'search.py']


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def stamp():return datetime.now(timezone.utc).isoformat()


def put(path,data):
    path=Path(path);assert path.resolve().is_relative_to(OUT.resolve())
    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8');tmp.replace(path)


def progress(stage,**kwargs):put(OUT/'PROGRESS.json',dict(stage=stage,updated_at_utc=stamp(),**kwargs))


def config(profile,n,period,buy,sell,error):
    mix,revenue=PROFILES[profile];variant='default' if revenue=='none' else 'rev_'+revenue
    cfg=second.config(mix,n,period,variant,revenue=revenue)
    cfg.update(profile=profile,execution_buy_band=buy,execution_sell_band=sell,execution_min_error=error)
    cfg['id']=f'C1LC_{profile}_N{n}_P{period}_B{round(buy*100)}S{round(sell*100)}E{round(error*10000)}'
    return cfg


def grid():
    configs=[config(p,n,period,b,s,e) for p in PROFILES for n in [8,10,12,20,30] for period in [2,5]
        for b,s,e in [(1.1,.9,.005),(.99,1.02,.005),(1.,1.,.002)]]
    configs.extend(config(p,n,period,.99,1.02,e) for p in ['rev_i1_i2','mid_price']
        for n in [8,12,20] for period in [2,5] for e in [.002,.01])
    return configs


def rolling_core():return [config(p,n,5,b,s,.005) for p in PROFILES for n in [12,20] for b,s in [(1.1,.9),(.99,1.02)]]


def signal_key(cfg):return hashlib.sha256(json.dumps({k:cfg[k] for k in SIGNAL_FIELDS},sort_keys=True).encode()).hexdigest()


def economic_key(cfg):return (signal_key(cfg),cfg.get('execution_buy_band',1.1),cfg.get('execution_sell_band',.9),cfg.get('execution_min_error',.005))


def signature(fingerprint,cfg,cap,fee,**kwargs):
    return dict(input_fingerprint=fingerprint,config={**cfg,'max_orders':cap},max_orders=cap,fee=fee,
        buy_band=cfg.get('execution_buy_band',1.1),sell_band=cfg.get('execution_sell_band',.9),
        min_error=cfg.get('execution_min_error',.005),**kwargs)


def metric(result):
    m=summary(result);m['annual_return_std']=float(np.std(list(result['metrics']['annual_returns'].values())))
    return m


def fail_reasons(m):
    rules=[('mean_exposure',lambda x:x>=.5,'>=.5'),('max_single_weight',lambda x:x<=.15,'<=.15'),
        ('top1_positive_profit_share',lambda x:x<=.25,'<=.25'),('top3_positive_profit_share',lambda x:x<=.5,'<=.5'),
        ('positive_contributors',lambda x:x>=30,'>=30')]
    return '; '.join(f'{key}={m[key]:.8g} required{bound}' for key,fn,bound in rules if not fn(m[key]))


def identity():
    old=json.loads((OLD/'FREEZE70.json').read_text());hashes={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in DEPS}
    for p in DEPS:
        name=str(p.relative_to(ROOT)).replace('\\','/')
        if p.is_relative_to(OLD) or name in ['src/engine.py','src/signals.py','src/run_research.py']:
            assert old['code_hashes'][name]==hashes[name],f'Frozen dependency changed:{name}'
    panel=sha(ROOT/'cache/history_ca_aligned.npz');rev=sha(OLD/'revenue_asof_history.npz')
    assert panel==old['historical_panel_sha256'] and rev==old['revenue_cache_sha256']
    manifest=json.loads((OUT/'ENGINE_COPY_MANIFEST.json').read_text())
    original=(ROOT/'src/engine.py').read_text(encoding='utf-8')
    for before,after in manifest['replacements'].items():original=original.replace(before,after)
    assert original==(OUT/'engine_cap.py').read_text(encoding='utf-8')
    obj=dict(historical_panel_sha256=panel,revenue_cache_sha256=rev,code_hashes=hashes,
        old_historical_freeze_sha256=sha(OLD/'FREEZE70.json'),numpy_version=np.__version__,pandas_version=pd.__version__)
    return obj,hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def old_registry():
    cfgs={};folders={}
    for stage,path in [('stage1',OLD/'GRID.json'),('stage2',OLD/'stage2/GRID.json'),
        ('stage3',OLD/'stage3/GRID.json'),('stage4',OLD/'stage4/GRID.json'),('stage5',OLD/'stage5/GRID.json')]:
        for cfg in json.loads(path.read_text())['configs']:
            cfgs[cfg['id']]=cfg;folders[cfg['id']]=(OLD if stage=='stage1' else OLD/stage)/'trials'/cfg['id']
    registry={}
    for row in pd.read_csv(OLD/'trial_metrics.csv',float_precision='round_trip').to_dict('records'):
        cfg=cfgs.get(row['id'])
        if cfg is None or cfg.get('stage')!=2 or row['status'] in ['FAILED','REUSED_VERIFIED_CONTROL']:continue
        record=folders[cfg['id']]/'trial.json';data=json.loads(record.read_text())
        assert data['config']==cfg and np.isclose(data['summary']['asset_multiple'],row['asset_multiple'],rtol=1e-14,atol=1e-12)
        assert data['fingerprint']['fee']==.001
        k=economic_key(cfg)
        registry[k]=dict(config=cfg,summary=data['summary'],folder=folders[cfg['id']],record=record,
            record_sha256=sha(record),old_cap=15)
    return registry


def save_compact(result,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for key in ['annual_returns','drawdown_episodes']:put(folder/(key+'.json'),result['metrics'][key])
    pd.DataFrame(result['stock_contribution'].items(),columns=['code','net_pnl']).to_csv(folder/'stock_attribution.csv',index=False)
    np.savez_compressed(folder/'daily_compact.npz',**{k:result[k] for k in
        ['dates','nav','cash','exposure','concentration','count','order_count','fill_count','fees']})
    np.savez_compressed(folder/'state.npz',**result['state'])


def target(panel,feat,cfg,fingerprint,registry):
    key=signal_key(cfg);folder=OUT/'targets';folder.mkdir(exist_ok=True);path=folder/(key+'.npz');meta=folder/(key+'.json')
    signal_params={k:cfg[k] for k in SIGNAL_FIELDS}
    if meta.exists():
        info=json.loads(meta.read_text());assert info['signal_parameters']==signal_params and info['input_fingerprint']==fingerprint
        weights=np.load(path)['targets'];assert hashlib.sha256(weights.tobytes()).hexdigest()==info['target_sha256']
        return weights,info
    old=next((v for k,v in registry.items() if k[0]==key),None)
    # Exact original target-call parameters reproduce prior targets under locked data/code;
    # execution/id fields do not enter this stage2 signal's implementation.
    source=old['config'] if old else cfg
    assert {k:source[k] for k in SIGNAL_FIELDS}==signal_params
    weights=signals.targets(panel,feat,source);h=hashlib.sha256(np.ascontiguousarray(weights).tobytes()).hexdigest()
    stored=json.loads((OLD/'stage5/selected_target_distinctness.json').read_text())
    prior_saved=[]
    for label,old_cfg in json.loads((OLD/'finalselected.json').read_text()).items():
        if old_cfg.get('stage')==2 and signal_key(old_cfg)==key:
            expected=stored['target_and_execution_hashes'][label]['target_sha256'];assert h==expected
            prior_saved.append(dict(candidate=label,target_sha256=expected))
    np.savez_compressed(path,targets=weights)
    info=dict(input_fingerprint=fingerprint,signal_parameters=signal_params,target_sha256=h,
        generated_once=True,source_config=source,prior_saved_hash_matches=prior_saved,
        exact_old_config_reconstruction=bool(old),signal_source_hashes_locked=True,dtype='float64')
    put(meta,info);return weights,info


def persist(rows,configs,final=False):
    selected={};frontier={}
    for cap in CAPS:
        pool=[r for r in rows if r['max_orders']==cap and r['status']!='FAILED']
        good=sorted([r for r in pool if r['qualified']],key=lambda r:(-r['asset_multiple'],r['id']))
        bad=sorted([r for r in pool if not r['qualified']],key=lambda r:(-r['asset_multiple'],r['id']))
        if good:selected['Cap'+str(cap)]={**configs[good[0]['id']],'max_orders':cap}
        frontier['Cap'+str(cap)]=dict(best_qualified=good[0] if good else None,best_unqualified=bad[0] if bad else None,
            completed=len(pool),qualified=len(good),failed=sum(r['status']=='FAILED' and r['max_orders']==cap for r in rows))
    put(OUT/'selected.json',selected);put(OUT/'frontier.json',dict(final=final,caps=frontier))
    pd.DataFrame(rows).to_csv(OUT/'trial_metrics.csv',index=False)
    return selected,frontier


def control_parity(result,cap,target_info):
    source=OLD/'history/Candidate1/cost_10bps'
    original=pd.read_csv(source/'daily_account.csv',float_precision='round_trip')
    for k in ['nav','cash','fees','order_count','fill_count']:np.testing.assert_array_equal(result[k],original[k].to_numpy())
    for k in ['orders','fills']:
        old=pd.read_csv(source/(k+'.csv.gz'),dtype={'code':str},float_precision='round_trip')
        pd.testing.assert_frame_equal(pd.DataFrame(result[k])[old.columns],old,check_dtype=False,check_exact=True)
    assert result['order_count'].max()==14
    put(OUT/'control'/f'Cap{cap}.json',dict(max_orders=cap,reference_cap=15,target_sha256=target_info['target_sha256'],
        nav_cash_fees_orders_fills_exactly_identical=True,max_daily_orders=14,
        reference_daily_sha256=sha(source/'daily_account.csv')))


def search_grid(panel,feat,fingerprint,registry):
    cfgs=grid();configs={c['id']:c for c in cfgs};groups={}
    for cfg in cfgs:groups.setdefault(signal_key(cfg),[]).append(cfg)
    rows=[];began=time.perf_counter();new_times=[];completed=0
    control=config('rev_i1_i2',8,5,.99,1.02,.005)['id']
    ordered=sorted(groups.values(),key=lambda g:0 if any(c['id']==control for c in g) else 1)
    for group in ordered:
        group=sorted(group,key=lambda c:0 if c['id']==control else 1)
        weights,info=target(panel,feat,group[0],fingerprint,registry)
        for cfg in group:
            for cap in CAPS:
                completed+=1;folder=OUT/'trials'/f'Cap{cap}'/cfg['id'];folder.mkdir(parents=True,exist_ok=True)
                record=folder/'trial.json';sig=signature(fingerprint,cfg,cap,.001,target_sha256=info['target_sha256'])
                if record.exists():
                    data=json.loads(record.read_text());assert data['fingerprint']==sig;row=data['summary']
                elif cap==15 and economic_key(cfg) in registry:
                    old=registry[economic_key(cfg)];m=old['summary']
                    row={**m,'id':cfg['id'],'max_orders':cap,'qualified':qualify(m),'status':'REUSED_VERIFIED_15',
                        'qualification_failure':fail_reasons(m),'origin':'cap_study','elapsed_seconds':0.}
                    put(folder/'metrics.json',{k:v for k,v in m.items() if k not in ['id','status','origin','qualified']})
                    for name in ['annual_returns.json','drawdown_episodes.json','stock_attribution.csv','daily_compact.npz','state.npz']:
                        if (old['folder']/name).exists():shutil.copy2(old['folder']/name,folder/name)
                    put(record,dict(fingerprint=sig,config={**cfg,'max_orders':cap},summary=row,
                        reuse=dict(old_rule=old['config']['id'],old_trial_sha256=old['record_sha256'],old_cap=15,
                            exact_signal_parameters_and_policy=True,target_reconstruction=info,old_accounting_hash_verified=True)))
                    if cfg['id']==control:
                        assert info['prior_saved_hash_matches']
                        put(OUT/'control/Cap15.json',dict(max_orders=15,reused_original_control=True,
                            target_sha256=info['target_sha256'],reference_metrics_sha256=sha(OLD/'history/Candidate1/cost_10bps/metrics.json'),
                            max_daily_orders=m['max_daily_orders']))
                else:
                    started=time.perf_counter()
                    try:
                        result=cap_adapter.simulate(panel,weights,.001,{**cfg,'max_orders':cap},detailed=cfg['id']==control)
                        if cfg['id']==control:control_parity(result,cap,info)
                        m=metric(result);save_compact(result,folder)
                        row=dict(id=cfg['id'],max_orders=cap,**m,qualified=qualify(m),status='COMPLETE',origin='cap_study',
                            qualification_failure=fail_reasons(m),elapsed_seconds=time.perf_counter()-started)
                        put(folder/'metrics.json',m);new_times.append(row['elapsed_seconds'])
                    except Exception as exc:
                        row=dict(id=cfg['id'],max_orders=cap,status='FAILED',qualified=False,error=f'{type(exc).__name__}:{exc}',
                            traceback=traceback.format_exc(),elapsed_seconds=time.perf_counter()-started)
                    put(record,dict(fingerprint=sig,config={**cfg,'max_orders':cap},summary=row))
                rows.append(row);selected,frontier=persist(rows,configs)
                if cfg['id']==control and all((OUT/'control'/f'Cap{x}.json').exists() for x in CAPS):
                    put(OUT/'CONTROL_CHECK.json',dict(status='PASS',original_control_id=control,
                        checks={f'Cap{x}':json.loads((OUT/'control'/f'Cap{x}.json').read_text()) for x in CAPS},
                        old15_reused_without_resimulation=True,all_four_cap_outputs_identical=True))
                mean=float(np.mean(new_times)) if new_times else None
                progress('search',completed=completed,total=len(cfgs)*len(CAPS),signals_completed=len({signal_key(configs[r['id']]) for r in rows}),
                    best={k:(v['best_qualified']['asset_multiple'] if v['best_qualified'] else None) for k,v in frontier.items()},
                    elapsed_seconds=time.perf_counter()-began,mean_new_trial_seconds=mean,
                    estimated_remaining_seconds=(len(cfgs)*len(CAPS)-completed)*mean if mean else None)
                print(f'C1CAP {completed}/576 cap{cap} {cfg["id"]} {row["status"]} wealth={row.get("asset_multiple",float("nan")):.5f}',flush=True)
                if len(rows)>=3 and all(r['status']=='FAILED' for r in rows[-3:]):raise RuntimeError('Three recorded technical failures')
        del weights
    return rows,persist(rows,configs,final=True)[0]


def state_hash(state):
    if state is None:return None
    h=hashlib.sha256();h.update(np.asarray(state['qty'],dtype=np.float64).tobytes());h.update(np.asarray(state['marks'],dtype=np.float64).tobytes())
    h.update(np.asarray(state['cash'],dtype=np.float64).tobytes());return h.hexdigest()


def detailed(panel,weights,cfg,folder,fingerprint,info,fee=.001,**kwargs):
    cap=cfg['max_orders'];sig=signature(fingerprint,cfg,cap,fee,target_sha256=info['target_sha256'],
        **{k:v for k,v in kwargs.items() if k!='state'},state_hash=state_hash(kwargs.get('state')))
    sf=folder/'delivery_fingerprint.json'
    if sf.exists():
        assert json.loads(sf.read_text())==sig
        state=dict(np.load(folder/'state.npz'));state['cash']=float(state['cash'])
        return json.loads((folder/'metrics.json').read_text()),state
    result=cap_adapter.simulate(panel,weights,fee,cfg,detailed=True,**kwargs)
    m=metric(result);save_result(result,folder);put(folder/'metrics.json',m);put(sf,sig)
    return m,result['state']


def delivery(panel,feat,selected,fingerprint,registry):
    costs=[];annual=[]
    for label,cfg in selected.items():
        weights,info=target(panel,feat,cfg,fingerprint,registry)
        for bps in [5,10,25]:
            folder=OUT/'history'/label/f'cost_{bps}bps'
            # Known original control is cap-nonbinding at every side-cost only if its
            # original saved maximum is<15; induction makes every highercap equivalent.
            old_cfg=json.loads((OLD/'finalselected.json').read_text())['Candidate1']
            source=OLD/'history/Candidate1'/f'cost_{bps}bps'
            old_m=json.loads((source/'metrics.json').read_text())
            if economic_key(cfg)==economic_key(old_cfg) and old_m['max_daily_orders']<15 and not folder.exists():
                assert info['prior_saved_hash_matches'];folder.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(source,folder)
                put(folder/'delivery_fingerprint.json',signature(fingerprint,cfg,cfg['max_orders'],bps/10000,
                    target_sha256=info['target_sha256'],state_hash=None))
                put(folder/'reused_nonbinding_control.json',dict(reference_cap=15,requested_cap=cfg['max_orders'],
                    reference_max_daily_orders=old_m['max_daily_orders'],source_metrics_sha256=sha(source/'metrics.json'),
                    exact_control_parity_10bps=True,nonbinding_loop_induction=True))
            m,_=detailed(panel,weights,cfg,folder,fingerprint,info,fee=bps/10000)
            costs.append(dict(candidate=label,id=cfg['id'],max_orders=cfg['max_orders'],cost_bps=bps,**m))
            if bps==10:
                aa=json.loads((folder/'annual_returns.json').read_text());annual.extend(dict(candidate=label,year=y,annual_return=v) for y,v in aa.items())
        pd.DataFrame(costs).to_csv(OUT/'history/cost_sensitivity.csv',index=False)
        pd.DataFrame([r for r in costs if r['cost_bps']==10]).to_csv(OUT/'history/kpi_comparison.csv',index=False)
        pd.DataFrame(annual).to_csv(OUT/'history/annual_returns.csv',index=False)
        progress('selected_cost_delivery',candidate=label,completed=len(costs),total=12);print(f'C1CAP_DETAIL {label} done',flush=True)


def rolling(panel,feat,fingerprint,registry):
    core=rolling_core();trained={};began=time.perf_counter()
    for number,cfg in enumerate(core,1):
        weights,info=target(panel,feat,cfg,fingerprint,registry)
        for cap in CAPS:
            folder=OUT/'rolling_training'/f'Cap{cap}'/cfg['id'];tf=folder/'training_metrics.json';sf=folder/'fingerprint.json'
            sig=signature(fingerprint,cfg,cap,.001,target_sha256=info['target_sha256'],start=0,state_hash=None)
            if sf.exists():assert json.loads(sf.read_text())==sig
            mm=json.loads(tf.read_text()) if tf.exists() else {}
            for year in range(2020,2026):
                if str(year) in mm:continue
                stop=int(np.flatnonzero(np.char.startswith(panel['dates'],str(year)))[0])
                result=cap_adapter.simulate(panel,weights,.001,{**cfg,'max_orders':cap},stop=stop)
                m=metric(result);m.update(qualified=qualify(m),qualification_failure=fail_reasons(m),
                    training_start=str(panel['dates'][0]),training_end=str(panel['dates'][stop-1]),stop=stop,max_orders=cap)
                mm[str(year)]=m;put(tf,mm);put(sf,sig)
            trained[(cap,cfg['id'])]=mm
            pd.DataFrame([dict(validation_year=int(y),**m) for y,m in mm.items()]).to_csv(folder/'training_metrics.csv',index=False)
        progress('rolling_training',completed=number,total=len(core),elapsed_seconds=time.perf_counter()-began)
        print(f'C1CAP_TRAIN {number}/16 done',flush=True)
    alltrain=[];segments=[];chains={};cfgmap={c['id']:c for c in core}
    for cap in CAPS:
        state=None;dates=[];nav=[];contributions={};chain_initial=1e6
        for year in range(2020,2026):
            rows=[dict(id=c['id'],**trained[(cap,c['id'])][str(year)]) for c in core]
            alltrain.extend(dict(validation_year=year,**r) for r in rows)
            good=[r for r in rows if r['qualified']];assert good,'No qualified prefix rule'
            chosen=min(good,key=lambda r:(-r['asset_multiple'],r['id']));cfg={**cfgmap[chosen['id']],'max_orders':cap}
            weights,info=target(panel,feat,cfg,fingerprint,registry);ix=np.flatnonzero(np.char.startswith(panel['dates'],str(year)))
            start=int(ix[0]);stop=int(ix[-1])+1;folder=OUT/'history/rolling'/f'Cap{cap}'/str(year)
            if state is None:
                marks=np.full(len(panel['codes']),np.nan)
                for i in range(start):
                    marks/=panel['actions'][i];goodmarks=np.isfinite(panel['close'][i])&(panel['close'][i]>0);marks[goodmarks]=panel['close'][i,goodmarks]
                opening=dict(qty=np.zeros(len(marks)),cash=chain_initial,marks=marks)
            else:opening={k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in state.items()}
            opening_nav=float(opening['cash']+engine_cap._values(opening['qty'],opening['marks']).sum())
            folder.mkdir(parents=True,exist_ok=True);np.savez_compressed(folder/'opening_state.npz',**opening)
            put(folder/'selected_training.json',dict(config=cfg,training_metrics=chosen,validation_start=str(panel['dates'][start]),
                training_end=str(panel['dates'][start-1]),opening_nav=opening_nav,opening_cash=float(opening['cash']),
                opening_state_sha256=state_hash(opening),wallet_continues_from_prior_segment=year>2020))
            m,state=detailed(panel,weights,cfg,folder,fingerprint,info,start=start,stop=stop,state=opening)
            daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');dates.extend(daily['date'].tolist());nav.extend(daily['nav'].tolist())
            attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip')
            for r in attr.to_dict('records'):contributions[r['code']]=contributions.get(r['code'],0.)+r['net_pnl']
            segments.append(dict(candidate=f'Cap{cap}',validation_year=year,id=cfg['id'],max_orders=cap,
                training_end=chosen['training_end'],opening_nav=opening_nav,opening_cash=opening['cash'],**m))
            progress('rolling_validation',completed=len(segments),total=24,candidate=f'Cap{cap}',year=year)
            print(f'C1CAP_ROLL cap{cap} {year} done',flush=True)
        initial_date=str(panel['dates'][np.flatnonzero(np.char.startswith(panel['dates'],'2020'))[0]-1])
        cm=engine_cap.performance(dates,np.asarray(nav),chain_initial,initial_date)
        residual=float(nav[-1]-chain_initial-sum(contributions.values()));assert abs(residual)<1e-5
        chains[f'Cap{cap}']=dict(**cm,initial_capital=chain_initial,initial_date=initial_date,attribution_residual=residual,
            period='2020-2025 chained expanding-prefix selection,distinct from final-rule2017-2025')
        folder=OUT/'history/rolling'/f'Cap{cap}';pd.DataFrame(dict(date=dates,nav=nav)).to_csv(folder/'chain_nav.csv',index=False)
        pd.DataFrame(contributions.items(),columns=['code','net_pnl']).to_csv(folder/'chain_stock_attribution.csv',index=False)
        put(folder/'chain_metrics.json',chains[f'Cap{cap}'])
    pd.DataFrame(alltrain).to_csv(OUT/'history/rolling_training_pool.csv',index=False)
    pd.DataFrame(segments).to_csv(OUT/'history/rolling_validation.csv',index=False);put(OUT/'history/rolling_chain_metrics.json',chains)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['plan','search','delivery','all'],default='all');args=ap.parse_args()
    ident,fingerprint=identity();gf=OUT/'GRID.json'
    design=dict(created_at_utc=stamp(),identity=ident,input_fingerprint=fingerprint,candidates=grid(),caps=CAPS,
        candidate_count=144,total_cells=576,unique_signals=40,objective='maximumqualified10bpsasset_multipleindependentlypercap',
        qualification=dict(mean_exposure=.5,max_single_weight=.15,top1_positive_profit_share=.25,top3_positive_profit_share=.5,positive_contributors=30),
        reads2026=False,adaptive_historical_research=True)
    if gf.exists():
        old=json.loads(gf.read_text());assert old['input_fingerprint']==fingerprint and old['candidates']==grid()
    else:put(gf,design);put(OUT/'ROLLING_CORE.json',dict(configs=rolling_core(),candidate_count=16,caps=CAPS,
        validation_years=list(range(2020,2026)),first2020initial_capital=1e6,subsequent_wallet_continuation=True,
        train_each_prefix_from2017initial_capital=1e6,selected_only_using_pre_validation_dates=True))
    if args.stage=='plan':return
    registry=old_registry();panel=inject(load_panel(ROOT/'cache/history_ca_aligned.npz'),OLD/'revenue_asof_history.npz')
    assert str(panel['dates'][0]).startswith('2017') and str(panel['dates'][-1]).startswith('2025')
    started=time.perf_counter();feat=signals.features(panel)
    progress('features_ready',elapsed_seconds=time.perf_counter()-started,unique_signals=40,total_cells=576)
    if args.stage in ['search','all']:rows,selected=search_grid(panel,feat,fingerprint,registry)
    else:rows=pd.read_csv(OUT/'trial_metrics.csv').to_dict('records');selected=json.loads((OUT/'selected.json').read_text())
    if args.stage=='search':return
    delivery(panel,feat,selected,fingerprint,registry);rolling(panel,feat,fingerprint,registry)
    current,_=identity();assert current==ident
    put(OUT/'FREEZE.json',dict(frozen_at_utc=stamp(),selected=selected,code_hashes=ident['code_hashes'],
        historical_panel_sha256=ident['historical_panel_sha256'],revenue_cache_sha256=ident['revenue_cache_sha256'],
        grid_sha256=sha(gf),rolling_core_sha256=sha(OUT/'ROLLING_CORE.json'),trial_metrics_sha256=sha(OUT/'trial_metrics.csv'),
        caps=CAPS,candidate_count=144,total_cells=576,unique_signals=40,selected_cost_datasets=12,rolling_segments=24,
        search_reads2026=False,earlier2026was_already_observed=True,virgin_holdout=False,
        adaptive_historical_search=True,finite_grid_not_global_optimum=True))
    progress('historical_complete',total_cells=len(rows),reused15=sum(r['status']=='REUSED_VERIFIED_15' for r in rows),
        failed=sum(r['status']=='FAILED' for r in rows),selected={k:v['id'] for k,v in selected.items()},
        selected_cost_datasets=12,rolling_segments=24)
    print('C1CAP_HISTORY_COMPLETE',flush=True)


if __name__=='__main__':main()
