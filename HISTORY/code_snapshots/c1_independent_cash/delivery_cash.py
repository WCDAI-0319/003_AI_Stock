"""Historical ledgers, explicit cash counterfactuals and causal prefix wallet chain."""
from pathlib import Path
import sys
import hashlib
import shutil
import numpy as np
import pandas as pd
import research_cash as r
import reuse_extension
import adaptive
import execution_budget as execution
import delivery_reuse
import completion_cash
import closeout_inheritance

def load_json(path):return r.json.loads(Path(path).read_text(encoding='utf-8'))
def state_hash(state):
    if state is None:return None
    h=hashlib.sha256()
    for key in ['qty','cash','marks']:h.update(np.ascontiguousarray(np.asarray(state[key],dtype=float)).tobytes())
    return h.hexdigest()

def detailed(runner,cfg,folder,fee=.001,**kwargs):
    weights,info=runner.weights(cfg)
    fp=dict(input_fingerprint=runner.fp,config=cfg,max_orders=cfg['max_orders'],action_budget=cfg.get('action_budget',cfg['max_orders']),
        fee=fee,target_sha256=info['target_sha256'],start=kwargs.get('start',0),stop=kwargs.get('stop',len(weights)),state_sha256=state_hash(kwargs.get('state')),
        extension_code_hashes={f'c1_independent_cash/{n}':r.sha(r.OUT/n) for n in [*reuse_extension.EXTENSIONS,'delivery_cash.py','delivery_reuse.py']})
    path=folder/'delivery_fingerprint.json'
    if path.exists():
        old=load_json(path)
        if old==fp or delivery_reuse.equivalent_alias(old,fp,folder):
            delivery_reuse.register(fp,folder)
            return load_json(folder/'metrics.json'),dict(np.load(folder/'state.npz'))
        # A diagnostic may improve the selected rule. Only its changed detailed
        # cases need recalculation; unchanged full fingerprints reuse exactly.
        assert old['input_fingerprint']==fp['input_fingerprint']
        assert old['extension_code_hashes']==fp['extension_code_hashes']
        assert old['fee']==fee and old['max_orders']==cfg['max_orders']
        assert old['start']==fp['start'] and old['stop']==fp['stop']
        archive=r.OUT/'comparison'/'reselected_delivery'/r.stamp().replace(':','-')/folder.relative_to(r.OUT)
        assert folder.resolve().is_relative_to(r.OUT.resolve()) and archive.resolve().is_relative_to(r.OUT.resolve())
        archive.parent.mkdir(parents=True,exist_ok=True)
        shutil.move(str(folder),str(archive))
        delivery_reuse.register(old,archive)
    if delivery_reuse.copy_exact(fp,folder):return load_json(folder/'metrics.json'),dict(np.load(folder/'state.npz'))
    result=execution.simulate(runner.panel,weights,fee,cfg,detailed=True,**kwargs)
    m=r.metric(result);r.save_result(result,folder);r.put(folder/'metrics.json',m);r.put(path,fp)
    pd.DataFrame(dict(date=result['dates'],prior_cash=result['prior_cash'],reserved_cash=result['reserved_cash'],
        ending_cash=result['cash'],cash_fraction=result['cash']/result['nav'])).to_csv(folder/'cash_policy_daily.csv',index=False)
    delivery_reuse.register(fp,folder)
    return m,result['state']

def full_delivery(runner,selected,base):
    costs=[];annual=[]
    for label,cfg in selected.items():
        for bps in [5,10,25]:
            folder=base/label/f'cost_{bps}bps';m,_=detailed(runner,cfg,folder,bps/10000)
            costs.append(dict(candidate=label,id=cfg['id'],max_orders=cfg['max_orders'],cost_bps=bps,**m))
            if bps==10:
                aa=load_json(folder/'annual_returns.json');annual.extend(dict(candidate=label,year=y,annual_return=v) for y,v in aa.items())
            runner.progress('historical_cost_delivery',completed=len(costs),total=12,candidate=label,root=str(base.relative_to(r.OUT)))
        print(f'IC_DELIVERY {base.name} {label} done',flush=True)
    pd.DataFrame(costs).to_csv(base/'cost_sensitivity.csv',index=False)
    pd.DataFrame([x for x in costs if x['cost_bps']==10]).to_csv(base/'kpi_comparison.csv',index=False)
    pd.DataFrame(annual).to_csv(base/'annual_returns.csv',index=False)

