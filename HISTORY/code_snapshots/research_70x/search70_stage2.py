"""Disclosed adaptive second stage; preserves stage1 and routes generic delivery.

The stage1 helper's in-memory features/targets/rolling-core bindings are routed
to this stage's backward-compatible signal adapter for final delivery only.
No stage1/core source file is changed or completed stage1 simulation rerun.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import time
import traceback
import numpy as np
import pandas as pd
import search70 as first
import signals70
import signals70_stage2 as second

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
STAGE=OUT/'stage2'


def preserve_first():
    folder=OUT/'stage1';folder.mkdir(exist_ok=True)
    for name in ['trial_metrics.csv','selected.json','finalselected.json','SELECTION_STATUS.json','PROGRESS.json']:
        if not (folder/name).exists():shutil.copy2(OUT/name,folder/name)
    rows=pd.read_csv(folder/'trial_metrics.csv').to_dict('records')
    assert sum(r['status']=='COMPLETE' for r in rows)==252
    return rows


def identity():
    original=json.loads((OUT/'GRID.json').read_text())['input_identity']
    current,_=first.input_identity()
    if original!=current:raise AssertionError('Immutable first-stage inputs/code changed')
    hashes={**current['code_hashes'],**{str(x.relative_to(ROOT)).replace('\\','/'):first.sha(x)
        for x in [OUT/'signals70_stage2.py',OUT/'search70_stage2.py']}}
    result=dict(**{k:v for k,v in current.items() if k!='code_hashes'},code_hashes=hashes,
        stage1_grid_sha256=first.sha(OUT/'GRID.json'),
        stage1_metrics_sha256=first.sha(OUT/'stage1/trial_metrics.csv'))
    return result,hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['plan','search','all','delivery'],default='all')
    args=ap.parse_args()
    prior_rows=preserve_first()
    ident,fingerprint=identity()
    _,baseline_configs=first.verify_baselines(ident)
    configs={**baseline_configs,**{c['id']:c for c in signals70.grid()},
             **{c['id']:c for c in second.grid()}}
    STAGE.mkdir(exist_ok=True)
    design=dict(created_at_utc=first.stamp(),configs=second.grid(),identity=ident,
        input_fingerprint=fingerprint,new_trials=len(second.grid()),
        justification='Qualified stage1 fast-multiscale frontier27.21x; disclosed adaptive historical neighborhood search',
        rules='Unchanged core engine,10bps fee,qualify and choose; no2026 observations',
        helper_routing='Generic stage1 detailed/rolling helpers use backward-compatible stage2 feature/target adapter in memory; source bytes unchanged')
    gf=STAGE/'GRID.json'
    if gf.exists():
        previous=json.loads(gf.read_text())
        if previous['input_fingerprint']!=fingerprint or previous['configs']!=second.grid():raise RuntimeError('Declared stage2 changed')
    else:
        first.write_json(gf,design)
        first.write_json(STAGE/'ROLLING_CORE.json',dict(created_at_utc=first.stamp(),
            stage2_core=second.rolling_core(),stage1_core=signals70.rolling_core(),
            baseline_ids=list(baseline_configs),
            reason='Fixed predeclared12 stage2 +24 stage1 +36 original train pool, never chosen by fullperiod ranking'))
        first.progress('stage2_planned',new_trials=len(second.grid()),completed_stage1_trials=252)
    if args.stage=='plan':return
    panel=first.inject(first.load_panel(ROOT/'cache/history_ca_aligned.npz'),OUT/'revenue_asof_history.npz')
    assert str(panel['dates'][-1])<'2026-01-01'
    feat=second.features(panel)
    rows=list(prior_rows)
    if args.stage in ['search','all']:
        started=time.perf_counter()
        for number,cfg in enumerate(second.grid(),1):
            folder=STAGE/'trials'/cfg['id'];folder.mkdir(parents=True,exist_ok=True)
            sig=first.signature(fingerprint,cfg,fee=.001,stop=None)
            record=folder/'trial.json'
            if record.exists():
                data=json.loads(record.read_text())
                if data['fingerprint']!=sig:raise RuntimeError('Stale stage2 trial')
                row=data['summary']
            else:
                began=time.perf_counter()
                try:
                    weights=second.targets(panel,feat,cfg)
                    result=first.simulate(panel,weights,.001,detailed=False)
                    m=first.metric(result)
                    row=dict(id=cfg['id'],**m,qualified=first.qualify(m),status='COMPLETE',origin='stage2',
                        qualification_failure=first.fail_reasons(m),elapsed_seconds=time.perf_counter()-began)
                    first.write_json(folder/'metrics.json',m)
                    first.write_json(folder/'annual_returns.json',result['metrics']['annual_returns'])
                    first.write_json(folder/'drawdown_episodes.json',result['metrics']['drawdown_episodes'])
                    pd.DataFrame(result['stock_contribution'].items(),columns=['code','net_pnl']).to_csv(folder/'stock_attribution.csv',index=False)
                    np.savez_compressed(folder/'daily_compact.npz',**{k:result[k] for k in
                        ['dates','nav','cash','exposure','concentration','count','order_count','fill_count','fees']})
                    np.savez_compressed(folder/'state.npz',**result['state'])
                    del weights,result
                except Exception as exc:
                    row=dict(id=cfg['id'],qualified=False,status='FAILED',origin='stage2',
                        error=f'{type(exc).__name__}: {exc}',traceback=traceback.format_exc(),
                        elapsed_seconds=time.perf_counter()-began)
                first.write_json(record,dict(fingerprint=sig,config=cfg,summary=row,recorded_at_utc=first.stamp()))
            rows.append(row)
            pd.DataFrame(rows).to_csv(OUT/'trial_metrics.csv',index=False)
            pd.DataFrame([r for r in rows if r.get('origin')=='stage2']).to_csv(STAGE/'trial_metrics.csv',index=False)
            selected,top=first.persist_selection(rows,configs)
            first.progress('stage2_search',completed=number,total=len(second.grid()),
                completed_stage1_trials=252,cumulative_pool_size=len(rows),
                best_qualified_asset_multiple=top['asset_multiple'],target_met=top['asset_multiple']>=70.,
                elapsed_seconds=time.perf_counter()-started,last_trial_seconds=row.get('elapsed_seconds'))
            print(f'S70_STAGE2 {number}/{len(second.grid())} {cfg["id"]} '
                  f'multiple={row.get("asset_multiple",float("nan")):.5f} qualified={row["qualified"]} '
                  f'seconds={row.get("elapsed_seconds",0):.2f} best={top["asset_multiple"]:.5f}',flush=True)
            if all(r['status']=='FAILED' for r in rows[-3:]):raise RuntimeError('Three consecutive preserved failures')
        selected,top=first.persist_selection(rows,configs,final=True)
        first.write_json(STAGE/'selection.json',selected)
        first.progress('stage2_search_complete',completed=len(second.grid()),total=len(second.grid()),
            completed_stage1_trials=252,best_qualified_asset_multiple=top['asset_multiple'],target_met=top['asset_multiple']>=70.)
    else:
        rows=pd.read_csv(OUT/'trial_metrics.csv').to_dict('records')
        selected=json.loads((OUT/'finalselected.json').read_text())
    if args.stage=='search':return
    # Generic helper dispatch only; original source/engine/qualification remain immutable.
    first.targets=second.targets
    first.features=second.features
    first.rolling_core=lambda:signals70.rolling_core()+second.rolling_core()
    first.selected_delivery(panel,feat,selected,fingerprint)
    first.rolling_delivery(panel,feat,baseline_configs,fingerprint)
    final_ident,_=identity()
    if final_ident!=ident:raise AssertionError('Locked inputs/strategy changed during stage2')
    best=max((r for r in rows if r.get('qualified') and r.get('status')!='FAILED'),key=lambda r:r['asset_multiple'])
    first.write_json(OUT/'FREEZE70.json',dict(frozen_at_utc=first.stamp(),selected=selected,
        historical_panel_sha256=ident['panel_sha256'],revenue_cache_sha256=ident['revenue_cache_sha256'],
        code_hashes=ident['code_hashes'],stage1_grid_sha256=first.sha(OUT/'GRID.json'),
        stage2_grid_sha256=first.sha(STAGE/'GRID.json'),rolling_core_sha256=first.sha(STAGE/'ROLLING_CORE.json'),
        new_trials=514,reused_baselines=36,total_selection_pool=550,
        earlier_2026_outcomes_seen=True,virgin_holdout=False,
        adaptive_historical_search=True,target_asset_multiple=70.,
        target_met=best['asset_multiple']>=70.,best_qualified_asset_multiple=best['asset_multiple']))
    first.progress('historical_complete',new_trials=514,reused_baselines=36,total_selection_pool=550,
        best_qualified_asset_multiple=best['asset_multiple'],target_met=best['asset_multiple']>=70.,
        selected={k:v['id'] for k,v in selected.items()},selected_cost_datasets=12,
        rolling_datasets=18,fixed_rule_reset_datasets=27)
    print('S70_STAGE2_HISTORY_COMPLETE',flush=True)


if __name__=='__main__':main()
