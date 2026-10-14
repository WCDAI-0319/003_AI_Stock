"""Per-cap evidence-driven family refinement, cash integration and convergence."""
from pathlib import Path
import research_cash as r
import signals_cash as s
import reuse_extension


def group(c):
    c=r.native(c)
    if c['lifecycle']!='rerank':return 'lifecycle'
    f=c['family']
    if f=='mixture':return 'mixture_revenue' if c['revenue']!='none' else 'mixture_price'
    if f.startswith('break'):return 'breakout'
    if f in ['volume_rank','turnover_rank']:return 'price_volume'
    if f in ['pullback','acceleration']:return 'pullback_acceleration'
    return f


def leaders(runner,cap,limit=9):
    ordered=sorted([row for (k,_),row in runner.rows.items() if k==cap and row['status']!='FAILED'],
        key=lambda x:(-x['asset_multiple'],x['id']))
    chosen=ordered[:2];seen={group(runner.configs[x['id']]) for x in chosen}
    for row in ordered:
        g=group(runner.configs[row['id']])
        if g not in seen:chosen.append(row);seen.add(g)
        if len(chosen)>=limit:break
    return [r.native(runner.configs[x['id']]) for x in chosen]


def unique(candidates):return list({r.ident(c):c for c in candidates}.values())

def wave(runner,name,candidates,source,reason):
    # A resumed process must retain the stage's original improvement ledger,
    # rather than attribute a later stage's winner to an earlier cached wave.
    path=r.OUT/'stages'/name/'RESULT.json'
    if path.exists():return r.json.loads(path.read_text(encoding='utf-8'))['gains']
    bp=path.parent/'ACTUAL_BASELINE.json'
    if not bp.exists():r.put(bp,dict(path_counts={str(k):len(v) for k,v in runner.path_keys_by_cap.items()},
        global_paths=len(runner.actual_paths),records=[list(x) for x in runner.rows]))
    baseline=r.json.loads(bp.read_text(encoding='utf-8'))
    before_keys={int(k):v for k,v in baseline['path_counts'].items()};before_global=baseline['global_paths']
    before_records={tuple(x) for x in baseline['records']}
    gains=runner.wave(name,candidates,source,reason)
    counts={str(k):dict(new_feasible_actual_paths=len(runner.path_keys_by_cap[k])-before_keys[k],
        new_simulations=sum(v['status']=='COMPLETE' for q,v in runner.rows.items() if q not in before_records and q[0]==k),
        exact_path_reuses=sum(v['status']=='REUSED_EXACT_PATH' for q,v in runner.rows.items() if q not in before_records and q[0]==k)) for k in r.CAPS}
    data=r.json.loads(path.read_text(encoding='utf-8'));data.update(actual_counts=counts,
        new_global_actual_paths=len(runner.actual_paths)-before_global,inactive_field_aliases_not_new_mechanisms=True)
    r.put(path,data)
    cash_frontiers(runner)
    return gains


def cash_frontiers(runner):
    pareto=[];activated={};benchmarks={}
    for cap in r.CAPS:
        pool=[v for (k,_),v in runner.rows.items() if k==cap and v['status']!='FAILED']
        baseline=max([v for v in pool if v['stage']=='CONTROL_SEED'],key=lambda v:v['asset_multiple'])
        benchmarks[str(cap)]=dict(id=baseline['id'],wealth=baseline['asset_multiple'],mean_idle=baseline['cash_fraction_mean'])
        # A diagnostic reference comparison,not a new cash% qualification gate.
        improved=[v for v in pool if v['asset_multiple']>baseline['asset_multiple']+1e-10 and v['cash_fraction_mean']<baseline['cash_fraction_mean']-1e-10]
        if improved:
            winner=min(improved,key=lambda v:(-v['asset_multiple'],v['id']))
            activated[f'Cap{cap}']=r.fullcfg(runner.configs[winner['id']],cap)
        high=-1.
        for row in sorted(pool,key=lambda v:(v['cash_fraction_mean'],-v['asset_multiple'],v['id'])):
            if row['asset_multiple']>high+1e-12:
                pareto.append(row);high=row['asset_multiple']
    r.pd.DataFrame(pareto).to_csv(r.OUT/'wealth_idle_pareto.csv',index=False)
    r.put(r.OUT/'activated_selected.json',activated)
    r.put(r.OUT/'CASH_ACTIVATION_STATUS.json',dict(reference_baseline=benchmarks,
        condition='Diagnostic simultaneous improvement versus the actual prior baseline:wealth higher and meanidle lower,no fixedcash% cutoff',
        activated_candidates_found=list(activated),rawmaximum_separately_in_selected_json=True))