def cash_controls(runner,selected):
    declared={};rows=[]
    for label,cfg in selected.items():
        core=dict(cfg)
        modes={'no_cash_activation':dict(refill='partial',cash_mode='none',funding_mode='priorcash'),
            'full_stock_refill':dict(refill='full',cash_mode='none',funding_mode='priorcash'),
            'static_etf_residual':dict(refill='etf',cash_mode='none',funding_mode='priorcash'),
            'dynamic_etf_parking':dict(refill='partial',cash_mode='park',funding_mode='priorcash'),
            'joint_static_dynamic':dict(refill='etf',cash_mode='park',funding_mode='priorcash'),
            'same_core_priorcash':dict(funding_mode='priorcash'),
            'same_core_contingent_touch':dict(funding_mode='contingent',intraday_assumption='declared_sequence_touch'),
            'same_core_contingent_open_only':dict(funding_mode='contingent',intraday_assumption='open_only')}
        if cfg.get('signal_source')=='legacy':
            # The legacy wrapper owns its complete target stream. Do not
            # silently replace that signal when claiming a same-core control.
            modes={name:changes for name,changes in modes.items() if name in
                ['no_cash_activation','dynamic_etf_parking','same_core_priorcash','same_core_contingent_touch','same_core_contingent_open_only']}
        declared[label]={name:r.fullcfg({**core,**changes},cfg['max_orders']) for name,changes in modes.items()}
    r.put(r.OUT/'CASH_MODE_CONTROLS.json',dict(created_at_utc=r.stamp(),core_fixed=True,
        changes_only_declared_cash_target_parking_and_funding_mechanisms=True,
        post_selection_diagnostics_not_stockblacklists=True,configs=declared))
    for label,modes in declared.items():
        for name,cfg in modes.items():
            m=runner.trial(cfg,cfg['max_orders'],'MATCHED_CASH_DIAGNOSTIC')
            rows.append(dict(candidate=label,mode=name,**m))
    pd.DataFrame(rows).to_csv(r.OUT/'history/matched_cash_mode_comparison.csv',index=False)

