"""Adaptive historical order-price study; every simulation uses cfg policy."""
import argparse
import hashlib
import json
import shutil
import time
import traceback
from pathlib import Path
import numpy as np
import pandas as pd
import search70 as first
import search70_stage2 as stage2
import signals70
import signals70_stage2 as signals
import limit_adapter

OUT=first.OUT;ROOT=first.ROOT;STAGE=OUT/'stage3'


def preserve():
    STAGE.mkdir(exist_ok=True)
    for name in ['trial_metrics.csv','selected.json','finalselected.json','SELECTION_STATUS.json','PROGRESS.json']:
        dest=OUT/'stage2'/('combined_'+name)
        if not dest.exists():shutil.copy2(OUT/name,dest)
    return pd.read_csv(OUT/'stage2/combined_trial_metrics.csv').to_dict('records')


def identity():
    current,_=stage2.identity()
    prior=json.loads((OUT/'stage2/GRID.json').read_text())['identity']
    if current!=prior:raise AssertionError('Immutable stage2 inputs/code changed')
    result={**current,'code_hashes':{**current['code_hashes'],**{
        str(p.relative_to(ROOT)).replace('\\','/'):first.sha(p) for p in
        [OUT/'limit_adapter.py',OUT/'search70_stage3.py']}},
        'stage2_grid_sha256':first.sha(OUT/'stage2/GRID.json'),
        'stage2_results_sha256':first.sha(OUT/'stage2/combined_trial_metrics.csv')}
    return result,hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()


def policy(cfg,buy,sell):
    return {**cfg,'signal_id':cfg.get('signal_id',cfg['id']),'execution_stage':3,
        'execution_buy_band':buy,'execution_sell_band':sell,
        'id':f'{cfg.get("signal_id",cfg["id"])}_B{round(buy*100)}S{round(sell*100)}'}


def design(rows,base):
    configs={**base,**{c['id']:c for c in signals70.grid()+signals.grid()}}
    top=sorted([r for r in rows if r['qualified'] and r['status']!='FAILED'],
        key=lambda r:(-r['asset_multiple'],r['id']))[:6]
    selected=json.loads((ROOT/'history_corrected/selected.json').read_text())
    pool=[configs[r['id']] for r in top]+[base[name] for name in selected.values()]
    assert len({c['id'] for c in pool})==9
    grid=[policy(c,b,s) for c in pool for b,s in limit_adapter.SCHEMES]
    fixed=[base[name] for name in selected.values()]+[signals.config('m10_20_60',9,5)]
    core=[policy(c,b,s) for c in fixed for b,s in [(.99,1.),(.97,1.)]]
    return configs,grid,core,top


def store_trial(panel,feat,cfg,folder,fingerprint):
    began=time.perf_counter()
    try:
        result=limit_adapter.simulate(panel,signals.targets(panel,feat,cfg),.001,cfg,detailed=False)
        m=first.metric(result)
        row=dict(id=cfg['id'],**m,qualified=first.qualify(m),status='COMPLETE',origin='stage3',
            qualification_failure=first.fail_reasons(m),elapsed_seconds=time.perf_counter()-began)
        first.write_json(folder/'metrics.json',m)
        for key in ['annual_returns','drawdown_episodes']:first.write_json(folder/(key+'.json'),result['metrics'][key])
        pd.DataFrame(result['stock_contribution'].items(),columns=['code','net_pnl']).to_csv(folder/'stock_attribution.csv',index=False)
        np.savez_compressed(folder/'daily_compact.npz',**{k:result[k] for k in
            ['dates','nav','cash','exposure','concentration','count','order_count','fill_count','fees']})
        np.savez_compressed(folder/'state.npz',**result['state'])
    except Exception as exc:
        row=dict(id=cfg['id'],qualified=False,status='FAILED',origin='stage3',
            error=f'{type(exc).__name__}: {exc}',traceback=traceback.format_exc(),elapsed_seconds=time.perf_counter()-began)
    first.write_json(folder/'trial.json',dict(fingerprint=first.signature(fingerprint,cfg,fee=.001),
        config=cfg,summary=row,recorded_at_utc=first.stamp()))
    return row


def detailed(panel,weights,cfg,folder,fingerprint,fee=.001,**kwargs):
    sig=first.signature(fingerprint,cfg,fee=fee,**kwargs);sf=folder/'delivery_fingerprint.json'
    if (folder/'metrics.json').exists() and sf.exists():
        if json.loads(sf.read_text())!=sig:raise RuntimeError(f'Stale delivery {folder}')
        return json.loads((folder/'metrics.json').read_text())
    result=limit_adapter.simulate(panel,weights,fee,cfg,detailed=True,**kwargs)
    m=first.metric(result);first.save_result(result,folder)
    first.write_json(folder/'metrics.json',m);first.write_json(sf,sig)
    return m


