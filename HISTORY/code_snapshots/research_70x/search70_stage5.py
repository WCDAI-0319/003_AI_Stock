"""Fixed tracking-threshold extension; cumulative selection and final ledger."""
import argparse
import hashlib
import json
import shutil
import numpy as np
import pandas as pd
import search70 as first
import search70_stage3 as third
import search70_stage4 as fourth
import signals70
import signals70_stage2 as second
import signals70_stage4 as signals
import tracking_adapter
import run_delivery70 as reuse

OUT=first.OUT;ROOT=first.ROOT;STAGE=OUT/'stage5'
_DETAILED=third.detailed


def key(cfg):return (cfg.get('signal_id',cfg['id']),cfg.get('execution_buy_band',1.1),
    cfg.get('execution_sell_band',.9),cfg.get('execution_min_error',.005))


def canonical_rows(rows,configs):
    unique={}
    for r in rows:
        if r.get('status')=='FAILED':continue
        k=key(configs[r['id']])
        if k not in unique or r.get('status')!='REUSED_VERIFIED_CONTROL':unique[k]=r
    return list(unique.values())


def preserve():
    checkpoint=OUT/'stage4'
    if not (checkpoint/'FREEZE70.json').exists():
        freeze=json.loads((OUT/'FREEZE70.json').read_text())
        assert freeze['total_recorded_cells']==775 and not freeze['target_met']
        for name in ['trial_metrics.csv','selected.json','finalselected.json','SELECTION_STATUS.json','PROGRESS.json','FREEZE70.json']:
            shutil.copy2(OUT/name,checkpoint/name if name=='FREEZE70.json' else checkpoint/('combined_'+name))
        source=(OUT/'history').resolve();target=(checkpoint/'history').resolve()
        assert source.parent==OUT.resolve() and target.is_relative_to(OUT.resolve()) and source.name=='history'
        assert not target.exists()
        shutil.move(str(source),str(target))
        freeze['provisional_stage4_checkpoint']=True;freeze['pending_stage5']=True
        first.write_json(OUT/'FREEZE70.json',freeze)
    STAGE.mkdir(exist_ok=True)
    return pd.read_csv(checkpoint/'combined_trial_metrics.csv').to_dict('records')


def identity():
    current,_=fourth.identity();prior=json.loads((OUT/'stage4/GRID.json').read_text())['identity']
    if current!=prior:raise AssertionError('Immutable stage4 programs/data changed')
    freeze=json.loads((OUT/'stage4/FREEZE70.json').read_text())
    for name,value in freeze['code_hashes'].items():
        # Root integration changes from limit to tracking are declared, not old strategy changes.
        if name in current['code_hashes']:assert first.sha(ROOT/name)==value
    result={**current,'code_hashes':{**current['code_hashes'],**{str(p.relative_to(ROOT)).replace('\\','/'):first.sha(p)
        for p in [OUT/'tracking_adapter.py',OUT/'search70_stage5.py',OUT/'run_delivery70.py']}},
        'stage4_grid_sha256':first.sha(OUT/'stage4/GRID.json'),
        'stage4_results_sha256':first.sha(OUT/'stage4/combined_trial_metrics.csv'),
        'stage4_freeze_sha256':first.sha(OUT/'stage4/FREEZE70.json')}
    return result,hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()


def policy(cfg,error):
    return {**cfg,'signal_id':cfg.get('signal_id',cfg['id']),'control_rule_id':cfg['id'],
        'execution_min_error':error,'tracking_stage':5,'id':cfg['id']+f'_T{round(error*10000)}'}


def design(rows,base):
    third_grid=json.loads((OUT/'stage3/GRID.json').read_text())['configs']
    configs={**base,**{c['id']:c for c in signals70.grid()+second.grid()+third_grid+signals.grid()}}
    ranked=sorted([r for r in canonical_rows(rows,configs) if r['qualified']],key=lambda r:(-r['asset_multiple'],r['id']))
    top=ranked[:3]
    original=json.loads((ROOT/'history_corrected/selected.json').read_text())
    fixed=[base[original['Candidate1']],base[original['Candidate2']]]
    drift=signals.config('m10_20_60',12,'none','buffer2_drift')
    assert next(r for r in rows if r['id']==drift['id'])['qualified']
    pool=[configs[r['id']] for r in top]+fixed+[drift]
    assert len({key(c) for c in pool})==6
    grid=[policy(c,error) for c in pool for error in tracking_adapter.THRESHOLDS]
    core=[policy(c,error) for c in fixed for error in [.001,.002,.01,.02]]
    return configs,grid,core,top