def signal_neighbors(c):
    fields=dict(n=sorted({max(4,c['n']-2),max(4,c['n']-1),c['n']+2,c['n']+6}),period=[1,2,3,5,10],
        floor=[0.,.4,.65,.85,1.],market_trend=[60,120,200],trend=[20,60,120],
        weighting=['equal','inverse_vol','rank','score'],lifecycle=['rerank','buffer2_fixed','buffer3_fixed','buffer2_drift','buffer3_drift'],
        revenue=['none','i1_i2','confirmed70'],refill=['partial','full','secondary','etf'])
    return [{**c,key:value} for key,values in fields.items() for value in values if value!=c[key]]+[{**c,'refill':'etf','etf_filter':f} for f in ['none','trend']]


def cash_policies(c):
    values=[{**c,'refill':refill,'cash_mode':mode} for refill,mode in
        [('partial','none'),('full','none'),('etf','none'),('partial','park'),('etf','park')]]
    # Fixed mechanism menu,not a brute Cartesian product. Eachcap's own leading
    # rules are combined with this menu and target-layer cash alternatives.
    schemes=[(.99,1.02,.001,.02,'sell_first','sequential','mark','none'),
        (.99,1.02,.002,.05,'balanced','proportional','mark','none'),
        (1.02,.98,.002,.01,'buy_first','proportional','limit','none'),
        (1.05,1.,.005,.02,'sell_first','sequential','limit','none'),
        (1.1,.9,.001,.05,'buy_first','sequential','mark','none'),
        (.99,1.02,.001,.02,'sell_first','proportional','limit','park'),
        (1.02,.98,.002,.01,'balanced','proportional','mark','park'),
        (1.1,.9,.005,.05,'sell_first','sequential','limit','park')]
    for refill in ['partial','full','secondary','etf']:
        for buy,sell,be,se,priority,allocation,reference,mode in schemes:
            # An explicit ETF target sleeve and dynamic parking are distinct
            # controlled mechanisms,also test their joint composition.
            values.append({**c,'refill':refill,'execution_buy_band':buy,'execution_sell_band':sell,
                'buy_min_error':be,'sell_min_error':se,'priority':priority,'allocation':allocation,
                'quantity_reference':reference,'cash_mode':mode})
    return values

def inheritance(runner):
    return {cap:[{**runner.configs[runner.best(lower)['id']],
        'action_budget':runner.configs[runner.best(lower)['id']].get('action_budget',lower)}
        for lower in r.CAPS if lower<cap] for cap in r.CAPS}

def budget_neighbors(c,cap):
    return [{**c,'action_budget':n} for n in [6,8,10,12,15,20,25,30] if n<=cap]

def contingent_neighbors(c):
    values=[]
    for priority in ['sell_first','balanced']:
        for allocation in ['sequential','proportional']:
            base={**c,'priority':priority,'allocation':allocation}
            values.append({**base,'funding_mode':'priorcash'})
            for assumption in ['declared_sequence_touch','open_only']:
                for funding in ['conservative_pool','whole_targets']:
                    values.append({**base,'funding_mode':'contingent','intraday_assumption':assumption,'planned_funding':funding})
    return unique(values)

def wide_neighbors(c):
    values=[{**c,'n':n,'period':p} for n in sorted({max(4,c['n']-3),c['n']+2,c['n']+5})
        for p in sorted({max(1,c['period']-2),c['period']+2,c['period']+4})]
    for floor in sorted({max(0.,c['floor']-.05),min(1.,c['floor']+.05),.95,1.}):
        for trend in [60,120,200]:values.append({**c,'floor':floor,'market_trend':trend})
    for life in ['rerank','buffer2_fixed','buffer2_drift','buffer3_drift']:
        for weighting in ['equal','inverse_vol','rank','score']:values.append({**c,'lifecycle':life,'weighting':weighting})
    for liquidity,universe in [(5e6,800),(15e6,700),(30e6,500),(80e6,300)]:values.append({**c,'liquidity_min':liquidity,'universe':universe})
    for activity in ['none','volume_confirm','turnover_confirm']:
        for refill in ['full','etf']:values.append({**c,'activity':activity,'refill':refill,'etf_filter':'trend'})
    return unique(values)

