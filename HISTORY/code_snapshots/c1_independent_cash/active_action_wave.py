"""Post-convergence coverage check for genuinely larger daily action budgets."""
from pathlib import Path
import research_cash as r
import reuse_extension
import adaptive
import completion_cash


def select_seeds(runner,cap):
    floor={20:15,25:20,30:25}[cap]
    ordered=sorted([row for (k,_),row in runner.rows.items()
        if k==cap and row['status']!='FAILED' and row['max_daily_orders']>floor],
        key=lambda x:(-x['asset_multiple'],x['id']))
    seeds=[];families=set();signals=set()
    for row in ordered:
        cfg=runner.configs[row['id']];family=r.family(cfg);signal=r.digest(r.signalparams(cfg))
        if family in families or signal in signals:continue
        seeds.append(dict(config=cfg,source_id=row['id'],source_summary=row))
        families.add(family);signals.add(signal)
        if len(seeds)==2:break
    assert seeds,f'No existing active-action seed at cap{cap}'
    return seeds


def variants(c,cap):
    # Preserve the original target matrix, including an old source wrapper.
    # There is no conversion of an old signal into a different native formula.
    values=[dict(c)]
    for priority in ['sell_first','balanced']:
        for allocation in ['sequential','proportional']:
            base={**c,'action_budget':cap,'priority':priority,'allocation':allocation,'cash_mode':'none'}
            values.append({**base,'funding_mode':'priorcash'})
            for assumption in ['declared_sequence_touch','open_only']:
                for planning in ['conservative_pool','whole_targets']:
                    values.append({**base,'funding_mode':'contingent','intraday_assumption':assumption,'planned_funding':planning})
            values.append({**base,'funding_mode':'contingent','intraday_assumption':'declared_sequence_touch',
                'planned_funding':'conservative_pool','cash_mode':'park'})
    for buy,sell,be,se in [(.99,1.02,.001,.005),(1.02,.98,.002,.01)]:
        for funding in ['priorcash','contingent']:
            values.append({**c,'action_budget':cap,'execution_buy_band':buy,'execution_sell_band':sell,
                'buy_min_error':be,'sell_min_error':se,'priority':'balanced','allocation':'proportional',
                'quantity_reference':'mark','cash_mode':'none','funding_mode':funding,
                'intraday_assumption':'declared_sequence_touch','planned_funding':'conservative_pool'})
    return adaptive.unique(values)


def coverage(runner):
    result=[]
    for cap in r.CAPS:
        rows=[x for (k,_),x in runner.rows.items() if k==cap and x['status']!='FAILED']
        item=dict(max_orders=cap,records=len(rows),actual_simulations=sum(x['status']=='COMPLETE' for x in rows),
            actual_policy_keys=len(runner.path_keys_by_cap[cap]),max_daily_orders_tested=max(x['max_daily_orders'] for x in rows))
        for threshold in [15,20,25]:
            active=[x for x in rows if x['max_daily_orders']>threshold]
            best=min(active,key=lambda x:(-x['asset_multiple'],x['id'])) if active else None
            conditional=[x for x in active if runner.configs[x['id']].get('funding_mode')=='contingent']
            item[f'gt{threshold}']=dict(models=len(active),contingent_models=len(conditional),
                best_id=best['id'] if best else None,best_wealth=best['asset_multiple'] if best else None,
                stages={stage:sum(x['stage']==stage for x in active) for stage in sorted({x['stage'] for x in active})})
        result.append(item)
    path=r.OUT/'ACTIVE_ACTION_COVERAGE.json';prior=r.OUT/'ACTIVE_ACTION_COVERAGE_BEFORE_F.json'
    if path.exists() and not prior.exists():
        old=r.json.loads(path.read_text(encoding='utf-8'))
        if old.get('snapshot_only_ongoing_search'):r.put(prior,old)
    r.put(path,dict(reads2026=False,snapshot_only_ongoing_search=False,total_records=sum(x['records'] for x in result),
        settings_are_not_independent_statistical_samples=True,no_minimum_final_order_count_requirement=True,caps=result))


def main():
    runner=reuse_extension.activate(r.Runner())
    completion_cash.document(runner)
    seedpath=r.OUT/'ACTIVE_ACTION_SEEDS.json'
    if seedpath.exists():
        saved=r.json.loads(seedpath.read_text(encoding='utf-8'));assert saved['source_sha256']==r.sha(Path(__file__))
        seeds={int(cap):bank for cap,bank in saved['seeds'].items()}
    else:
        seeds={cap:select_seeds(runner,cap) for cap in [20,25,30]}
        r.put(seedpath,dict(declared_at_utc=r.stamp(),source_sha256=r.sha(Path(__file__)),
            rationale='Existing registry has no >25-intent conditional funding case; expose genuinely higher-action family leaders to the same cash mechanisms',
            selection_is_historical_adaptive=True,reads2026=False,no_minimum_order_count_final_gate=True,seeds=seeds))
    proposal={cap:adaptive.unique([x for seed in bank for x in variants(seed['config'],cap)]) for cap,bank in seeds.items()}
    gains=adaptive.wave(runner,'F_active_action_cash',proposal,Path(__file__),
        'Eachhighercap tests its best1-2 genuinely activeaction signal families using originaltargets and samecore cash/funding/execution policies; no forcedfinalordercount')
    coverage(runner)
    changed=[cap for cap in r.CAPS if gains[str(cap)]['relative_gain']>1e-10]
    limit_reached=(r.OUT/'CONVERGENCE_CHECKPOINT.json').exists() and r.json.loads(
        (r.OUT/'CONVERGENCE_CHECKPOINT.json').read_text(encoding='utf-8'))['round']>=12
    if limit_reached:
        finite=completion_cash.document(runner).name=='FINITE_RESEARCH_CLOSEOUT.json';needed=False
    else:
        finite=False
        stopped=r.json.loads((r.OUT/'STOPPING.json').read_text(encoding='utf-8'))['caps']
        needed=any(abs(stopped[str(cap)]['wealth']-runner.best(cap)['asset_multiple'])>
            runner.best(cap)['asset_multiple']*1e-10 for cap in r.CAPS)
    r.put(r.OUT/'ACTIVE_ACTION_RESULT.json',dict(completed_at_utc=r.stamp(),gains=gains,
        current_best={cap:runner.best(cap)['asset_multiple'] for cap in r.CAPS},caps_with_new_wealth_high=changed,
        further_refinement_required=needed,finite_exploration_closeout=finite,
        refinement_completed_after_new_high=bool(changed) and not needed and not finite,
        higher_caps_have_opportunity_not_required_usage=True))
    if needed:raise RuntimeError('Higheraction mechanism creates a new high; run resume_adaptive.py before delivery')
    runner.progress('active_action_coverage_complete')
    print('IC_ACTIVE_ACTION_COMPLETE',flush=True)


if __name__=='__main__':main()