def selected_delivery(panel,feat,selected,fingerprint,features=signals.features,targets=signals.targets):
    compare=[];annual=[];costs=[];robust=[];resets=[]
    stress={**panel,'actions':panel['actions'].copy()};stress['actions'][:,panel['codes']!='0050']=1.
    stress_feat=features(stress)
    for label,cfg in {**selected,'0050':None}.items():
        weights=first.benchmark(panel) if cfg is None else targets(panel,feat,cfg)
        for bps in [5,10,25]:
            folder=OUT/'history'/label/f'cost_{bps}bps'
            m=detailed(panel,weights,cfg,folder,fingerprint,fee=bps/10000)
            costs.append(dict(candidate=label,rule='0050' if cfg is None else cfg['id'],cost_bps=bps,**m))
            if bps==10:
                compare.append(dict(candidate=label,rule='0050' if cfg is None else cfg['id'],**m))
                aa=json.loads((folder/'annual_returns.json').read_text())
                annual.extend(dict(candidate=label,year=y,annual_return=v) for y,v in aa.items())
        if cfg is not None:
            attr=pd.read_csv(OUT/'history'/label/'cost_10bps/stock_attribution.csv',dtype={'code':str})
            for k in [1,3]:
                excluded=attr.head(k).code.to_list()
                rr=limit_adapter.simulate(panel,targets(panel,feat,cfg,excluded),.001,cfg)
                robust.append(dict(candidate=label,test=f'remove_top{k}_ex_post_diagnostic',excluded=','.join(excluded),**first.metric(rr)))
            rr=limit_adapter.simulate(stress,targets(stress,stress_feat,cfg),.001,cfg)
            robust.append(dict(candidate=label,test='no_general_stock_synthetic_entitlements',excluded='',**first.metric(rr)))
            for year in range(2017,2026):
                ix=np.flatnonzero(np.char.startswith(panel['dates'],str(year)))
                m=detailed(panel,weights,cfg,OUT/'history/fixed_rule_annual_reset'/str(year)/label,
                    fingerprint,start=int(ix[0]),stop=int(ix[-1])+1)
                resets.append(dict(candidate=label,year=year,rule=cfg['id'],**m))
        for filename,rows in [('kpi_comparison',compare),('annual_returns',annual),('cost_sensitivity',costs),
            ('robustness',robust),('fixed_rule_annual_reset',resets)]:
            pd.DataFrame(rows).to_csv(OUT/'history'/(filename+'.csv'),index=False)
        first.progress('detailed_delivery',candidate=label);print(f'S70_DETAIL {label} complete',flush=True)


