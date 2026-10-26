"""Predeclared historical source-fault accounts; reuse completed controls."""
from pathlib import Path
import sys,time,pickle,shutil,importlib.util
import numpy as np
import pandas as pd
import target_research_20261026 as t
from source_outage_context_20261026 import context
from source_qualification_20261026 import SourceQualifiedController
from strong_recycle_20261026 import StrongRecycleController
from source_price_expert_20261026 import SourcePriceController


def case(scenario,arm):
    if scenario not in ['permanent','recovery'] or arm not in ['parent','abstention','price_expert']:raise ValueError('Only declared source-fault cells')
    version={'parent':'source_guard_parent','abstention':'selected_core_source_abstention','price_expert':'selected_core_source_price_expert'}[arm]
    return dict(task=t.D.name,version=version,period='historical',path='OHLC',bps=35,initial_capital=1000000,funding='preopen',ticket_cap=15,kind='SYNTHETIC_HISTORICAL_SOURCE_FAULT',scenario=scenario,arm=arm,source_cutoff='2023-04-20',restore_date='2023-08-11' if scenario=='recovery' else None)


def run(exp,scenario,arm):
    c=case(scenario,arm);prior=t.completed(c)
    if prior is not None:print('REUSE stress',prior['id'],flush=True);return prior
    batch=17 if arm=='price_expert' else 16
    declaration=t.read(t.D/('BATCH_%03d.json'%batch));assert declaration['new_historical_stress_accounts']==(2 if batch==17 else 4) and declaration['max_new_forward_accounts']==0
    key=t.keyfor(c);payload=t.L/'numerical'/(key+'.pkl');started=t.L/'started'/(key+'.json');folder=t.L/'wallets'/key
    if started.exists() and not payload.exists():raise RuntimeError('STARTED source-fault case without payload: no blind retry')
    if folder.exists() and not payload.exists():raise RuntimeError('Existing source-fault folder without durable payload')
    panel,cal,f,long,data,proof=context(exp,scenario)
    if not proof['scenario_exercised']:raise RuntimeError('Predeclared failure/recovery not exercised; do not change date or open accounts')
    original=t.read(t.D/'HISTORICAL_RESULT_confirmed_regime_first_quality_strong_recycle.json')
    settings=original['fingerprint']['settings'];recipe=original['fingerprint']['recipe']
    names=['CODE/source_guard_stress_20261026.py','CODE/source_outage_context_20261026.py','CODE/source_qualification_20261026.py','CODE/observed_source_20261026.py','CODE/strong_recycle_20261026.py','CODE/rotation_economics_20261022.py','CODE/c1_frcs_20261016/rules.py','CODE/c1_p3_annual_20261015/alpha_p3.py','CODE/c1_integrate_20261016/integration_planner.py','CODE/c1_execution_activation_20261014/engine_activation.py','RESULTS/c2-select-freshness-quality-20261022/PRODUCER_SOURCE/select_quality_planner_20261023_a02c7858f97c.py']
    producers={n:t.sha(t.R/n) for n in names}
    if arm=='price_expert':producers['CODE/source_price_expert_20261026.py']=t.sha(t.R/'CODE/source_price_expert_20261026.py')
    fp=dict(case=c,settings=settings,applied_policy=original['fingerprint']['applied_policy'],recipe=recipe,original_normal_parent_id=original['id'],synthetic_input=proof,producer_sources=producers,source_correction_used=False,cutoff=str(panel['dates'][-1]),score_start=str(panel['dates'][0]),historical_goal_result=False,limits='Exposed historical artificial source access. Notnormal9winvalidation, actualoutage orOOS; parent/candidate share70%cutoff andscenario.')
    if arm=='price_expert':
        control=t.completed(case(scenario,'parent'))
        if control is None:raise RuntimeError('Verified completed paired control required; never replay it')
        for field in ['settings','applied_policy','recipe','synthetic_input']:
            if control['fingerprint'][field]!=fp[field]:raise RuntimeError('Paired control identity mismatch: '+field)
        fp.update(reused_control_id=control['id'],price_expert_input_identity_sha256=t.sha(t.D/'PRICE_EXPERT_INPUT_IDENTITY.json'),price_expert_layer='After P3 shadow call, before original probe and STRONG recycle')
    if payload.exists():
        saved=pickle.loads(payload.read_bytes());assert saved['case']==c
        r=saved['result'];seconds=saved['seconds'];fp=saved['fingerprint'];print('REUSE durable stress payload',key,flush=True)
    else:
        for n,h in producers.items():
            if n.startswith('CODE/') and Path(n).name in ['source_guard_stress_20261026.py','source_outage_context_20261026.py','source_qualification_20261026.py','observed_source_20261026.py','source_price_expert_20261026.py']:
                q=t.D/'PRODUCER_SOURCE'/(Path(n).stem+'_'+h[:12]+'.py')
                if not q.exists():q.write_bytes((t.R/n).read_bytes())
        spec=importlib.util.spec_from_file_location('stress_original_probe_rules',t.R/'CODE/c1_frcs_20261016/rules.py');rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)
        base=t.TargetController(f,panel['codes'],recipe,long['targets'],long['ready'])
        price_controller=None
        if arm=='price_expert':
            price_controller=SourcePriceController(base,data['failed_preopen'],data['budget_preopen'],True);base=price_controller
        probe=rules.Controller(base,dict(kind='probe',destination='cash'))
        e=list(panel['codes']).index('0050')
        parent=StrongRecycleController(probe,data['stock_preopen'],data['confirmed_preopen'],e)
        controller=SourceQualifiedController(parent,data['failed_preopen'],data['budget_preopen'],data['confirmed_preopen'],e,arm=='abstention')
        planner=t.frozen_quality(True)(t.IntegrationPlanner(panel['codes'],fp['applied_policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6)),data['stock_preopen'],panel['dates'],first_only=True)
        t.rt.ledger_storage.OUT=t.L.resolve()
        t.put(started,dict(case=c,fingerprint=fp,started_at=time.time(),status='STARTED_NO_RETRY'))
        t.note('STARTED B%03d synthetic sourcefault '%batch+scenario+'/'+arm+' id'+key+'; freshcontinuous1m independentcontroller, no normalaccountreplay.')
        tick=time.monotonic();r=t.rt.simulate(panel,data['targets'],.0035,settings['cfg'],cal,path='OHLC',funding='preopen',integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=False);seconds=time.monotonic()-tick
        assert controller.calls==len(panel['dates'])
        r['source_guard_daily']=controller.daily
        if price_controller is not None:
            assert price_controller.calls==len(panel['dates'])
            r['source_price_expert_daily']=price_controller.daily
        payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(pickle.dumps(dict(case=c,result=r,seconds=seconds,fingerprint=fp),protocol=pickle.HIGHEST_PROTOCOL))
    t.rt.ledger_storage.OUT=t.L.resolve()
    if not (folder/'COMPLETE.json').exists():folder.mkdir(parents=True,exist_ok=True);t.rt.save_result(r,folder,fp,'historical')
    if not (folder/'source_guard_daily.csv').exists():pd.DataFrame(r['source_guard_daily']).to_csv(folder/'source_guard_daily.csv',index=False)
    if 'source_price_expert_daily' in r and not (folder/'source_price_expert_daily.csv').exists():pd.DataFrame(r['source_price_expert_daily']).to_csv(folder/'source_price_expert_daily.csv',index=False)
    metrics=t.rt.ledger_storage.metric(r);annual=r['metrics']['annual_returns'];bp,bm=t.benchmark('historical');by=bm.get('annual',t.read(bp/'annual_returns.json'))
    wins=sum(annual[str(y)]>by[str(y)]+1e-12 for y in range(2017,2026))
    dest=t.D/'ledgers'/key;dest.mkdir(parents=True,exist_ok=True)
    row=dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),fingerprint=fp,metrics=metrics,annual=annual,wins=wins,seconds=seconds,benchmark_id=bp.name,benchmark_return=bm['metrics']['total_return'],target_met=False,goal_result=False,synthetic_stress_only=True,files={p.name:t.sha(p) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'})
    t.put(folder/'receipt.json',row)
    for p in folder.iterdir():
        if p.is_file():
            q=dest/p.name
            if q.exists():assert t.sha(q)==t.sha(p)
            else:shutil.copyfile(p,q)
    index=t.read(t.D/'LEDGER_INDEX.json');index['accounts'].append(dict(id=key,case=c,folder=dest.relative_to(t.R).as_posix(),receipt_sha256=t.sha(dest/'receipt.json')));t.put(t.D/'LEDGER_INDEX.json',index)
    t.put(t.D/('SOURCE_STRESS_RESULT_'+scenario+'_'+arm+'.json'),row)
    t.note('DONE B%03d synthetic '%batch+scenario+'/'+arm+' id'+key+' multiple'+str(metrics['asset_multiple'])+' stressannualwins'+str(wins)+'; notnormalhistoricalcandidate/goal.')
    print(dict(id=key,scenario=scenario,arm=arm,multiple=metrics['asset_multiple'],stress_wins=wins,seconds=seconds,goal_result=False),flush=True)
    return row


if __name__=='__main__':
    import argparse
    sys.stdout.reconfigure(encoding='utf8');p=argparse.ArgumentParser();p.add_argument('--scenario',choices=['permanent','recovery']);p.add_argument('--arm',choices=['parent','abstention','price_expert']);p.add_argument('--all',action='store_true');a=p.parse_args();exp=t.Experiment()
    if a.all:
        for scenario in ['permanent','recovery']:
            for arm in ['parent','abstention']:run(exp,scenario,arm)
    else:run(exp,a.scenario,a.arm)
