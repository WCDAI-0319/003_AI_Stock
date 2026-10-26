"""Human B: four bounded new full-compounding execution accounts, no old replays."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import pickle
import shutil
import sys
import time
import numpy as np
import pandas as pd
import target_research_20261026 as t
import baseline160_continuation_20261027 as prior
from strong_recycle_20261026 import StrongRecycleController
from uncapped_execution_20261027 import (MODES,build_engine,continue_engine,decision_snapshot,
                                       restore_decisions,verify_partial_ledger)


def sources():
    return dict(prior.source_bindings(),**{name:t.sha(t.R/name) for name in
        ['CODE/uncapped_execution_20261027.py','CODE/uncapped_study_20261027.py']})


def prepare():
    b=prior.prepare()  # Exact existing data/source certificates, never an account call.
    assert len(b['prefix']['dates'])==2194
    del b['prefix']  # No old account boundary may initialize a stress scenario.
    calendar_path=t.L/'continuation/effective_calendar.json'
    cal=t.read(calendar_path)
    b['calendar']=cal['dates'] if isinstance(cal,dict) else cal
    assert len(b['calendar'])==2402
    b['ids']=dict(b['ids'],full_saved_calendar=t.sha(calendar_path))
    stock=np.zeros(b['targets'].shape,np.uint8);market=np.zeros(len(stock),bool)
    for day in range(len(stock)):
        _,labels=t.classify(b['f'],day-1,b['etf'])
        stock[day]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0)
        market[day]=t.market_allowed(b['f'],day-1,b['etf'])
    b.update(stock=stock,market=market)
    bm,_=prior.benchmark_prefix(b['panel']['codes'])
    b['benchmark_row']=bm
    return b


def decision_chain(b):
    row=b['row'];panel=b['panel']
    base=t.TargetController(b['f'],panel['codes'],row['fingerprint']['recipe'],b['long']['targets'],b['long']['ready'])
    spec=importlib.util.spec_from_file_location('uncapped_fixed_original_probe',t.R/'CODE/c1_frcs_20261016/rules.py')
    rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
    probe=rules.Controller(base,dict(kind='probe',destination='cash'))
    ctrl=StrongRecycleController(probe,b['stock'],b['market'],b['etf'])
    original=t.IntegrationPlanner(panel['codes'],row['fingerprint']['applied_policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
    planner=t.frozen_quality(True)(original,b['stock'],panel['dates'],first_only=True)
    return ctrl,planner


def case(mode,asset):
    if mode not in MODES or asset not in ['strategy','benchmark']:raise ValueError('declared pair only')
    return dict(task=t.D.name,version=prior.VERSION if asset=='strategy' else 'same_engine_0050_buy_hold',
        execution_stress=mode,asset=asset,period='full_compounding_2017_2026',path='OHLC',bps=35,
        initial_capital=1000000,funding='preopen',ticket_cap=15,capital_cap=None,withdrawals=False)


def durable(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(path.suffix+'.partial')
    temporary.write_bytes(pickle.dumps(value,protocol=pickle.HIGHEST_PROTOCOL))
    temporary.replace(path)


def run_one(b,mode,asset):
    declaration=t.read(t.D/'BATCH_045.json')
    assert declaration['producer_sources']==sources() and declaration['max_new_full_accounts']==4
    c=case(mode,asset);key=t.keyfor(c)
    if any(x['id']==key for x in t.read(t.D/'LEDGER_INDEX.json')['accounts']):
        entry=next(x for x in t.read(t.D/'LEDGER_INDEX.json')['accounts'] if x['id']==key)
        assert t.sha(t.R/entry['folder']/'receipt.json')==entry['receipt_sha256']
        row=t.read(t.R/entry['folder']/'receipt.json');assert row['case']==c
        for name,h in row['files'].items():assert t.sha(t.R/entry['folder']/name)==h
        print('REUSE completed new stress',key,flush=True);return row
    engine=build_engine(mode)
    parent=b['row'] if asset=='strategy' else b['benchmark_row']
    cfg=copy.deepcopy(parent['fingerprint']['settings']['cfg'])
    assert cfg['max_orders']==15
    targets=b['targets'] if asset=='strategy' else np.zeros_like(b['targets'])
    if asset=='benchmark':targets[:,b['etf']]=1.
    fp=dict(case=c,producer_sources=sources(),inputs=b['ids'],original_fixed_baseline_receipt=t.sha(t.R/b['row']['folder']/'receipt.json'),
        settings=parent['fingerprint']['settings'],recipe=b['row']['fingerprint']['recipe'] if asset=='strategy' else None,
        applied_policy=b['row']['fingerprint']['applied_policy'] if asset=='strategy' else None,
        declaration_sha256=t.sha(t.D/'BATCH_045.json'),design_sha256=t.sha(t.D/'UNCAPPED_EXECUTION_DESIGN.md'),
        engine_binding=engine.binding,cutoff='2026-10-12',actual_fee=.0035,capital_policy='UNLIMITED_FULL_COMPOUNDING',
        corporate_actions='UNCHANGED_SYNTHETIC_RETURN_UNITS_NOT_REAL_ENTITLEMENT_CERTIFICATION',
        interpretation='FIXED_EXECUTION_SENSITIVITY_NOT_ACTUAL_FILLS_OR_RETURN_BOUND',
        forward_classification='EXPOSED_DIAGNOSTIC_NO_TUNING_NOT_NEW_OOS')
    work=t.L/'uncapped'/key;fullfile=work/'full.pkl';histfile=work/'history.pkl';histfolder=work/'history_ledger';folder=work/'ledger'
    statefile=work/'STARTED.json';tailfile=work/'TAIL_STARTED.json'
    t.rt.ledger_storage.OUT=t.L.resolve()
    if fullfile.exists():
        saved=pickle.loads(fullfile.read_bytes());assert saved['fingerprint']==fp
        result=saved['result'];history=saved['history'];histproof=saved['history_verification'];seconds=saved['seconds']
    else:
        controller,planner=decision_chain(b) if asset=='strategy' else (None,None)
        if histfile.exists():
            saved=pickle.loads(histfile.read_bytes());assert saved['fingerprint']==fp
            history=saved['result'];restore_decisions(controller,planner,saved['decision_state']);seconds=saved['seconds']
        else:
            if statefile.exists() or histfolder.exists():raise RuntimeError('history attempt lacks durable result; no blind rerun')
            t.put(statefile,dict(status='STARTED_NO_RETRY',case=c,fingerprint=fp))
            t.note('STARTED B045 '+mode+' '+asset+' newfullaccount '+key+'; ownhistory thenown186rowtail, no originalidentity replay.')
            n=2194;panel={k:v if k=='codes' else v[:n] for k,v in b['panel'].items()}
            tick=time.monotonic()
            history=engine.simulate(panel,targets[:n],.0035,cfg,b['calendar'],path='OHLC',funding='preopen',integer=True,
                initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True)
            seconds=time.monotonic()-tick;history['execution_stress']=engine.binding
            durable(histfile,dict(fingerprint=fp,result=history,decision_state=decision_snapshot(controller,planner),seconds=seconds))
        n=len(history['dates']);assert n==2194 and history['dates'][-1]=='2025-12-31'
        if not (histfolder/'COMPLETE.json').exists():histfolder.mkdir(parents=True,exist_ok=True);t.rt.save_result(history,histfolder,fp,'stress_history')
        vcase=dict(name=key,cap=15,cost_bps=35,path='OHLC',funding='preopen',integer=True)
        histproof=verify_partial_ledger(vcase,{k:v if k=='codes' else v[:n] for k,v in b['panel'].items()},b['calendar'],histfolder,mode)
        frozen=work/'HISTORY_FROZEN.json'
        freeze=dict(case=c,fingerprint=fp,history_payload_sha256=t.sha(histfile),metrics=t.rt.ledger_storage.metric(history),accounting=histproof)
        if frozen.exists():assert t.read(frozen)==freeze
        else:t.put(frozen,freeze)
        print('HISTORY VERIFIED/FROZEN',mode,asset,key,freeze['metrics']['asset_multiple'],flush=True)
        if tailfile.exists():raise RuntimeError('tail started without durable full payload; no automatic rerun')
        t.put(tailfile,dict(status='STARTED_NO_RETRY',case=c,history_freeze_sha256=t.sha(frozen),fingerprint=fp))
        tick=time.monotonic();result=continue_engine(engine,b['panel'],targets,cfg,b['calendar'],history,controller,planner)
        seconds+=time.monotonic()-tick
        durable(fullfile,dict(fingerprint=fp,result=result,history=history,history_verification=histproof,seconds=seconds))
    if not (folder/'COMPLETE.json').exists():folder.mkdir(parents=True,exist_ok=True);t.rt.save_result(result,folder,fp,'stress_fullperiod')
    vcase=dict(name=key,cap=15,cost_bps=35,path='OHLC',funding='preopen',integer=True)
    proof=verify_partial_ledger(vcase,b['panel'],b['calendar'],folder,mode)
    y=prior.year_view(result,len(history['dates']),history)
    metrics=t.rt.ledger_storage.metric(result);hm=t.rt.ledger_storage.metric(history);ym=t.rt.ledger_storage.metric(y)
    assert np.array_equal(result['nav'][:2194],history['nav'])
    assert ym['total_return']==result['metrics']['annual_returns']['2026']
    for name,value in [('metrics_history.json',hm),('metrics_continuous2026.json',ym),('STRESS_ACCOUNTING.json',proof),('HISTORY_ACCOUNTING.json',histproof)]:
        t.rt.write(folder/name,value)
    complete=t.read(folder/'COMPLETE.json');complete['files']={p.name:t.sha(p) for p in folder.iterdir() if p.is_file() and p.name not in ['COMPLETE.json','receipt.json']};t.rt.write(folder/'COMPLETE.json',complete)
    dest=t.D/'ledgers'/key;dest.mkdir(parents=True,exist_ok=True)
    row=dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),fingerprint=fp,metrics=metrics,
        metrics_history=hm,metrics_continuous2026=ym,annual=result['metrics']['annual_returns'],seconds=seconds,
        historical_rows_simulated=2194,newyear_rows_simulated=186,old_completed_identity_replays=0,
        accounting=proof,history_accounting=histproof,files={p.name:t.sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'})
    t.put(folder/'receipt.json',row)
    for p in folder.iterdir():
        if p.is_file():
            q=dest/p.name
            if q.exists():assert t.sha(q)==t.sha(p)
            else:shutil.copyfile(p,q)
    index=t.read(t.D/'LEDGER_INDEX.json');assert not any(x['id']==key for x in index['accounts'])
    index['accounts'].append(dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),receipt_sha256=t.sha(dest/'receipt.json')));t.put(t.D/'LEDGER_INDEX.json',index)
    t.put(t.D/('UNCAPPED_RESULT_'+mode+'_'+asset.upper()+'.json'),row)
    t.note('DONE B045 '+mode+' '+asset+' '+key+' fullmultiple'+str(metrics['asset_multiple'])+' own2026return'+str(ym['total_return'])+' history/fullaccountingPASS, originalreplays0.')
    print(json.dumps(dict(mode=mode,asset=asset,id=key,history=hm['asset_multiple'],cumulative=metrics['asset_multiple'],year2026=ym['total_return'],partial=proof['partial_fills'],seconds=seconds)),flush=True)
    return row


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8');bundle=prepare()
    for mode in MODES:
        for asset in ['strategy','benchmark']:run_one(bundle,mode,asset)