def rolling_delivery(panel,feat,base,fingerprint,core,targets=signals.targets):
    trained={}
    for number,cfg in enumerate(core,1):
        folder=OUT/'rolling_training'/cfg['id'];folder.mkdir(parents=True,exist_ok=True)
        tf=folder/'training_metrics.json';sf=folder/'fingerprint.json';sig=first.signature(fingerprint,cfg)
        if sf.exists() and json.loads(sf.read_text())!=sig:raise RuntimeError('Stale training')
        mm=json.loads(tf.read_text()) if tf.exists() else {};weights=targets(panel,feat,cfg)
        for year in range(2020,2026):
            if str(year) in mm:continue
            stop=int(np.flatnonzero(np.char.startswith(panel['dates'],str(year)))[0])
            result=limit_adapter.simulate(panel,weights,.001,cfg,stop=stop)
            m=first.metric(result);m.update(qualified=first.qualify(m),training_end=str(panel['dates'][stop-1]),
                qualification_failure=first.fail_reasons(m))
            mm[str(year)]=m;first.write_json(tf,mm);first.write_json(sf,sig)
        trained[cfg['id']]=mm
        pd.DataFrame([dict(validation_year=int(y),**m) for y,m in mm.items()]).to_csv(folder/'training_metrics.csv',index=False)
        first.progress('rolling_training',completed=number,total=len(core));print(f'S70_TRAIN {number}/{len(core)} complete',flush=True)
    for name in base:trained[name]=json.loads((ROOT/'history_corrected/trials'/name/'training_metrics.json').read_text())
    configs={**base,**{c['id']:c for c in core}};validations=[];all_training=[]
    for year in range(2020,2026):
        rows=[dict(id=name,**mm[str(year)]) for name,mm in trained.items()]
        all_training.extend(dict(validation_year=year,**r) for r in rows);chosen=first.choose(rows)
        first.write_json(OUT/'history/rolling'/str(year)/'selected_training.json',{k:configs[n] for k,n in chosen.items()})
        ix=np.flatnonzero(np.char.startswith(panel['dates'],str(year)))
        for label,name in chosen.items():
            cfg=configs[name];weights=targets(panel,feat,cfg)
            m=detailed(panel,weights,cfg,OUT/'history/rolling'/str(year)/label,fingerprint,start=int(ix[0]),stop=int(ix[-1])+1)
            validations.append(dict(validation_year=year,candidate=label,rule=name,training_start=str(panel['dates'][0]),
                training_end=str(panel['dates'][ix[0]-1]),**m))
        first.progress('rolling_validation',completed=len(validations),total=18);print(f'S70_ROLLING {year} complete',flush=True)
    pd.DataFrame(validations).to_csv(OUT/'history/rolling_validation.csv',index=False)
    pd.DataFrame(all_training).to_csv(OUT/'history/rolling_training_pool.csv',index=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['plan','search','delivery','all'],default='search');args=ap.parse_args()
    prior=preserve();ident,fingerprint=identity();_,base=first.verify_baselines(ident)
    configs,grid,core,top=design(prior,base);configs.update({c['id']:c for c in grid})
    declaration=dict(created_at_utc=first.stamp(),identity=ident,input_fingerprint=fingerprint,configs=grid,
        historical_pool_evidence=top,control_reused=9,new_simulations=72,adaptive_fullperiod_pool=True)
    gf=STAGE/'GRID.json'
    if gf.exists():
        old=json.loads(gf.read_text());assert old['input_fingerprint']==fingerprint and old['configs']==grid
    else:
        first.write_json(gf,declaration)
        first.write_json(STAGE/'ROLLING_CORE.json',dict(stage3_core=core,stage2_core=signals.rolling_core(),
            stage1_core=signals70.rolling_core(),baseline_ids=list(base),adaptive_top6_excluded=True))
    if args.stage=='plan':return
    panel=first.inject(first.load_panel(ROOT/'cache/history_ca_aligned.npz'),OUT/'revenue_asof_history.npz')
    assert str(panel['dates'][-1])<'2026-01-01';feat=signals.features(panel);rows=list(prior)
    if args.stage in ['search','all']:
        prior_by={r['id']:r for r in prior}
        for number,cfg in enumerate(grid,1):
            folder=STAGE/'trials'/cfg['id'];folder.mkdir(parents=True,exist_ok=True);record=folder/'trial.json'
            if record.exists():
                data=json.loads(record.read_text());assert data['fingerprint']==first.signature(fingerprint,cfg,fee=.001);row=data['summary']
            elif (cfg['execution_buy_band'],cfg['execution_sell_band'])==(1.1,.9):
                row={**prior_by[cfg['signal_id']],'id':cfg['id'],'origin':'stage3','status':'REUSED_VERIFIED_CONTROL'}
                first.write_json(record,dict(fingerprint=first.signature(fingerprint,cfg,fee=.001),config=cfg,
                    summary=row,reused_signal_id=cfg['signal_id'],control_exact_parity_test='test_limit_adapter.LimitPlannerTests',recorded_at_utc=first.stamp()))
            else:row=store_trial(panel,feat,cfg,folder,fingerprint)
            rows.append(row);pd.DataFrame(rows).to_csv(OUT/'trial_metrics.csv',index=False)
            pd.DataFrame(rows[len(prior):]).to_csv(STAGE/'trial_metrics.csv',index=False)
            selected,best=first.persist_selection(rows,configs)
            first.progress('stage3_search',completed=number,total=len(grid),best_qualified_asset_multiple=best['asset_multiple'],target_met=best['asset_multiple']>=70)
            print(f'S70_STAGE3 {number}/{len(grid)} {cfg["id"]} multiple={row.get("asset_multiple",float("nan")):.5f} qualified={row["qualified"]} best={best["asset_multiple"]:.5f}',flush=True)
            if all(r['status']=='FAILED' for r in rows[-3:]):raise RuntimeError('Three preserved failures')
        selected,best=first.persist_selection(rows,configs,final=True);first.write_json(STAGE/'selection.json',selected)
        first.progress('stage3_search_complete',completed=len(grid),total=len(grid),best_qualified_asset_multiple=best['asset_multiple'],target_met=best['asset_multiple']>=70)
    else:selected=json.loads((OUT/'finalselected.json').read_text())
    if args.stage=='search':return
    selected_delivery(panel,feat,selected,fingerprint)
    rolling_delivery(panel,feat,base,fingerprint,signals70.rolling_core()+signals.rolling_core()+core)


if __name__=='__main__':main()
