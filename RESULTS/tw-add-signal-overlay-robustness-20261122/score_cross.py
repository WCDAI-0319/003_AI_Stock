"""Reconcile replay arms, matching, and timing against the aligned archive."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from admit_cross_events import load_events
from align_events import match
from audit_overlay import metrics, POSITION_EPISODES
from replay_cross import OUT, LOCAL, archived, base, save_csv


def source_matrix(source):
    native=OUT/'NATIVE_003.csv.gz'
    n=base.read_csv(native)
    original=base.read_csv(archived('ADD')/'daily_account.csv')
    _,proof,events,manifest=load_events(source,native,original.date.tolist())
    matrix=match(n,manifest['sessions'],events,manifest['covered_dates_by_code_kind'])
    saved=pd.read_csv(source/'ALIGNMENT.csv',dtype={'code':str})
    pd.testing.assert_frame_equal(matrix,saved,check_dtype=False)
    proof['coordinator_alignment_sha256']=base.digest(source/'ALIGNMENT.csv')
    proof['recomputed_alignment_matches']=True
    keyed=n[['code','order_date','signal_date','native_side','previous_units']]
    matrix=matrix.merge(keyed,on=['code','order_date','signal_date','native_side'],validate='many_to_one')
    matrix['time_window']=np.where(matrix.signal_date<'2022','train','carry')
    matrix['native_leg']=np.where(matrix.native_side.eq('SELL'),'native_sell',
                   np.where(matrix.previous_units.ge(1),'held_add','new_buy'))
    keys=['time_window','native_leg','kind','timing','side_relation','reason','lag','available_for_order']
    grouped=matrix.groupby(keys,dropna=False).size().rename('count').reset_index()
    save_csv(OUT/'CROSS_TIMING.csv',grouped)
    base.write_json(LOCAL/'cross_align_verified.json',proof)
    print('cross matrix',len(matrix),len(grouped),flush=True)


def complete_episodes(path,label):
    runner=base.load('cross_episode_score',POSITION_EPISODES)
    to=LOCAL/'cross_episode_output'/label
    to.mkdir(parents=True,exist_ok=True)
    runner.L,runner.O=path,to
    runner.main()
    result=base.read_csv(to/'position_episodes.csv.gz').rename(
        columns={'start_date':'entry','end_date':'exit','model_return':'return'})
    result['pnl']=result.sell_proceeds+result.end_mark_value-result.buy_cost
    return result


def paired_amounts(decisions, executions):
    paired=[]
    for tag in sorted(decisions.arm.unique()):
        if '_pair_signal' not in tag:
            continue
        peer=tag.replace('_pair_signal','_pair_blind')
        left=decisions[decisions.arm==tag].set_index('date')
        right=decisions[decisions.arm==peer].set_index('date')
        target=left.transferred_twd
        pd.testing.assert_index_equal(left.index,right.index)
        np.testing.assert_allclose(target,right.transferred_twd,rtol=0.,atol=.01)
        np.testing.assert_allclose(target,left.paired_exact_twd,rtol=0.,atol=.01)
        np.testing.assert_allclose(target,right.paired_exact_twd,rtol=0.,atol=.01)
        subset=target.gt(.01)
        def amounts(name):
            x=executions[executions.arm==name]
            return ((x.adjusted_capped_limit_twd-x.original_capped_limit_twd).sum(),
                    (x.adjusted_model_fill_twd-x.original_model_fill_twd).sum())
        submitted_signal,filled_signal=amounts(tag)
        submitted_blind,filled_blind=amounts(peer)
        paired.append(dict(signal_arm=tag,blind_arm=peer,target_days=len(target),
          positive_equal_days=int(subset.sum()),authorised_target_twd=left.matched_target_twd.sum(),
          equal_target_twd=target.sum(),largest_target_gap_twd=(target-right.transferred_twd).abs().max(),
          blind_names_still_match_002=int(right.loc[subset,'matches'].sum()),
          blind_names_total=int(right.loc[subset,'selected_count'].sum()),
          signal_submitted_delta_twd=submitted_signal,blind_submitted_delta_twd=submitted_blind,
          signal_modeled_fill_delta_twd=filled_signal,blind_modeled_fill_delta_twd=filled_blind))
    return pd.DataFrame(paired)

def score():
    identity=json.loads((LOCAL/'cross_identity.json').read_bytes())
    identity['alignment']=json.loads((LOCAL/'cross_align_verified.json').read_bytes())
    benchmark=base.read_csv(archived('BENCH')/'daily_account.csv')
    groups=[('ADD',archived('ADD'))]
    groups.extend((p.name,p) for p in sorted((LOCAL/'cross_wallets').iterdir()) if (p/'VERIFIED.json').is_file())
    metrics_rows=[];cash_rows=[];nav_rows=[];receipts={};decisions=[];execution=[]
    for name,p in groups:
        daily=base.read_csv(p/'daily_account.csv')
        eps=complete_episodes(p,name)
        metrics_rows.extend(metrics(name,daily,eps,benchmark))
        nav_rows.append(daily[['date','nav','fees','exposure','turnover']].assign(arm=name))
        if name=='ADD':
            continue
        proof=json.loads((p/'VERIFIED.json').read_bytes())
        for fname,digest in proof['files'].items():
            if base.digest(p/fname)!=digest:
                raise ValueError('ledger artifact hash differs: '+fname)
        receipts[name]=dict(verified_sha256=base.digest(p/'VERIFIED.json'),files=proof['files'])
        tr=base.read_csv(p/'transfers.csv')
        cap=base.read_csv(p/'fill_deltas.csv')
        tr['arm']=name
        cap['arm']=name
        decisions.append(tr)
        execution.append(cap)
        holdings=base.read_csv(p/'holdings.csv.gz')
        max_positions=holdings[holdings.quantity>=1].groupby('date').size()
        for window,start,end in [('full','2017','2026'),('train','2017','2022'),('carry','2022','2026')]:
            v=tr[tr.date.ge(start)&tr.date.lt(end)]
            c=cap[cap.date.ge(start)&cap.date.lt(end)]
            intended=c.adjusted_capped_limit_twd-c.original_capped_limit_twd
            filled=c.adjusted_model_fill_twd-c.original_model_fill_twd
            cash_rows.append(dict(arm=name,window=window,positive_transfer_days=int(v.transferred_twd.gt(.01).sum()),
              target_dates=int(v.matched_target_twd.gt(.01).sum()),same_amount_dates=int(
                  ((v.matched_target_twd-v.transferred_twd).abs().le(.01)&v.matched_target_twd.gt(.01)).sum()),
              all_target_twd=float(v.matched_target_twd.sum()),target_transferred_twd=float(v.transferred_twd.sum()),
              assigned_codes=int(v.selected_count.where(v.transferred_twd.gt(.01),0).sum()),
              matching_002_codes=int(v.matches.where(v.transferred_twd.gt(.01),0).sum()),
              original_limit_removed_by_volume_cap_twd=float((c.original_uncapped_limit_twd-c.original_capped_limit_twd).sum()),
              submitted_difference_twd=float(intended.sum()),modeled_fill_difference_twd=float(filled.sum()),
              absolute_submitted_difference_twd=float(intended.abs().sum()),absolute_fill_difference_twd=float(filled.abs().sum()),
              max_close_holdings=int(max_positions.loc[start:end].max()),
              above_15_close_days=int(max_positions.loc[start:end].gt(15).sum())))
    table=pd.DataFrame(metrics_rows)
    annual=table[table.window.str.isnumeric()].copy()
    annual['beat_0050']=annual.relative_0050.gt(0)
    wins=annual.groupby('account').beat_0050.sum().rename('years_beat_0050')
    stats=table[table.window.isin(['full','carry','train'])].merge(wins,on='account')
    basereturn=annual[annual.account=='ADD'].set_index('window').multiple
    annual['log_excess_vs_ADD']=np.log(annual.multiple/annual.window.map(basereturn))
    save_csv(OUT/'CROSS_METRICS.csv',stats)
    save_csv(OUT/'CROSS_YEARS.csv',annual)
    save_csv(OUT/'CROSS_AMOUNT.csv',pd.DataFrame(cash_rows))
    save_csv(OUT/'CROSS_NAV.csv.gz',pd.concat(nav_rows,ignore_index=True))
    decision_table=pd.concat(decisions,ignore_index=True)
    executions=pd.concat(execution,ignore_index=True)
    save_csv(OUT/'CROSS_TARGETS.csv.gz',decision_table)
    save_csv(OUT/'CROSS_FILLS_DELTA.csv.gz',executions)
    save_csv(OUT/'CROSS_PAIR_EXACT.csv',paired_amounts(decision_table,executions))
    base.write_json(OUT/'CROSS_AUDIT.json',dict(status='PASS',identity=identity,accounts=receipts,
                    program_sha256={p.name:base.digest(p) for p in OUT.glob('*.py')},
                    excluded_workspace_data='only normalized event fields were read'))
    print(stats[stats.window.eq('full')][['account','multiple','cagr','mdd','wins','complete','years_beat_0050']].to_string(index=False))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--matrix',type=Path)
    options=ap.parse_args()
    if options.matrix:
        source_matrix(options.matrix)
    else:
        score()
