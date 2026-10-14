"""Resumable, disclosed historical-only search; unchanged execution engine."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import shutil
import sys
import time
import traceback

import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
sys.path.insert(0,str(ROOT/'src'))
from data import load_panel, write_json, sha
from engine import simulate
from run_research import summary, save_result, qualify, choose
from signals import grid as baseline_grid, benchmark
from signals70 import features, targets, grid, rolling_core
from revenue_asof import inject


def stamp(): return datetime.now(timezone.utc).isoformat()


def progress(stage,**extra):
    write_json(OUT/'PROGRESS.json',dict(stage=stage,updated_at_utc=stamp(),target_asset_multiple=70.,**extra))


def metric(result):
    m=summary(result)
    m['annual_return_std']=float(np.std(list(result['metrics']['annual_returns'].values())))
    return m


def fail_reasons(m):
    rules=[('mean_exposure',lambda x:x>=.5,'>=0.50'),
        ('max_single_weight',lambda x:x<=.15,'<=0.15'),
        ('top1_positive_profit_share',lambda x:x<=.25,'<=0.25'),
        ('top3_positive_profit_share',lambda x:x<=.5,'<=0.50'),
        ('positive_contributors',lambda x:x>=30,'>=30')]
    return '; '.join(f'{k}={m[k]:.8g} required {bound}' for k,fn,bound in rules if not fn(m[k]))


def input_identity():
    panel=ROOT/'cache/history_ca_aligned.npz'
    revenue=OUT/'revenue_asof_history.npz'
    hashes={str(x.relative_to(ROOT)).replace('\\','/'):sha(x) for x in
        [ROOT/'src/engine.py',ROOT/'src/signals.py',ROOT/'src/run_research.py',
         OUT/'signals70.py',OUT/'search70.py',OUT/'revenue_asof.py']}
    identity=dict(panel_sha256=sha(panel),revenue_cache_sha256=sha(revenue),code_hashes=hashes)
    fingerprint=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
    return identity,fingerprint


def verify_baselines(identity):
    old=ROOT/'history_corrected'
    note=json.loads((old/'correction_note.json').read_text())
    assert note['historical_panel_sha256']==identity['panel_sha256']
    for filename,expected in note['unchanged_code_hashes'].items():
        assert sha(ROOT/'src'/filename)==expected, f'Baseline core changed: {filename}'
    configs={c['id']:c for c in baseline_grid()}
    expected=hashlib.sha256(json.dumps(dict(panel=identity['panel_sha256'],
        code=note['unchanged_code_hashes'],configs=configs),sort_keys=True).encode()).hexdigest()
    for name in configs:
        folder=old/'trials'/name
        assert json.loads((folder/'corrected_fingerprint.json').read_text())['input_fingerprint']==expected
        assert (folder/'training_metrics.json').exists()
    raw=pd.read_csv(old/'trial_metrics.csv').to_dict('records')
    rows=[dict(**r,status='REUSED_VERIFIED_BASELINE',origin='baseline',
               qualification_failure=fail_reasons(r)) for r in raw]
    return rows,{name:{**c,'family':'baseline','origin':'history_corrected'} for name,c in configs.items()}


def signature(fingerprint,cfg,**kwargs):
    return dict(input_fingerprint=fingerprint,config=cfg,**kwargs)


def persist_selection(rows,configs,final=False):
    pool=[r for r in rows if r.get('status')!='FAILED']
    ids=choose(pool)
    selected={label:configs[name] for label,name in ids.items()}
    write_json(OUT/'selected.json',selected)
    if final: write_json(OUT/'finalselected.json',selected)
    top=max((r for r in pool if r['qualified']),key=lambda r:r['asset_multiple'])
    write_json(OUT/'SELECTION_STATUS.json',dict(final=final,selected=ids,
        best_qualified_id=top['id'],best_qualified_asset_multiple=top['asset_multiple'],
        target_met=top['asset_multiple']>=70.,selection_data='2017-2025 only',
        virgin_2026_holdout=False,earlier_2026_outcomes_seen_by_root=True))
    return selected,top


def search(panel,feat,identity,fingerprint,configs,base_rows):
    rows=list(base_rows); started=time.perf_counter()
    for number,cfg in enumerate(grid(),1):
        folder=OUT/'trials'/cfg['id']; folder.mkdir(parents=True,exist_ok=True)
        sig=signature(fingerprint,cfg,fee=.001,stop=None)
        record=folder/'trial.json'
        if record.exists():
            row=json.loads(record.read_text())
            if row['fingerprint']!=sig: raise RuntimeError(f'Stale trial {cfg["id"]}')
            row=row['summary']
        else:
            trial_started=time.perf_counter()
            try:
                weights=targets(panel,feat,cfg)
                result=simulate(panel,weights,.001,detailed=False)
                m=metric(result)
                row=dict(id=cfg['id'],**m,qualified=qualify(m),status='COMPLETE',origin='new',
                    qualification_failure=fail_reasons(m),elapsed_seconds=time.perf_counter()-trial_started)
                write_json(folder/'metrics.json',m)
                write_json(folder/'annual_returns.json',result['metrics']['annual_returns'])
                write_json(folder/'drawdown_episodes.json',result['metrics']['drawdown_episodes'])
                pd.DataFrame(result['stock_contribution'].items(),columns=['code','net_pnl']).to_csv(folder/'stock_attribution.csv',index=False)
                np.savez_compressed(folder/'daily_compact.npz',**{key:result[key] for key in
                    ['dates','nav','cash','exposure','concentration','count','order_count','fill_count','fees']})
                np.savez_compressed(folder/'state.npz',**result['state'])
                del weights,result
            except Exception as exc:
                row=dict(id=cfg['id'],status='FAILED',origin='new',qualified=False,
                    error=f'{type(exc).__name__}: {exc}',traceback=traceback.format_exc(),
                    elapsed_seconds=time.perf_counter()-trial_started)
            write_json(record,dict(fingerprint=sig,config=cfg,summary=row,recorded_at_utc=stamp()))
        rows.append(row)
        pd.DataFrame(rows).to_csv(OUT/'trial_metrics.csv',index=False)
        selected,top=persist_selection(rows,configs)
        elapsed=time.perf_counter()-started
        progress('search',completed=number,total=len(grid()),qualified=sum(bool(r['qualified']) for r in rows),
            failures=sum(r['status']=='FAILED' for r in rows),elapsed_seconds=elapsed,
            last_trial=cfg['id'],last_trial_seconds=row.get('elapsed_seconds'),
            best_qualified_asset_multiple=top['asset_multiple'],target_met=top['asset_multiple']>=70.)
        print(f'S70_TRIAL {number}/{len(grid())} {cfg["id"]} '
            f'status={row["status"]} multiple={row.get("asset_multiple",float("nan")):.5f} '
            f'qualified={row["qualified"]} seconds={row.get("elapsed_seconds",0):.2f} best={top["asset_multiple"]:.5f}',flush=True)
        if len(rows)>=3 and all(r['status']=='FAILED' for r in rows[-3:]):
            raise RuntimeError('Three consecutive failures; inspect preserved errors before continuing')
    return rows,persist_selection(rows,configs,final=True)[0]


def detailed(panel,weights,cfg,folder,fingerprint,fee=.001,**kwargs):
    sig=signature(fingerprint,cfg,fee=fee,**kwargs)
    sf=folder/'delivery_fingerprint.json'
    if (folder/'metrics.json').exists() and sf.exists():
        if json.loads(sf.read_text())!=sig: raise RuntimeError(f'Stale delivery {folder}')
        return json.loads((folder/'metrics.json').read_text())
    result=simulate(panel,weights,fee,detailed=True,**kwargs)
    m=metric(result); save_result(result,folder)
    write_json(folder/'metrics.json',m)
    write_json(sf,sig)
    return m


def selected_delivery(panel,feat,selected,fingerprint):
    compare=[];annual=[];costs=[];robust=[];resets=[]
    stress={**panel,'actions':panel['actions'].copy()}
    stress['actions'][:,panel['codes']!='0050']=1.
    stress_feat=features(stress)
    for label,cfg in {**selected,'0050':None}.items():
        progress('detailed_delivery',candidate=label)
        weights=benchmark(panel) if cfg is None else targets(panel,feat,cfg)
        for bps in [5,10,25]:
            folder=OUT/'history'/label/f'cost_{bps}bps'
            if cfg is not None and cfg['family']=='baseline' and not folder.exists():
                original=json.loads((ROOT/'history_corrected/selected.json').read_text())
                prior_label=next((k for k,v in original.items() if v==cfg['id']),None)
                source=(ROOT/'history_corrected/trials'/cfg['id'] if bps==10 else
                        ROOT/'history_corrected'/prior_label/f'cost_{bps}bps' if prior_label else None)
                if source is not None and source.exists():
                    shutil.copytree(source,folder)
                    copied=json.loads((folder/'metrics.json').read_text())
                    aa=json.loads((folder/'annual_returns.json').read_text())
                    copied['annual_return_std']=float(np.std(list(aa.values())))
                    write_json(folder/'metrics.json',copied)
                    write_json(folder/'delivery_fingerprint.json',signature(fingerprint,cfg,fee=bps/10000))
            m=detailed(panel,weights,cfg,folder,fingerprint,fee=bps/10000)
            costs.append(dict(candidate=label,rule='0050' if cfg is None else cfg['id'],cost_bps=bps,**m))
            if bps==10:
                compare.append(dict(candidate=label,rule='0050' if cfg is None else cfg['id'],**m))
                ann=json.loads((folder/'annual_returns.json').read_text())
                annual.extend(dict(candidate=label,year=y,annual_return=v) for y,v in ann.items())
        if cfg is not None:
            attr=pd.read_csv(OUT/'history'/label/'cost_10bps/stock_attribution.csv',dtype={'code':str})
            for k in [1,3]:
                excluded=attr.head(k).code.to_list()
                rr=simulate(panel,targets(panel,feat,cfg,excluded),.001)
                robust.append(dict(candidate=label,test=f'remove_top{k}_ex_post_diagnostic',excluded=','.join(excluded),**metric(rr)))
            rr=simulate(stress,targets(stress,stress_feat,cfg),.001)
            robust.append(dict(candidate=label,test='no_general_stock_synthetic_entitlements',excluded='',**metric(rr)))
            for year in range(2017,2026):
                ix=np.flatnonzero(np.char.startswith(panel['dates'],str(year)))
                folder=OUT/'history/fixed_rule_annual_reset'/str(year)/label
                m=detailed(panel,weights,cfg,folder,fingerprint,start=int(ix[0]),stop=int(ix[-1])+1)
                resets.append(dict(candidate=label,year=year,rule=cfg['id'],**m))
        pd.DataFrame(compare).to_csv(OUT/'history/kpi_comparison.csv',index=False)
        pd.DataFrame(annual).to_csv(OUT/'history/annual_returns.csv',index=False)
        pd.DataFrame(costs).to_csv(OUT/'history/cost_sensitivity.csv',index=False)
        pd.DataFrame(robust).to_csv(OUT/'history/robustness.csv',index=False)
        pd.DataFrame(resets).to_csv(OUT/'history/fixed_rule_annual_reset.csv',index=False)
        print(f'S70_DETAIL {label} complete',flush=True)


def rolling_delivery(panel,feat,base_configs,fingerprint):
    trained={}; core=rolling_core()
    for number,cfg in enumerate(core,1):
        folder=OUT/'rolling_training'/cfg['id']; folder.mkdir(parents=True,exist_ok=True)
        sf=folder/'fingerprint.json'; sig=signature(fingerprint,cfg)
        if sf.exists() and json.loads(sf.read_text())!=sig: raise RuntimeError('Stale training cache')
        tf=folder/'training_metrics.json'
        mm=json.loads(tf.read_text()) if tf.exists() else {}
        weights=targets(panel,feat,cfg)
        for year in range(2020,2026):
            if str(year) in mm: continue
            stop=int(np.flatnonzero(np.char.startswith(panel['dates'],str(year)))[0])
            result=simulate(panel,weights,.001,stop=stop,detailed=False)
            m=metric(result); m['qualified']=qualify(m)
            m['training_end']=str(panel['dates'][stop-1])
            m['qualification_failure']=fail_reasons(m)
            mm[str(year)]=m
            write_json(tf,mm);write_json(sf,sig)
        trained[cfg['id']]=mm
        pd.DataFrame([dict(validation_year=int(y),**m) for y,m in mm.items()]).to_csv(folder/'training_metrics.csv',index=False)
        progress('rolling_training',completed=number,total=len(core),last_rule=cfg['id'])
        print(f'S70_TRAIN {number}/{len(core)} {cfg["id"]} complete',flush=True)
    for name in base_configs:
        trained[name]=json.loads((ROOT/'history_corrected/trials'/name/'training_metrics.json').read_text())
    configs={**base_configs,**{c['id']:c for c in core}}
    validations=[]; all_training=[]
    for year in range(2020,2026):
        rows=[dict(id=name,**mm[str(year)]) for name,mm in trained.items()]
        all_training.extend(dict(validation_year=year,**r) for r in rows)
        chosen=choose(rows)
        write_json(OUT/'history/rolling'/str(year)/'selected_training.json',{label:configs[name] for label,name in chosen.items()})
        ix=np.flatnonzero(np.char.startswith(panel['dates'],str(year)))
        for label,name in chosen.items():
            cfg=configs[name]; weights=targets(panel,feat,cfg)
            folder=OUT/'history/rolling'/str(year)/label
            m=detailed(panel,weights,cfg,folder,fingerprint,start=int(ix[0]),stop=int(ix[-1])+1)
            validations.append(dict(validation_year=year,candidate=label,rule=name,
                training_start=str(panel['dates'][0]),training_end=str(panel['dates'][ix[0]-1]),**m))
        progress('rolling_validation',completed=len(validations),total=18,validation_year=year)
        print(f'S70_ROLLING {year} complete',flush=True)
    pd.DataFrame(validations).to_csv(OUT/'history/rolling_validation.csv',index=False)
    pd.DataFrame(all_training).to_csv(OUT/'history/rolling_training_pool.csv',index=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['plan','search','delivery','all'],default='all')
    args=ap.parse_args()
    identity,fingerprint=input_identity()
    base_rows,base_configs=verify_baselines(identity)
    configs={**base_configs,**{c['id']:c for c in grid()}}
    design=dict(created_at_utc=stamp(),configs=grid(),input_identity=identity,
        input_fingerprint=fingerprint,core_execution_unchanged=True,new_trials=len(grid()),
        reused_baselines=len(base_rows),earlier_2026_exposure=True,search_reads_2026=False)
    gf=OUT/'GRID.json'
    if gf.exists():
        prior=json.loads(gf.read_text())
        if prior['input_fingerprint']!=fingerprint or prior['configs']!=grid(): raise RuntimeError('Predeclared design changed; use a disclosed new stage')
    else:
        write_json(gf,design)
        write_json(OUT/'ROLLING_CORE.json',dict(created_at_utc=stamp(),new_core=rolling_core(),
            baseline_ids=list(base_configs),selection='Predeclared24 pure-price rules + verified36 baseline training results; not chosen using fullperiod outcomes',
            revenue_profiles_in_rolling_core=False,qualification='same train-only original qualify'))
        pd.DataFrame(base_rows).to_csv(OUT/'trial_metrics.csv',index=False)
        persist_selection(base_rows,configs)
        progress('planned',new_trials=len(grid()),rolling_new_core=len(rolling_core()))
    if args.stage=='plan': return
    p=inject(load_panel(ROOT/'cache/history_ca_aligned.npz'),OUT/'revenue_asof_history.npz')
    assert str(p['dates'][0]).startswith('2017') and str(p['dates'][-1]).startswith('2025')
    feat=features(p)
    if args.stage in ['search','all']:
        rows,selected=search(p,feat,identity,fingerprint,configs,base_rows)
    else:
        selected=json.loads((OUT/'finalselected.json').read_text())
        rows=pd.read_csv(OUT/'trial_metrics.csv').to_dict('records')
    if args.stage=='search': return
    selected_delivery(p,feat,selected,fingerprint)
    rolling_delivery(p,feat,base_configs,fingerprint)
    final_identity,_=input_identity()
    if identity!=final_identity: raise AssertionError('Inputs or strategy programs changed while running')
    best=max((r for r in rows if r.get('qualified') and r.get('status')!='FAILED'),key=lambda r:r['asset_multiple'])
    write_json(OUT/'FREEZE70.json',dict(frozen_at_utc=stamp(),selected=selected,
        historical_panel_sha256=identity['panel_sha256'],revenue_cache_sha256=identity['revenue_cache_sha256'],
        code_hashes=identity['code_hashes'],grid_sha256=sha(OUT/'GRID.json'),
        rolling_core_sha256=sha(OUT/'ROLLING_CORE.json'),new_trials=len(grid()),
        earlier_2026_outcomes_seen=True,virgin_holdout=False,target_asset_multiple=70.,
        target_met=best['asset_multiple']>=70.,best_qualified_asset_multiple=best['asset_multiple']))
    progress('historical_complete',new_trials=len(grid()),reused_baselines=len(base_rows),
        target_met=best['asset_multiple']>=70.,best_qualified_asset_multiple=best['asset_multiple'],
        selected={k:v['id'] for k,v in selected.items()},selected_cost_datasets=12,
        rolling_datasets=18,fixed_rule_reset_datasets=27)
    print('S70_HISTORY_COMPLETE',flush=True)


if __name__=='__main__': main()
