"""Reconstruct the ADD paper path and next plan with explicit financial vintages."""
import argparse
from copy import deepcopy
from datetime import date
import json
from pathlib import Path

import numpy as np

from materialize_paper_states import engine, materialize
from official_inputs import financial_records, numeric, roc_date
from paper_cutover import NEW, add_identity, add_planner
from paper_rules import digest, execution_011, ticket_key
from fubon_cost_netting_replay import research_engine, replace_once

END='2026-11-20'
NEXT='2026-11-23'
DATED_SNAPSHOT='2026-11-17'
INPUT_RECEIPT=Path(__file__).with_name('PAPER_REPLAY_STATE_RECEIPT.json')
SAVED_SEPT=engine.PRIOR/'capture_cli_20261110'
LEGACY_WORKBOOK_SHA='50a63bbe6079656788742342199771a9ddd5604dc143dbac387d5106bbc94bfa'
LEGACY_CHECKPOINT_SHA='50ee412a6c465aee9d2d7cd82f7ff3a09a1c05f7daf3199ef445779bc6aeaae5'
FORMAL_WORKBOOK='libfile_ea05c6b0c0748191aaa68599e3f8ceff'


def checked(folder,name):
    body=folder/(name+'.body')
    receipt=engine.read(folder/(name+'.receipt.json'))
    if digest(body)!=receipt['sha256'] or receipt['status']!=200:
        raise ValueError('snapshot content or receipt differs: '+name)
    return engine.read(body),receipt


def financial_inputs(published):
    oct_rows,current=checked(published,'revenue')
    sep_rows,previous=checked(SAVED_SEPT,'revenue')
    if {r['出表日期'] for r in oct_rows}!={'1151117'} or {r['資料年月'] for r in oct_rows}!={'11510'}:
        raise ValueError('not the fixed October table')
    if {r['資料年月'] for r in sep_rows}!={'11509'} or original_date(previous)>'2026-11-10':
        raise ValueError('not the sealed September capture')
    prior={r['公司代號']:dict(month='2026-09',
        revenue=numeric(r['營業收入-當月營收']),
        yoy=numeric(r['營業收入-去年同月增減(%)']) if numeric(r['營業收入-去年當月營收']) else float('nan'))
        for r in sep_rows}
    parsed,_=financial_records(oct_rows,prior,current['captured_utc'],original_date(current),{})
    return parsed,previous,current


def original_date(receipt):
    from datetime import datetime,timedelta,timezone
    value=receipt.get('captured_utc',receipt.get('finished_utc')).replace('Z','+00:00')
    return datetime.fromisoformat(value).astimezone(timezone(timedelta(hours=8))).date().isoformat()


def apply_financials(panel,records,available):
    """Set the retrospective model clock, while retaining the actual capture in evidence."""
    updated=dict(panel)
    for k in ('revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days','revenue_available_at'):
        updated[k]=panel[k].copy()
    code_index={c:i for i,c in enumerate(panel['codes'].astype(str))}
    days=panel['dates'].astype(str)
    for t in np.flatnonzero(days>=available):
        age=(date.fromisoformat(days[t])-date.fromisoformat(available)).days
        for code,row in records.items():
            if code not in code_index:
                continue
            i=code_index[code]
            updated['revenue_yoy_pct'][t,i]=row['yoy']
            updated['prior_revenue_yoy_pct'][t,i]=row['prior_yoy']
            updated['revenue_age_days'][t,i]=age
            updated['revenue_available_at'][t,i]=available
    return updated


def reproduce(panel,start,seed,actions,names,*,historical_receipt=False):
    # Historical saved hashes include the original mutable controller reference.
    trace=materialize(panel,start,deepcopy(seed),actions,names,engine.signal_context(panel),
                      snapshot_controller=not historical_receipt)
    if [row['plan']['date'] for row in trace]!=[x['date'] for x in engine.read(INPUT_RECEIPT)['days']]:
        raise ValueError('the 11 frozen trading sessions must reconcile')
    return trace