def select(rows,configs,panel=None,feat=None,final=False):
    pool=canonical_rows(rows,configs);removed=[]
    while True:
        chosen=first.choose(pool);hashes={};seen={};duplicate=None
        if panel is not None:
            for label,name in chosen.items():
                cfg=configs[name];w=signals.targets(panel,feat,cfg)
                h=hashlib.sha256(np.ascontiguousarray(w).tobytes()).hexdigest()
                actual=(h,*key(cfg)[1:]);hashes[label]=dict(target_sha256=h,buy_band=actual[1],sell_band=actual[2],min_error=actual[3])
                if actual in seen:duplicate=name;removed.append(dict(alias=name,canonical=seen[actual]));break
                seen[actual]=name
        if duplicate is None:break
        pool=[r for r in pool if r['id']!=duplicate]
    selected={label:configs[name] for label,name in chosen.items()};top=max((r for r in pool if r['qualified']),key=lambda r:r['asset_multiple'])
    first.write_json(OUT/'selected.json',selected)
    if final:
        first.write_json(OUT/'finalselected.json',selected)
        first.write_json(STAGE/'selected_target_distinctness.json',dict(selected=chosen,target_and_execution_hashes=hashes,
            removed=removed,all_three_distinct=True))
    first.write_json(OUT/'SELECTION_STATUS.json',dict(final=final,selected=chosen,best_qualified_id=top['id'],
        best_qualified_asset_multiple=top['asset_multiple'],target_met=top['asset_multiple']>=70,
        recorded_cells=len(rows),canonical_economic_rules=len(pool),selection_data='2017-2025 only',
        virgin_2026_holdout=False,earlier_2026_outcomes_seen_by_root=True,actual_target_distinctness_verified=final))
    return selected,top


def comparable(cfg):
    if cfg is None:return None
    return {k:v for k,v in cfg.items() if k not in ['id','signal_id','control_rule_id','tracking_stage','execution_min_error']}


def reused_detailed(panel,weights,cfg,folder,fingerprint,fee=.001,**kwargs):
    source=OUT/'stage4/history'/folder.relative_to(OUT/'history')
    sf=source/'delivery_fingerprint.json'
    if sf.exists() and cfg is not None and cfg.get('execution_min_error',.005)==.005:
        old=json.loads(sf.read_text())
        same=(comparable(old['config'])==comparable(cfg) and old['fee']==fee and
            {k:v for k,v in old.items() if k not in ['input_fingerprint','config','fee']}==kwargs)
        if same and not (folder/'delivery_fingerprint.json').exists():
            folder.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(source,folder)
            first.write_json(folder/'delivery_fingerprint.json',first.signature(fingerprint,cfg,fee=fee,**kwargs))
            first.write_json(folder/'stage4_reuse.json',dict(source=str(source.relative_to(OUT)).replace('\\','/'),
                source_fingerprint_sha256=first.sha(sf),exact_same_signal_and_execution=True,
                source_metrics_sha256=first.sha(source/'metrics.json')))
            return json.loads((folder/'metrics.json').read_text())
    # This verifies/reuses original0050/baseline costs, or dispatches cfg-aware tracking.
    return reuse.reuse_detailed(panel,weights,cfg,folder,fingerprint,fee,**kwargs)