def rolling(runner):
    configs=load_json(r.OUT/'ROLLING_CORE.json')['configs'];training=[]
    # The fixed36pool was declared before any new research outcome. A prefix
    # of a causal uninterrupted fullhistory wallet is exactly a training run;
    # future NAV/attributes are neither read nor used in the prefix summary.
    for cap in r.CAPS:
        for c in configs:
            cfg=r.fullcfg(c,cap);row=runner.trial(cfg,cap,'FIXED_ROLLING_POOL')
            path=r.OUT/'trials'/f'Cap{cap}'/cfg['id'];record=load_json(path/'trial.json')
            source=reuse_extension.source_folder(record,path);daily=dict(np.load(source/'daily_compact.npz'))
            for year in range(2020,2026):
                stop=int(np.flatnonzero(np.char.startswith(daily['dates'],str(year)))[0])
                m=execution.engine_cash.performance(daily['dates'][:stop],daily['nav'][:stop],1e6,daily['dates'][0])
                training.append(dict(candidate=f'Cap{cap}',validation_year=year,id=cfg['id'],max_orders=cap,
                    training_start=str(daily['dates'][0]),training_end=str(daily['dates'][stop-1]),stop=stop,
                    training_terminal_nav=float(daily['nav'][stop-1]),asset_multiple=m['asset_multiple'],cagr=m['cagr'],
                    max_drawdown=m['max_drawdown'],cash_fraction_mean=float((daily['cash'][:stop]/daily['nav'][:stop]).mean()),
                    selection_reads_only_prefix=True,target_prefix_sha256=hashlib.sha256(runner.weights(cfg)[0][:stop].tobytes()).hexdigest(),
                    stock_contribution_gate=None,reason='No inventedqualification;wealthselectoronly,so nofuture fullperiod attribution is used'))
        pd.DataFrame(training).to_csv(r.OUT/'history/rolling_training_pool.csv',index=False)
        print(f'IC_TRAIN_PREFIX Cap{cap} done',flush=True)
    configmap={r.ident(c):c for c in configs};segments=[];chains={}
    for cap in r.CAPS:
        state=None;all_dates=[];all_nav=[];contribution={}
        for year in range(2020,2026):
            pool=[x for x in training if x['max_orders']==cap and x['validation_year']==year]
            chosen=min(pool,key=lambda x:(-x['asset_multiple'],x['id']));cfg=r.fullcfg(configmap[chosen['id']],cap)
            indices=np.flatnonzero(np.char.startswith(runner.panel['dates'],str(year)));start=int(indices[0]);stop=int(indices[-1])+1
            if state is None:
                marks=np.full(len(runner.panel['codes']),np.nan)
                for t in range(start):
                    marks/=runner.panel['actions'][t];good=np.isfinite(runner.panel['close'][t])&(runner.panel['close'][t]>0)
                    marks[good]=runner.panel['close'][t,good]
                opening=dict(qty=np.zeros(len(marks)),cash=1e6,marks=marks)
            else:opening={k:np.asarray(v).copy() if k!='cash' else float(v) for k,v in state.items()}
            opening_nav=float(opening['cash']+execution.engine_cash._values(opening['qty'],opening['marks']).sum())
            folder=r.OUT/'history/rolling'/f'Cap{cap}'/str(year);folder.mkdir(parents=True,exist_ok=True)
            np.savez_compressed(folder/'opening_state.npz',**opening)
            r.put(folder/'selected_training.json',dict(config=cfg,training_metrics=chosen,opening_nav=opening_nav,
                opening_cash=float(opening['cash']),opening_state_sha256=state_hash(opening),
                training_end=chosen['training_end'],validation_start=str(runner.panel['dates'][start]),wallet_continues_from_prior_segment=year>2020))
            m,state=detailed(runner,cfg,folder,start=start,stop=stop,state=opening)
            d=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip');all_dates.extend(d.date.tolist());all_nav.extend(d.nav.tolist())
            a=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip')
            for code,pnl in a[['code','net_pnl']].itertuples(index=False,name=None):contribution[code]=contribution.get(code,0.)+pnl
            segments.append(dict(candidate=f'Cap{cap}',validation_year=year,id=cfg['id'],max_orders=cap,
                opening_nav=opening_nav,opening_cash=opening['cash'],training_end=chosen['training_end'],**m))
            runner.progress('rolling_wallet_validation',completed=len(segments),total=24)
        first=int(np.flatnonzero(np.char.startswith(runner.panel['dates'],'2020'))[0]);clock=str(runner.panel['dates'][first-1])
        cm=execution.engine_cash.performance(all_dates,np.array(all_nav),1e6,clock)
        residual=float(all_nav[-1]-1e6-sum(contribution.values()));assert abs(residual)<1e-5
        chains[f'Cap{cap}']={**cm,'initial_capital':1e6,'initial_date':clock,'attribution_residual':residual,
            'period':'2020-2025 prefix-trained continuouswallet from predeclared36pool,distinctfrom final adaptive selection'}
        base=r.OUT/'history/rolling'/f'Cap{cap}'
        pd.DataFrame(dict(date=all_dates,nav=all_nav)).to_csv(base/'chain_nav.csv',index=False)
        pd.DataFrame(contribution.items(),columns=['code','net_pnl']).to_csv(base/'chain_stock_attribution.csv',index=False)
        r.put(base/'chain_metrics.json',chains[f'Cap{cap}'])
    pd.DataFrame(segments).to_csv(r.OUT/'history/rolling_validation.csv',index=False)
    r.put(r.OUT/'history/rolling_chain_metrics.json',chains)