def final_check(c):
    values=[{**c,'execution_buy_band':buy,'execution_sell_band':sell,'cash_buffer':buffer}
        for buy in [.985,.995,1.005] for sell in [1.015,1.025] for buffer in [.015,.03]]
    values.extend({**c,'refill':'etf','etf_filter':f,'allocation':allocation,'cash_mode':mode}
        for f in ['none','trend'] for allocation in ['sequential','proportional'] for mode in ['none','park'])
    return unique(values)

def closure_checks(c):
    matched=[{**c,'refill':refill,'cash_mode':mode} for refill,mode in
        [('partial','none'),('full','none'),('etf','none'),('partial','park'),('etf','park')]]
    prior=[{**x,'funding_mode':'priorcash'} for x in matched]
    return unique(final_check(c)+matched+prior+contingent_neighbors(c))


def cross_neighbors(c):
    values=[]
    for n in sorted({max(4,c['n']-1),c['n']+1,c['n']+3}):
        for period in sorted({max(1,c['period']-1),c['period'],c['period']+1}):
            for floor in sorted({max(0.,c['floor']-.15),c['floor'],min(1.,c['floor']+.15)}):
                values.append({**c,'n':n,'period':period,'floor':floor})
    for be in [.0005,.001,.002,.005,.01,.02]:
        for se in [.002,.005,.01,.02,.05]:
            values.append({**c,'buy_min_error':be,'sell_min_error':se})
    for buy,sell in [(.97,1.02),(.99,1.),(1.,1.),(1.02,1.),(1.05,.98),(1.1,.9)]:
        for priority in ['sell_first','buy_first','balanced']:
            values.append({**c,'execution_buy_band':buy,'execution_sell_band':sell,'priority':priority})
    for allocation in ['sequential','proportional']:
        for mode in ['none','park']:
            for buffer in [0.,.02,.05]:values.append({**c,'allocation':allocation,'cash_mode':mode,'cash_buffer':buffer})
    for power in [.5,.75,1.,1.5,2.]:
        for weighting in ['rank','score']:values.append({**c,'weight_power':power,'weighting':weighting})
    for liquidity,universe in [(5e6,800),(10e6,800),(20e6,500),(50e6,500)]:
        values.append({**c,'liquidity_min':liquidity,'universe':universe})
    return unique(values)