def rolling(panel,feat,base,core,fingerprint):
    old_core=json.loads((OUT/'stage4/ROLLING_CORE.json').read_text())['all_new_core'];trained={};provenance=[]
    old_fingerprint=json.loads((OUT/'stage4/GRID.json').read_text())['input_fingerprint']
    for cfg in old_core:
        folder=OUT/'rolling_training'/cfg['id'];sf=folder/'fingerprint.json';tf=folder/'training_metrics.json'
        assert json.loads(sf.read_text())==first.signature(old_fingerprint,cfg)
        mm=json.loads(tf.read_text());assert set(mm)=={str(y) for y in range(2020,2026)}
        trained[cfg['id']]=mm;provenance.append(dict(id=cfg['id'],metrics_sha256=first.sha(tf),fingerprint_sha256=first.sha(sf)))
    first.write_json(STAGE/'reused_training_manifest.json',provenance)
    for number,cfg in enumerate(core,1):
        folder=STAGE/'rolling_training'/cfg['id'];folder.mkdir(parents=True,exist_ok=True)
        tf=folder/'training_metrics.json';sf=folder/'fingerprint.json';sig=first.signature(fingerprint,cfg)
        if sf.exists():assert json.loads(sf.read_text())==sig
        mm=json.loads(tf.read_text()) if tf.exists() else {};weights=signals.targets(panel,feat,cfg)
        for year in range(2020,2026):
            if str(year) in mm:continue
            stop=int(np.flatnonzero(np.char.startswith(panel['dates'],str(year)))[0])
            r=tracking_adapter.simulate(panel,weights,.001,cfg,stop=stop);m=first.metric(r)
            m.update(qualified=first.qualify(m),training_end=str(panel['dates'][stop-1]),qualification_failure=first.fail_reasons(m))
            mm[str(year)]=m;first.write_json(tf,mm);first.write_json(sf,sig)
        trained[cfg['id']]=mm
        pd.DataFrame([dict(validation_year=int(y),**m) for y,m in mm.items()]).to_csv(folder/'training_metrics.csv',index=False)
        first.progress('stage5_rolling_training',completed=number,total=len(core));print(f'S70_STAGE5_TRAIN {number}/{len(core)} complete',flush=True)
    for name in base:trained[name]=json.loads((ROOT/'history_corrected/trials'/name/'training_metrics.json').read_text())
    configs={**base,**{c['id']:c for c in old_core+core}};alltrain=[];validations=[]
    for year in range(2020,2026):
        rows=[dict(id=name,**mm[str(year)]) for name,mm in trained.items()]
        alltrain.extend(dict(validation_year=year,**r) for r in rows);chosen=first.choose(canonical_rows(rows,configs))
        first.write_json(OUT/'history/rolling'/str(year)/'selected_training.json',{label:configs[name] for label,name in chosen.items()})
        ix=np.flatnonzero(np.char.startswith(panel['dates'],str(year)))
        for label,name in chosen.items():
            cfg=configs[name];weights=signals.targets(panel,feat,cfg)
            m=third.detailed(panel,weights,cfg,OUT/'history/rolling'/str(year)/label,fingerprint,start=int(ix[0]),stop=int(ix[-1])+1)
            validations.append(dict(validation_year=year,candidate=label,rule=name,training_start=str(panel['dates'][0]),
                training_end=str(panel['dates'][ix[0]-1]),**m))
        first.progress('stage5_rolling_validation',completed=len(validations),total=18);print(f'S70_STAGE5_ROLLING {year} complete',flush=True)
    pd.DataFrame(validations).to_csv(OUT/'history/rolling_validation.csv',index=False)
    pd.DataFrame(alltrain).to_csv(OUT/'history/rolling_training_pool.csv',index=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['plan','search','delivery','all'],default='all');args=ap.parse_args()
    prior=preserve();ident,fingerprint=identity();_,base=first.verify_baselines(ident)
    configs,grid,core,top=design(prior,base);configs.update({c['id']:c for c in grid})
    gf=STAGE/'GRID.json';declaration=dict(created_at_utc=first.stamp(),identity=ident,input_fingerprint=fingerprint,
        configs=grid,new_simulations=30,reused_controls=6,historical_top3_evidence=top,adaptive_selection=True,no2026reads=True)
    if gf.exists():
        previous=json.loads(gf.read_text());assert previous['input_fingerprint']==fingerprint and previous['configs']==grid
    else:
        first.write_json(gf,declaration);first.write_json(STAGE/'ROLLING_CORE.json',dict(new_core=core,
            existing_core_sha256=first.sha(OUT/'stage4/ROLLING_CORE.json'),training_pool_size=100,historical_top3_excluded=True))
    if args.stage=='plan':return
    panel=first.inject(first.load_panel(ROOT/'cache/history_ca_aligned.npz'),OUT/'revenue_asof_history.npz')
    assert str(panel['dates'][-1])<'2026-01-01';feat=signals.features(panel);rows=list(prior)
    third.signals=signals;third.limit_adapter=tracking_adapter;third.detailed=reused_detailed
    if args.stage in ['search','all']:
        by={r['id']:r for r in prior}
        for number,cfg in enumerate(grid,1):
            folder=STAGE/'trials'/cfg['id'];folder.mkdir(parents=True,exist_ok=True);record=folder/'trial.json'
            if record.exists():
                data=json.loads(record.read_text());assert data['fingerprint']==first.signature(fingerprint,cfg,fee=.001);row=data['summary']
            elif cfg['execution_min_error']==.005:
                row={**by[cfg['control_rule_id']],'id':cfg['id'],'status':'REUSED_VERIFIED_CONTROL','origin':'stage5'}
                first.write_json(record,dict(fingerprint=first.signature(fingerprint,cfg,fee=.001),config=cfg,summary=row,
                    exact_tracking_control_parity_verified=True,recorded_at_utc=first.stamp()))
            else:
                row=third.store_trial(panel,feat,cfg,folder,fingerprint);row['origin']='stage5'
                data=json.loads(record.read_text());data['summary']=row;first.write_json(record,data)
            rows.append(row);pd.DataFrame(rows).to_csv(OUT/'trial_metrics.csv',index=False)
            pd.DataFrame(rows[len(prior):]).to_csv(STAGE/'trial_metrics.csv',index=False)
            selected,best=select(rows,configs)
            first.progress('stage5_search',completed=number,total=len(grid),best_qualified_asset_multiple=best['asset_multiple'],target_met=best['asset_multiple']>=70)
            print(f'S70_STAGE5 {number}/{len(grid)} {cfg["id"]} multiple={row.get("asset_multiple",float("nan")):.5f} qualified={row["qualified"]} best={best["asset_multiple"]:.5f}',flush=True)
            if all(r['status']=='FAILED' for r in rows[-3:]):raise RuntimeError('Three preserved failures')
    else:rows=pd.read_csv(OUT/'trial_metrics.csv').to_dict('records')
    selected,best=select(rows,configs,panel,feat,final=True);first.write_json(STAGE/'selection.json',selected)
    if args.stage=='search':return
    third.selected_delivery(panel,feat,selected,fingerprint,features=signals.features,targets=signals.targets)
    rolling(panel,feat,base,core,fingerprint)
    current,_=identity()
    if current!=ident:raise AssertionError('Inputs/strategy changed during stage5')
    hashes={**ident['code_hashes'],**{str(p.relative_to(ROOT)).replace('\\','/'):first.sha(p) for p in
        [OUT/'forward70.py',OUT/'daily70.py',OUT/'audit70.py',OUT/'report70.py']}}
    first.write_json(OUT/'FREEZE70.json',dict(frozen_at_utc=first.stamp(),selected=selected,historical_panel_sha256=ident['panel_sha256'],
        revenue_cache_sha256=ident['revenue_cache_sha256'],code_hashes=hashes,stage5_grid_sha256=first.sha(gf),
        new_unique_simulations=751,reused_baselines=36,repeated_control_cells=24,total_recorded_cells=811,
        canonical_selection_rules=len(canonical_rows(rows,configs)),earlier_2026_outcomes_seen=True,virgin_holdout=False,
        adaptive_historical_search=True,search_reads_2026=False,target_asset_multiple=70.,target_met=best['asset_multiple']>=70.,
        best_qualified_asset_multiple=best['asset_multiple'],final_signal_module='signals70_stage4',execution_adapter='tracking_adapter',
        finite_search_does_not_prove_70x_impossible=True,previous_stage4_checkpoint='stage4/FREEZE70.json'))
    first.progress('historical_complete',selected={k:v['id'] for k,v in selected.items()},selected_cost_datasets=12,
        rolling_datasets=18,fixed_rule_reset_datasets=27,new_unique_simulations=751,total_recorded_cells=len(rows),
        best_qualified_asset_multiple=best['asset_multiple'],target_met=best['asset_multiple']>=70)
    print('S70_STAGE5_HISTORY_COMPLETE',flush=True)


if __name__=='__main__':main()