def recorded_baseline(trace):
    for actual,wanted in zip(trace,engine.read(INPUT_RECEIPT)['days'],strict=True):
        day=actual['settlement']
        if (round(float(day['nav']),6),len(actual['plan']['tickets']),len(day['fills'])) != (
                wanted['nav'],wanted['tickets'],wanted['fills']):
            raise ValueError('old admitted checkpoint mismatch: '+day['date'])
        from hashlib import sha256
        if sha256(engine.saved.canonical(actual)).hexdigest()!=wanted['state_sha256']:
            raise ValueError('old admitted full state mismatch: '+day['date'])


def plan_next(panel,last,company_rows,action_codes,path,binding_checkpoint):
    legacy=engine.saved.dependency_identity()
    archive,_,_,legacy_state=engine.original.check_checkpoint(binding_checkpoint)
    if legacy_state['strategy']!='original_A_strong_recycle':
        raise ValueError('restatement binding must identify the verified legacy input')
    anchor=digest(binding_checkpoint/'checkpoint193.json')
    identity=add_identity(legacy,anchor)
    simulation,tax,_,_=research_engine(True)
    _,capacity=execution_011(simulation,engine.saved.frozen.rt.simulate,replace_once,tax)
    use_plan=add_planner(engine.saved,capacity,lambda: identity,identity)
    account=deepcopy(last['account'])
    day=last['settlement']
    account.update(signal_date=END,order_date=NEXT,positions=day['positions'],bank_cash=day['bank_cash'],
                   trade_obligations=day['trade_obligations'],actions_today=sorted(action_codes))
    if account['trading_calendar'][account['trading_calendar'].index(END)+1]!=NEXT:
        raise ValueError('next trading day differs')
    path.mkdir(parents=True,exist_ok=False)
    market=path/'market.npz'
    np.savez_compressed(market,**panel)
    state=deepcopy(last['controller'])
    state['identity']=identity
    answer=use_plan(market,account,state,company_rows)
    decision=dict(schema='strategy193.decision.v1',plan=answer['plan'],
                  account_sha256=engine.saved.digest(account),state_sha256=engine.saved.digest(answer['post_state']))
    for name,item in [('account',account),('decision',decision),('next_state',answer['post_state']),('settlement',day)]:
        engine.original.write(path/(name+'.json'),item)
    files={name:digest(path/name) for name in ('account.json','decision.json','next_state.json','market.npz')}
    manifest=dict(schema='strategy193.checkpoint.v1',files=files,bootstrap=archive['bootstrap'],runtime=archive['runtime'],
                  settlement_sha256=digest(path/'settlement.json'))
    assert answer['post_state']['strategy']==NEW and answer['post_state']['market_prefix_sha256']==engine.runtime.panel_hash(panel)
    return manifest,answer['plan'],anchor


def save(path,value):
    path.write_bytes(engine.saved.canonical(value))


