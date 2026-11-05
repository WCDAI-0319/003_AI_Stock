"""Compare portable outputs with full original modules, without wrapper run/prepare.

No simulate/prepare-account entry point is called. Only two independent fresh-cash
decisions are evaluated; reference controller memory is carried separately.
"""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from cached_inputs import ROOT,sha,write

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod)
    return mod

def clean(x):return json.loads(json.dumps(x,default=lambda v:v.item() if isinstance(v,np.generic) else str(v),allow_nan=False))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--folder',required=True,type=Path);a=p.parse_args();folder=a.folder
    if (folder/'parity.json').exists():raise FileExistsError('preserve completed comparison')
    manifest=json.loads((ROOT/'CODE/portable160/strategy160/vendor_manifest.json').read_text())
    for name,row in manifest.items():
        if sha(ROOT/row['source_path'])!=row['sha256']:raise ValueError('original source changed: '+name)
    for d in ['CODE','CODE/src','CODE/research_70x','CODE/c1_independent_cash','CODE/c1_execution_activation_20261014']:
        sys.path.insert(0,str(ROOT/d))
    signal=load('reference_signals_cash','CODE/c1_independent_cash/signals_cash.py')
    alpha=load('reference_alpha','CODE/c1_p2_annual_20261015/alpha.py')
    p3=load('reference_p3','CODE/c1_p3_annual_20261015/alpha_p3.py')
    anchor=load('reference_anchor','CODE/rotation_economics_20261022.py')
    allocation=load('reference_allocation','CODE/core_shrinkage_20261026.py')
    state=load('reference_state','CODE/state_entry_exit_20261017/state_execution.py')
    probe_module=load('reference_probe','CODE/c1_frcs_20261016/rules.py')
    recycle=load('reference_recycle','CODE/strong_recycle_20261026.py')
    planner_module=load('reference_planner','CODE/c1_integrate_20261016/integration_planner.py')
    quality_module=load('reference_quality',manifest['select_quality_planner_20261023_a02c7858f97c.py']['source_path'])
    import engine_activation as kernel
    config=json.loads((ROOT/'CODE/portable160/settings.json').read_text());previous=None;checks=[]
    for day in (1,2):
        print('REFERENCE_DAY',day,'START',flush=True)
        with np.load(folder/f'day{day}_input/market.npz',allow_pickle=False) as z:panel={k:z[k].copy() for k in z.files}
        account=json.loads((folder/f'day{day}_input/account.json').read_text());codes=panel['codes'].astype(str).tolist()
        decision=json.loads((folder/f'day{day}/decision.json').read_text())
        outputstate=json.loads((folder/f'day{day}/next_state.json').read_text())['payload']
        # Original modules imported in full, independent of the wrapper AST loader.
        native=signal.targets(panel,signal.features(panel),config['cfg'])
        features=alpha.build_features(panel,native)
        for k in (5,10):
            index=features['index'];ret=np.full_like(index,np.nan)
            np.divide(index[k:],index[:-k],out=ret[k:],where=np.isfinite(index[:-k])&(index[:-k]>0));ret[k:]-=1
            features['r'+str(k)]=ret
        long,ready=p3.long_targets(panel,features,dict(p3.DEFAULT,**config['recipe']['long']))
        features.update(p3.shadow_returns(features['index'],long))
        etf=codes.index('0050');n=len(panel['dates'])
        raw=allocation.confirmed_allocation(native,anchor.anchor_targets(native,features['index'],drift=True),
            np.array([state.market_allowed(features,j,etf) for j in range(n)],bool))
        features.update(anchor.core_shadow(features['index'],raw))
        stock=np.zeros((n+1,len(codes)),np.uint8);market=np.zeros(n+1,bool)
        for t in range(n+1):
            _,labels=state.classify(features,t-1,etf)
            stock[t]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0)
            market[t]=state.market_allowed(features,t-1,etf)
        base=p3.Controller(features,codes,config['recipe'],long,ready)
        probe=probe_module.Controller(base,dict(kind='probe',destination='cash'))
        controller=recycle.StrongRecycleController(probe,stock,market,etf)
        planner=planner_module.IntegrationPlanner(codes,config['policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
        quality=quality_module.QualityPlanner(planner,stock,list(panel['dates'])+[account['order_date']],first_only=True)
        if previous is not None:
            base.current=previous['p3']['current'];base.good=previous['p3']['good']
            for name in ('restore','confirm','blocked'):setattr(probe,name,previous['probe'][name].copy())
            probe.nav=previous['probe']['nav'].copy();planner.ages=previous['planner_ages'].copy()
        # Both supplied account snapshots explicitly contain cash only and NO fills.
        assert account['bank_cash']=='1000000' and all(not account[k] for k in ('positions','pending_positions','trade_obligations','dividend_claims'))
        marks=pd.DataFrame(panel['close']).ffill().iloc[-1].to_numpy();qty=np.zeros(len(codes));cash=1e6
        book=kernel.SettlementBook(cash,account['calendar']);due=book.due_date(account['order_date']);power=book.available(due,'net')
        weights,cfg,risk=controller.decide(n,raw[-1].copy(),cash,copy.deepcopy(config['cfg']))
        cfg.update(max_orders=cfg.get('action_budget',15),outer_ticket_cap=15)
        intents=quality.plan(qty,marks,cash,weights,.0035,cfg,cfg['max_orders'],power,account['order_date'])
        tickets=kernel.map_tickets(intents,account['order_date'],15,integer=True,odd_lots=True)
        seen=[]
        for i in range(len(codes)):
            valid=np.flatnonzero(np.isfinite(panel['close'][:,i])&(panel['close'][:,i]>0));seen.append(str(panel['dates'][valid[-1]]) if len(valid) else '')
        for row in tickets:
            row['status']='STALE_ACTION' if row['code'] in account['actions_today'] else 'STALE_MARK' if seen[row['index']]!=account['signal_date'] else 'PLANNED'
        previous=dict(p3=dict(current=float(base.current),good=int(base.good)),probe=dict(restore=probe.restore.copy(),confirm=probe.confirm.copy(),blocked=probe.blocked.copy(),nav=probe.nav.copy()),planner_ages=planner.ages.copy())
        memory=dict(p3=previous['p3'],probe={k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in previous['probe'].items()},planner_ages=planner.ages.tolist())
        targets=[dict(code=c,weight=float(w),stock_state=['UNKNOWN','STRONG','WEAK','MIXED'][int(stock[n,i])]) for i,(c,w) in enumerate(zip(codes,weights))]
        expected=dict(targets=targets,orders=clean(tickets),risk=clean(risk),
            planner=clean(planner.diagnostics[-1] if planner.diagnostics else {}),
            quality=clean(quality.study_daily[-1] if quality.study_daily else {}),
            settlement_due_date=due,nav_at_prior_marks=cash,confirmed_buying_power=power,
            reserved_cash=sum(o['reserved_cash'] for o in tickets))
        expected['unreserved_buying_power']=max(0.,power-expected['reserved_cash'])
        write(folder/f'day{day}_reference.json',dict(calculation=expected,state=memory))
        for key,value in expected.items():
            if decision[key]!=value:raise AssertionError(f'day{day} parity mismatch: {key}')
        for key,value in memory.items():
            if outputstate[key]!=value:raise AssertionError(f'day{day} state mismatch: {key}')
        assert len(tickets)<=15 and expected['reserved_cash']<=power+1e-6
        for ticket in tickets:
            assert ticket['side']=='BUY' and ticket['quantity']>0 and ticket['quantity']==int(ticket['quantity'])
            assert ticket['reserved_cash']==ticket['quantity']*ticket['limit_price']*1.0035
            assert (ticket['quantity']%1000==0) if ticket['venue']=='BOARD' else ticket['quantity']<1000
        checks.append(dict(day=day,signal_date=account['signal_date'],order_date=account['order_date'],settlement_due=due,
            target_count=len(targets),positive_targets=int((weights>0).sum()),ticket_count=len(tickets),reserved_cash=expected['reserved_cash'],
            quantities_limits_venues_fees_buying_power_and_targets='EXACT_EQUAL',controller_probe_planner_state='EXACT_EQUAL',
            actual_state_sha256=sha(folder/f'day{day}/next_state.json'),reference_sha256=sha(folder/f'day{day}_reference.json')))
        print('REFERENCE_DAY',day,'EXACT_PARITY',len(tickets),'tickets',flush=True)
    first=json.loads((folder/'day1/next_state.json').read_text())
    second=json.loads((folder/'day2/decision.json').read_text())
    assert second['input_state_sha256']==first['sha256'] and second['initialization']=='CONTINUATION'
    write(folder/'parity.json',dict(status='PASS',method='FULL_ORIGINAL_MODULE_IMPORTS_NO_WRAPPER_RUN_PREPARE_ACCOUNT_VIEW_OR_SIMULATE',
        original_sources=manifest,exact_fields=list(expected),state_fields=list(memory),days=checks,
        controller_reference_memory='INDEPENDENT_REFERENCE_ONLY_NOT_IMPORTED_FROM_ACTUAL_OUTPUT',
        historical_account_replays=0,simulated_fills=0,orders_sent=0,performance_claim=False))
    print('TWO_DAY_PARITY_PASS',flush=True)

if __name__=='__main__':main()