def main():
    runner=reuse_extension.activate(r.Runner());completion_cash.document(runner)
    assert (r.OUT/'ACTIVE_ACTION_RESULT.json').exists()
    assert not load_json(r.OUT/'ACTIVE_ACTION_RESULT.json')['further_refinement_required']
    closeout_inheritance.apply(runner)
    selected=load_json(r.OUT/'selected.json');full_delivery(runner,selected,r.OUT/'history')
    # Complete the fixed cash-comparison menu for the actual delivered core.
    # Before the authorized finite endpoint, a true high reopens refinement.
    # After it, finish the finite menu closure and deliver its best-tested rule;
    # this never invents a numerical convergence pass or new price search.
    closure=[]
    for iteration in range(32):
        cash_controls(runner,selected)
        closeout_inheritance.apply(runner)
        r.put(r.OUT/f'CASH_MODE_CONTROLS_ITERATION_{iteration:02}.json',load_json(r.OUT/'CASH_MODE_CONTROLS.json'))
        latest=load_json(r.OUT/'selected.json')
        closure.append(dict(iteration=iteration,base_ids={k:c['id'] for k,c in selected.items()},
            resulting_ids={k:c['id'] for k,c in latest.items()}))
        if latest==selected:break
        same=all(reuse_extension.key(cfg,runner.weights(cfg)[1]['target_sha256'],cfg['max_orders'])==
            reuse_extension.key(latest[k],runner.weights(latest[k])[1]['target_sha256'],latest[k]['max_orders']) for k,cfg in selected.items())
        if not same and not completion_cash.is_finite(runner):raise RuntimeError('Matchedcashdiagnostic foundnewmaximum;resume with resume_adaptive.py')
        selected=latest;full_delivery(runner,selected,r.OUT/'history')
    else:raise RuntimeError('Fixed diagnostic menu has not closed; diagnose instead of claiming completion')
    r.put(r.OUT/'FINAL_CASH_DIAGNOSTIC_CLOSURE.json',dict(iterations=closure,finite_fixed_menu_only=True,
        extra_optimization_is_not_a_completion_condition=True,actual_final_core_compared=True,reads2026=False))
    adaptive.cash_frontiers(runner)
    activated=load_json(r.OUT/'activated_selected.json')
    if any(activated.get(k)!=selected[k] for k in selected):full_delivery(runner,activated,r.OUT/'activated_history')
    rolling(runner)
    # Fixed rolling rules may already have appeared in the broad family pool.
    # If an untested fixed-pool rule genuinely winsfullperiod,do not freezeoldbest.
    if load_json(r.OUT/'selected.json')!=selected:raise RuntimeError('Fixedrollingpoolfoundnewmaximum;resume adaptive selection')
    import historical_diagnostics
    historical_diagnostics.main()
    import active_action_wave
    active_action_wave.coverage(runner)
    deps=dict(runner.identity['code_hashes'])
    for name in ['coarse.py','adaptive.py','active_action_wave.py','completion_cash.py','closeout_inheritance.py','execution_budget.py','reuse_extension.py','contingent_cash.py','engine_contingent.py','delivery_cash.py','delivery_reuse.py','resume_adaptive.py','historical_diagnostics.py']:
        deps[f'c1_independent_cash/{name}']=r.sha(r.OUT/name)
    for name in ['common_actions.py','forward_actions.py','audit_actions.py','report_actions.py','reproduce_actions.py']:
        deps[f'c1_independent_cash/{name}']=r.sha(r.OUT/name)
    evidence=completion_cash.document(runner)
    r.put(r.OUT/'FREEZE_PENDING.json',dict(frozen_at_utc=r.stamp(),selected=selected,activated_selected=activated,
        code_hashes=deps,historical_panel_sha256=runner.identity['historical_panel_sha256'],revenue_cache_sha256=runner.identity['revenue_cache_sha256'],
        input_fingerprint=runner.fp,caps=r.CAPS,objective='Independent percap maximum historical terminal netwealth;cashutilization/fullcontribution diagnostic',
        cash_instrument='0050',voluntary_internal_budget_supported=True,adaptive_stage_declared_before_outcomes=True,
        rolling_fixed_pool_declared_before_first_new_outcome=True,rolling_selected_without_validationyear_orlater=True,
        search_reads2026=False,earlier2026was_already_observed=True,virgin_holdout=False,finite_research_not_global_optimum=True,
        selected_cost_datasets=12,rolling_segments=24,trial_metrics_sha256=r.sha(r.OUT/'trial_metrics.csv'),
        convergence_achieved=evidence.name=='STOPPING.json',completion_evidence_type='numerical_convergence' if evidence.name=='STOPPING.json' else 'finite_exploration_best_tested',
        stopping_document=evidence.name,stopping_sha256=r.sha(evidence),rolling_core_sha256=r.sha(r.OUT/'ROLLING_CORE.json')))
    runner.progress('historical_complete_pending_root_finalhash',selected_cost_datasets=12,rolling_segments=24)
    print('IC_DELIVERY_COMPLETE',flush=True)

def freeze_only():
    data=load_json(r.OUT/'FREEZE_PENDING.json')
    assert data['selected']==load_json(r.OUT/'selected.json')
    for name,value in data['code_hashes'].items():
        if Path(name).name not in ['common_actions.py','forward_actions.py','audit_actions.py','report_actions.py','reproduce_actions.py']:assert r.sha(r.ROOT/name)==value,name
    for name in ['common_actions.py','forward_actions.py','audit_actions.py','report_actions.py','reproduce_actions.py']:
        data['code_hashes'][f'c1_independent_cash/{name}']=r.sha(r.OUT/name)
    data['frozen_at_utc']=r.stamp();r.put(r.OUT/'FREEZE.json',data);print('IC_FREEZE_COMPLETE')

if __name__=='__main__':freeze_only() if '--freeze-only' in sys.argv else main()