def main():
    runner=reuse_extension.activate(r.Runner())
    assert (r.OUT/'stages/A_coarse/RESULT.json').exists()
    source=Path(__file__)
    fixed=r.json.loads((r.OUT/'ROLLING_CORE.json').read_text(encoding='utf-8'))['configs']
    wave(runner,'A2_fixed_reference',{k:fixed for k in r.CAPS},source,'Fixed36rollingbank declared before firstnewoutcome; complete causal fullwallet once for shared trueprefix NAV summaries later')
    signal={k:unique([x for c in leaders(runner,k) for x in signal_neighbors(c)]) for k in r.CAPS}
    wave(runner,'B_independent_signal',signal,source,'Eachcap independently chooses its own top2 plus unique family leaders,then signal neighborhoods; samecap evidence only')
    cash={k:unique([x for c in leaders(runner,k,limit=4) for x in cash_policies(c)]) for k in r.CAPS}
    wave(runner,'C_independent_cash',cash,source,'Eachcap integrates its own leaders with declared target/full/refill/ETF and batch-cash mechanisms; wealth objective')
    budget={k:unique([x for c in leaders(runner,k,limit=3) for x in budget_neighbors(c,k)]+inheritance(runner)[k]) for k in r.CAPS}
    wave(runner,'C2_internal_budget',budget,source,'Voluntary submission budgets inside outerpermission;largercap includes exactlowercap feasible choices')
    contingent={k:unique([x for c in leaders(runner,k,limit=4) for x in contingent_neighbors(c)]) for k in r.CAPS}
    wave(runner,'C3_fixed_conditional_funding',contingent,source,'Allintentsfixedpreopen/countcap;actualsale proceeds may mechanicallyfund wholeBUY,no borrowing/re-sizing;dailyOHLC sellthenbuy assumption and strictopenonly/priorcash matched controls')
    # Completion is evidence-driven. A hard safety budget pauses for a research
    # checkpoint instead of claiming convergence if improvement keeps arriving.
    checkpoint=r.OUT/'CONVERGENCE_CHECKPOINT.json'
    if checkpoint.exists():
        saved=r.json.loads(checkpoint.read_text(encoding='utf-8'))
        no_high={int(k):v for k,v in saved['no_material_high_counts'].items()};stopped={int(k):v for k,v in saved['stopped'].items()};round_no=saved['round']
    else:no_high={k:0 for k in r.CAPS};stopped={};round_no=0
    while len(stopped)<4:
        round_no+=1
        wave(runner,f'D_inherit_{round_no:02}',inheritance(runner),source,'Feasible set contains lowerpermission incumbent through identicalinternalbudget,not forcedorderusage')
        for cap in list(stopped):
            if runner.best(cap)['asset_multiple']>stopped[cap]['wealth']*(1+1e-10):del stopped[cap];no_high[cap]=0
        active=[k for k in r.CAPS if k not in stopped]
        make=cross_neighbors if round_no%2 else wide_neighbors
        bycap={k:unique(make(r.native(runner.configs[runner.best(k)['id']]))+budget_neighbors(r.native(runner.configs[runner.best(k)['id']]),k)) for k in active}
        gains=wave(runner,f'D_cross_{round_no:02}',bycap,source,'Independent percap local execution/signal interaction verification; two completed waves below0.25percent improve stop')
        counts=r.json.loads((r.OUT/'stages'/f'D_cross_{round_no:02}'/'RESULT.json').read_text(encoding='utf-8'))['actual_counts']
        for cap in active:
            gain=gains[str(cap)]['relative_gain'];fresh=counts[str(cap)]['new_feasible_actual_paths']>0
            no_high[cap]=no_high[cap]+1 if gain<.0025 and fresh else 0
        checks={k:closure_checks(r.native(runner.configs[runner.best(k)['id']])) for k in active if no_high[k]>=2}
        if checks:
            final=wave(runner,f'E_independent_check_{round_no:02}',checks,source,'Separate smallprice/cashinteraction check after two genuine new neighborhoods; anynewwealthhigh resumes')
            for cap in checks:
                if final[str(cap)]['relative_gain']<=1e-10 and runner.best(cap)['asset_multiple']<=final[str(cap)]['after']*(1+1e-10):
                    stopped[cap]=dict(reason='Two genuine neighborhoods improve<0.25% and separate finalcrosscheck/matchedcashclosure produces no wealthhigh beyondfloatingtolerance',wave=round_no,wealth=final[str(cap)]['after'])
                else:no_high[cap]=0
        wave(runner,f'D_inherit_closure_{round_no:02}',inheritance(runner),source,'Latest lowerwinner feasibleclosure aftercrosschecks and beforeany stopping decision')
        for cap in list(stopped):
            if runner.best(cap)['asset_multiple']>stopped[cap]['wealth']*(1+1e-10):del stopped[cap];no_high[cap]=0
        r.put(r.OUT/'CONVERGENCE_CHECKPOINT.json',dict(round=round_no,no_material_high_counts=no_high,stopped=stopped,
            not_global_optimum=True,reads2026=False))
        if round_no>=12 and len(stopped)<4:
            runner.progress('adaptive_continuing_checkpoint',need_research_continuation=True)
            raise RuntimeError('Improvement persists; declare an additional mechanism/continuation instead of claiming converged')
    r.put(r.OUT/'STOPPING.json',dict(caps=stopped,criterion='two completed waves<0.25% improvement after family/cash coverage',
        no_global_optimum_claim=True,target70x={f'Cap{k}':runner.best(k)['asset_multiple']>=70 for k in r.CAPS}))
    assert all(runner.best(high)['asset_multiple']>=runner.best(low)['asset_multiple']-1e-8 for high in r.CAPS for low in r.CAPS if high>low)
    runner.progress('adaptive_historical_selection_complete')
    print('IC_ADAPTIVE_COMPLETE',flush=True)


if __name__=='__main__':main()