def run(output,binding_checkpoint):
    panel,start,seed,actions,names,quotes,prior,_=engine.use_sources()
    october,sep_receipt,oct_receipt=financial_inputs(engine.RECENT)
    companies,company_receipt=checked(engine.RECENT,'companies')
    last_companies,_=checked(SAVED_SEPT,'companies')
    upcoming,upcoming_receipt=checked(engine.RECENT,'upcoming')
    code_set=set(panel['codes'].astype(str))
    date_specific={r['Code'] for r in upcoming if roc_date(r['Date'])==NEXT and r['Code'] in code_set}
    next_actions=actions[NEXT]|date_specific
    if actions[NEXT]!=date_specific:
        raise ValueError('11/23 announced actions differ across official endpoints')
    def eligible(rows):
        key=list(rows[0])
        import re
        return {r[key[1]] for r in rows if r[key[4]].strip() in ('－','-') and re.fullmatch('[1-9][0-9]{3}',r[key[1]])}
    changed=eligible(companies)^eligible(last_companies)
    if changed & code_set:
        raise ValueError('market-axis qualification has changed: '+','.join(sorted(changed & code_set)))

    archived=reproduce(panel,start,seed,actions,names,historical_receipt=True)
    recorded_baseline(archived)
    baseline=reproduce(panel,start,seed,actions,names)
    oct_panel=apply_financials(panel,october,DATED_SNAPSHOT)
    reconciled=reproduce(oct_panel,start,seed,actions,names)
    output.mkdir(parents=True,exist_ok=False)
    comparison=[]
    for old,new in zip(baseline,reconciled,strict=True):
        d0,d1=old['settlement'],new['settlement']
        k0=list(map(ticket_key,old['plan']['tickets']))
        k1=list(map(ticket_key,new['plan']['tickets']))
        comparison.append(dict(date=d1['date'],september_nav=d0['nav'],dated_october_nav=d1['nav'],
                               nav_delta=float(d1['nav'])-float(d0['nav']),tickets=len(k1),fills=len(d1['fills']),
                               same_orders=k0==k1,same_execution=d0['fills']==d1['fills']))
    manifest,plan,binding=plan_next(oct_panel,reconciled[-1],companies,next_actions,output/'checkpoint',binding_checkpoint)
    manifest.update(source_baseline=dict(revenue_sha256=oct_receipt['sha256'],companies_sha256=company_receipt['sha256']),
                    source_identities=dict(admitted_reconstruction='RETROSPECTIVE_DATED_SOURCE_RECONSTRUCTION',
                        original_september_capture=sep_receipt,october_official_capture=oct_receipt,
                        companies_capture=company_receipt,next_actions_capture=upcoming_receipt),
                    add_restatement=dict(initial_binding=binding,classification='RETROSPECTIVE_DATED_SOURCE_RECONSTRUCTION'))
    save(output/'checkpoint/checkpoint193.json',manifest)
    engine.original.check_checkpoint(output/'checkpoint')
    _,old_plan,_=plan_next(panel,baseline[-1],companies,next_actions,output/'september_plan_audit',binding_checkpoint)
    save(output/'11_SESSION_LEDGER.json',reconciled)
    save(output/'11_SESSION_RECONCILIATION.json',comparison)
    save(output/'11-23_PLAN.json',plan)
    save(output/'11-23_PLAN_SENSITIVITY.json',old_plan)
    result=dict(target=dict(file_id=FORMAL_WORKBOOK,expected_version=18,expected_sha256=LEGACY_WORKBOOK_SHA,
                 expected_checkpoint_sha256=LEGACY_CHECKPOINT_SHA),
                first_order='2026-11-06',cutoff=END,next_order=NEXT,observation_end='2026-11-30',
                vintage=dict(table_date=DATED_SNAPSHOT,capture_utc=oct_receipt['captured_utc'],
                 precise_filing_and_revision_time='UNKNOWN',cohort=len(october),on_existing_market_axis=len(set(october)&code_set),
                 eligibility_delta_outside_frozen_axis=sorted(changed-code_set)),
                sources=dict(quotes=quotes,prior=prior,october=oct_receipt,upcoming=upcoming_receipt),
                binding=binding,nav=reconciled[-1]['settlement']['nav'],day_summary=comparison,
                next_tickets=plan['tickets'],september_next_tickets=old_plan['tickets'],
                files={x.relative_to(output).as_posix():digest(x) for x in output.rglob('*') if x.is_file()})
    save(output/'HANDOFF_RECEIPT.json',result)
    print(json.dumps(dict(nav=result['nav'],day_summary=comparison,plan=plan,
                          september_plan=old_plan,vintage=result['vintage']),ensure_ascii=False,default=lambda x:x.item()))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    ap.add_argument('--binding-checkpoint',type=Path,default=engine.CHECKPOINT,
                    help='verified legacy checkpoint used as the existing runtime transition identity')
    args=ap.parse_args()
    run(args.output,args.binding_checkpoint)
