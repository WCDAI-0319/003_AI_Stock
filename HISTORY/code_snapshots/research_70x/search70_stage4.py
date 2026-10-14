"""Volume/lifecycle study and cfg-aware cumulative final delivery."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
import numpy as np
import pandas as pd
import search70 as first
import search70_stage3 as third
import signals70
import signals70_stage2 as second
import signals70_stage4 as fourth

OUT=first.OUT;ROOT=first.ROOT;STAGE=OUT/'stage4'


def preserve():
    STAGE.mkdir(exist_ok=True)
    for name in ['trial_metrics.csv','selected.json','finalselected.json','SELECTION_STATUS.json','PROGRESS.json']:
        dest=OUT/'stage3'/('combined_'+name)
        if not dest.exists():shutil.copy2(OUT/name,dest)
    return pd.read_csv(OUT/'stage3/combined_trial_metrics.csv').to_dict('records')


def identity():
    current,_=third.identity();prior=json.loads((OUT/'stage3/GRID.json').read_text())['identity']
    if current!=prior:raise AssertionError('Immutable stage3 inputs/code changed')
    result={**current,'code_hashes':{**current['code_hashes'],**{
        str(p.relative_to(ROOT)).replace('\\','/'):first.sha(p) for p in
        [OUT/'signals70_stage4.py',OUT/'search70_stage4.py']}},
        'stage3_grid_sha256':first.sha(OUT/'stage3/GRID.json'),
        'stage3_results_sha256':first.sha(OUT/'stage3/combined_trial_metrics.csv')}
    return result,hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()


def canonical_rows(rows,configs):
    # Controls remain in trial ledgers, but identical economic rules enter choose once.
    unique={}
    for row in rows:
        if row.get('status')=='FAILED':continue
        cfg=configs[row['id']]
        key=(cfg.get('signal_id',cfg['id']),cfg.get('execution_buy_band',1.1),cfg.get('execution_sell_band',.9))
        if key not in unique or row.get('status')!='REUSED_VERIFIED_CONTROL':unique[key]=row
    return list(unique.values())


def select(rows,configs,final=False):
    pool=canonical_rows(rows,configs);chosen=first.choose(pool);selected={k:configs[n] for k,n in chosen.items()}
    top=max((r for r in pool if r['qualified']),key=lambda r:r['asset_multiple'])
    first.write_json(OUT/'selected.json',selected)
    if final:first.write_json(OUT/'finalselected.json',selected)
    first.write_json(OUT/'SELECTION_STATUS.json',dict(final=final,selected=chosen,
        best_qualified_id=top['id'],best_qualified_asset_multiple=top['asset_multiple'],target_met=top['asset_multiple']>=70,
        selection_data='2017-2025 only',virgin_2026_holdout=False,earlier_2026_outcomes_seen_by_root=True,
        recorded_cells=len(rows),canonical_economic_rules=len(pool),identical_control_aliases_removed=True))
    return selected,top


def distinct_final(panel,feat,rows,configs):
    pool=canonical_rows(rows,configs);removed=[]
    while True:
        chosen=first.choose(pool);seen={};hashes={};duplicate=None
        for label,name in chosen.items():
            cfg=configs[name];weights=fourth.targets(panel,feat,cfg)
            key=(hashlib.sha256(np.ascontiguousarray(weights).tobytes()).hexdigest(),
                cfg.get('execution_buy_band',1.1),cfg.get('execution_sell_band',.9))
            hashes[label]=dict(target_sha256=key[0],buy_band=key[1],sell_band=key[2])
            if key in seen:duplicate=name;removed.append(dict(alias=name,canonical=seen[key]));break
            seen[key]=name
        if duplicate is None:break
        pool=[r for r in pool if r['id']!=duplicate]
    selected={label:configs[name] for label,name in chosen.items()}
    for name in ['selected.json','finalselected.json']:first.write_json(OUT/name,selected)
    first.write_json(STAGE/'selected_target_distinctness.json',dict(selected=chosen,target_hashes=hashes,
        identical_actual_target_and_execution_aliases_removed=removed,all_three_distinct=True))
    return selected


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['plan','search','delivery','all'],default='all');args=ap.parse_args()
    prior=preserve();ident,fingerprint=identity();_,base=first.verify_baselines(ident)
    third_grid=json.loads((OUT/'stage3/GRID.json').read_text())['configs']
    configs={**base,**{c['id']:c for c in signals70.grid()+second.grid()+third_grid+fourth.grid()}}
    core3=json.loads((OUT/'stage3/ROLLING_CORE.json').read_text())['stage3_core']
    core=signals70.rolling_core()+second.rolling_core()+core3+fourth.rolling_core()
    declaration=dict(created_at_utc=first.stamp(),identity=ident,input_fingerprint=fingerprint,configs=fourth.grid(),
        new_simulations=135,reused_controls=9,adaptive_historical_extension=True,no_2026_reads=True,prior_best=max(r['asset_multiple'] for r in prior if r['qualified']))
    gf=STAGE/'GRID.json'
    if gf.exists():
        old=json.loads(gf.read_text());assert old['input_fingerprint']==fingerprint and old['configs']==fourth.grid()
    else:
        assert declaration['prior_best']<70
        first.write_json(gf,declaration)
        first.write_json(STAGE/'ROLLING_CORE.json',dict(new_core=fourth.rolling_core(),all_new_core=core,baseline_ids=list(base),
            fullperiod_adaptive_top6_excluded=True,new_core_count=len(core),cumulative_training_pool=len(core)+len(base)))
    if args.stage=='plan':return
    panel=first.inject(first.load_panel(ROOT/'cache/history_ca_aligned.npz'),OUT/'revenue_asof_history.npz')
    assert str(panel['dates'][-1])<'2026-01-01';feat=fourth.features(panel);rows=list(prior)
    # Generic stage3 trial writer routes its feature-compatible target function in memory.
    third.signals=fourth
    if args.stage in ['search','all']:
        prior_by={r['id']:r for r in prior}
        for number,cfg in enumerate(fourth.grid(),1):
            folder=STAGE/'trials'/cfg['id'];folder.mkdir(parents=True,exist_ok=True);record=folder/'trial.json'
            if record.exists():
                data=json.loads(record.read_text());assert data['fingerprint']==first.signature(fingerprint,cfg,fee=.001);row=data['summary']
            elif cfg.get('signal_id'):
                old=second.config(cfg['mixture'],cfg['n'],5)
                np.testing.assert_array_equal(fourth.targets(panel,feat,cfg),second.targets(panel,feat,old))
                row={**prior_by[cfg['signal_id']],'id':cfg['id'],'origin':'stage4','status':'REUSED_VERIFIED_CONTROL'}
                first.write_json(record,dict(fingerprint=first.signature(fingerprint,cfg,fee=.001),config=cfg,
                    summary=row,reused_signal_id=cfg['signal_id'],exact_full_historical_target_parity=True,recorded_at_utc=first.stamp()))
            else:
                row=third.store_trial(panel,feat,cfg,folder,fingerprint);row['origin']='stage4'
                data=json.loads(record.read_text());data['summary']=row;first.write_json(record,data)
            rows.append(row);pd.DataFrame(rows).to_csv(OUT/'trial_metrics.csv',index=False)
            pd.DataFrame(rows[len(prior):]).to_csv(STAGE/'trial_metrics.csv',index=False)
            selected,top=select(rows,configs)
            first.progress('stage4_search',completed=number,total=len(fourth.grid()),best_qualified_asset_multiple=top['asset_multiple'],target_met=top['asset_multiple']>=70)
            print(f'S70_STAGE4 {number}/{len(fourth.grid())} {cfg["id"]} multiple={row.get("asset_multiple",float("nan")):.5f} qualified={row["qualified"]} best={top["asset_multiple"]:.5f}',flush=True)
            if all(r['status']=='FAILED' for r in rows[-3:]):raise RuntimeError('Three preserved failures')
        selected,top=select(rows,configs,final=True);first.write_json(STAGE/'selection.json',selected)
        first.progress('stage4_search_complete',completed=len(fourth.grid()),total=len(fourth.grid()),best_qualified_asset_multiple=top['asset_multiple'],target_met=top['asset_multiple']>=70)
    else:
        rows=pd.read_csv(OUT/'trial_metrics.csv').to_dict('records');selected,top=select(rows,configs,final=True)
    selected=distinct_final(panel,feat,rows,configs)
    first.write_json(STAGE/'selection.json',selected)
    if args.stage=='search':return
    third.selected_delivery(panel,feat,selected,fingerprint,features=fourth.features,targets=fourth.targets)
    third.rolling_delivery(panel,feat,base,fingerprint,core,targets=fourth.targets)
    current,_=identity()
    if current!=ident:raise AssertionError('Strategy inputs/code changed during stage4')
    final_hashes={**ident['code_hashes'],**{str(p.relative_to(ROOT)).replace('\\','/'):first.sha(p)
        for p in [OUT/'forward70.py',OUT/'daily70.py',OUT/'audit70.py',OUT/'report70.py']}}
    first.write_json(OUT/'FREEZE70.json',dict(frozen_at_utc=first.stamp(),selected=selected,
        historical_panel_sha256=ident['panel_sha256'],revenue_cache_sha256=ident['revenue_cache_sha256'],
        code_hashes=final_hashes,grid_hashes={str(p.relative_to(OUT)).replace('\\','/'):first.sha(p) for p in
            [OUT/'GRID.json',OUT/'stage2/GRID.json',OUT/'stage3/GRID.json',STAGE/'GRID.json',STAGE/'ROLLING_CORE.json']},
        new_unique_simulations=721,reused_baselines=36,repeated_control_cells=18,total_recorded_cells=775,
        canonical_selection_rules=len(canonical_rows(rows,configs)),earlier_2026_outcomes_seen=True,virgin_holdout=False,
        adaptive_historical_search=True,search_reads_2026=False,target_asset_multiple=70.,target_met=top['asset_multiple']>=70.,
        best_qualified_asset_multiple=top['asset_multiple'],final_signal_module='signals70_stage4',execution_adapter='limit_adapter',
        finite_search_does_not_prove_70x_impossible=True))
    first.progress('historical_complete',selected={k:v['id'] for k,v in selected.items()},
        selected_cost_datasets=12,rolling_datasets=18,fixed_rule_reset_datasets=27,new_unique_simulations=721,
        total_recorded_cells=len(rows),best_qualified_asset_multiple=top['asset_multiple'],target_met=top['asset_multiple']>=70.)
    print('S70_STAGE4_HISTORY_COMPLETE',flush=True)


if __name__=='__main__':main()
