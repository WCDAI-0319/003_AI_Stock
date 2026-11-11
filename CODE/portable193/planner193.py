#!/usr/bin/env python3
"""193 model planning with full state transition; isolated candidate only."""
import argparse,hashlib,importlib.util,json,pathlib,platform,sys
import numpy as np
import pandas as pd
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent/'migration_supp_193'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'CODE/portable160'),str(ROOT/'CODE'),str(ROOT/'RESULTS/preopen-us-risk-research-20261110')]
import daily_paper_cli as cli
from strategy160 import runtime
import target_research_20261026 as frozen
from fubon_cost_netting_replay import research_engine

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def canonical(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False,default=lambda x:x.item()).encode()
def read(p): return json.loads(pathlib.Path(p).read_bytes())
def digest(v): return hashlib.sha256(canonical(v)).hexdigest()
def dependency_identity():
    manifest=ROOT/'DEPENDENCY_TRANSPORT_MANIFEST.json'
    for name,item in read(manifest)['files'].items():
        if sha(ROOT/name)!=item['transport_sha256']: raise ValueError('source changed: '+name)
    return {'manifest_sha256':sha(manifest),'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'machine':platform.machine(),'program_sha256':{name:sha(HERE/name) for name in ('planner193.py','daily193.py','transaction193.py','final193.py','read_final193.py')}}

def plan(market_path,account,state,companies, predecision=False):
    ident=dependency_identity();panel=runtime.read_market(market_path);codes=panel['codes'].astype(str).tolist();n=len(panel['dates'])
    if state['strategy']!='original_A_strong_recycle':raise ValueError('wrong strategy')
    if state['codes']!=codes:raise ValueError('codes differ')
    if predecision:
        if state['prefix_sha256']!=runtime.panel_hash(panel) or state['signal_date']!=str(panel['dates'][-1]):raise ValueError('predecision prefix mismatch')
        expected_prev=str(panel['dates'][-2])
        if state['consumed_signal_date']!=expected_prev:raise ValueError('predecision signal already consumed or stale')
    else:
        if state['stage']!='POST_DECISION' or state['last_order_date']!=account['signal_date'] or state['last_signal_date']!=str(panel['dates'][-2]):raise ValueError('stale or duplicate signal state')
        if state['market_prefix_sha256']!=runtime.panel_hash(panel,n-1):raise ValueError('historical market prefix changed')
        if state['identity']!=ident:raise ValueError('source/environment changed')
    if account['signal_date']!=str(panel['dates'][-1]):raise ValueError('account signal mismatch')
    config=read(ROOT/'CODE/portable160/settings.json'); receipt=read(frozen.D/'HISTORICAL_RESULT_original_A_strong_recycle.json')
    if receipt['fingerprint']['recipe']!=config['recipe'] or receipt['fingerprint']['settings']['cfg']!=config['cfg'] or receipt['fingerprint']['applied_policy']!=config['policy']:raise ValueError('configuration mismatch')
    calc,f,_,long,ready,etf=runtime.prepare(panel,config)
    native=calc.signal.targets(panel,calc.signal.features(panel),config['cfg']); raw=calc.anchor.anchor_targets(native,f['index'],drift=True);f.update(calc.anchor.core_shadow(f['index'],raw))
    market=np.array([calc.state.market_allowed(f,i-1,etf) for i in range(n+1)],bool);stock=np.zeros((n+1,len(codes)),np.uint8)
    for i in range(n+1):
        _,labels=calc.state.classify(f,i-1,etf);stock[i]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0)
    old_hash=receipt['fingerprint']['producer_sources']['CODE/strong_recycle_20261026.py'];old=frozen.D/'PRODUCER_SOURCE'/f'strong_recycle_20261026_{old_hash[:12]}.py'
    if sha(old)!=old_hash:raise ValueError('recycle source changed')
    spec=importlib.util.spec_from_file_location('candidate193_recycle',old);recycle=importlib.util.module_from_spec(spec);spec.loader.exec_module(recycle)
    base=calc.p3.Controller(f,codes,config['recipe'],long,ready);base.current=state['p3']['current'];base.good=state['p3']['good']
    probe=calc.probe.Controller(base,dict(kind='probe',destination='cash'))
    if set(state['probe'])!={'current','good','nav','blocked','confirm','restore','bridge'}:raise ValueError('incomplete probe state')
    for key,value in state['probe'].items():
        old_value=getattr(probe,key);setattr(probe,key,np.asarray(value,dtype=old_value.dtype) if isinstance(old_value,np.ndarray) else value)
    ctrl=recycle.StrongRecycleController(probe,stock,market,etf)
    planner=calc.planner.IntegrationPlanner(codes,config['policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6));planner.ages=np.asarray(state['planner_ages'],int)
    quality=frozen.frozen_quality()(planner,stock,list(panel['dates'])+[account['order_date']]);view=runtime.account_view(account,panel,calc.kernel)
    weights,cfg,risk=ctrl.decide(n,raw[-1],view['nav'],config['cfg'].copy());core=dict(cfg,max_orders=cfg.get('action_budget',15),outer_ticket_cap=15)
    _,_,_,reserve=research_engine(True);fee=.001425;keys=list(companies[0]);names={r[keys[1]]:r['公司簡稱'] for r in companies};names['0050']='元大台灣50';ages=planner.ages.copy()
    def build(buying_power):
        intents=quality.plan(view['qty'],view['marks'],view['planning_cash'],weights,fee,core,core['max_orders'],buying_power,account['order_date']); tickets=calc.kernel.map_tickets(intents,account['order_date'],15)
        for o in tickets:o['reserved_cash']=reserve(o,fee) if o['side']=='BUY' else 0.;o['name']=names.get(o['code'],o['code'])
        return tickets
    tickets=build(view['confirmed'])
    if sum(o['reserved_cash'] for o in tickets)>view['confirmed']+1e-7:
        planner.ages=ages;tickets=build(max(0.,view['confirmed']-300))
    if sum(o['reserved_cash'] for o in tickets)>view['confirmed']+1e-7:raise ValueError('reservation exceeds buying power')
    for o in tickets:
        o['status']='PLANNED'
        if o['code'] in account['actions_today'] or view['seen'][o['index']]!=account['signal_date']:raise ValueError('action or stale mark')
    newprobe={k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in vars(probe).items() if k in ('current','good','nav','blocked','confirm','restore','bridge')}
    post={'schema':'strategy193.controller.v1','stage':'POST_DECISION','strategy':'original_A_strong_recycle','last_signal_date':account['signal_date'],'last_order_date':account['order_date'],'market_prefix_sha256':runtime.panel_hash(panel),'identity':ident,'codes':codes,'p3':{'current':base.current,'good':base.good},'probe':newprobe,'planner_ages':planner.ages.tolist()}
    return {'plan':{'signal':account['signal_date'],'date':account['order_date'],'due':view['due'],'buying_power':view['confirmed'],'tickets':tickets},'post_state':post}

def main():
    p=argparse.ArgumentParser();p.add_argument('--market',required=True);p.add_argument('--pre-state',required=True);p.add_argument('--sources',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    state=read(a.pre_state);given=state.pop('payload_sha256')
    if digest(state)!=given or state.get('schema')!='candidate.strategy193.predecision.v1':raise ValueError('invalid predecision state')
    b=state['binding']; ident=dependency_identity()
    if b['transport_manifest_sha256']!=ident['manifest_sha256'] or any(b[k]!=ident[k] for k in ('python','numpy','pandas','machine')):raise ValueError('predecision identity mismatch')
    if b['candidate_program_sha256']!=sha(HERE.parent/'strategy193_candidate/warmup193.py'):raise ValueError('candidate program mismatch')
    if b['source_sha256']!=sha(ROOT/'RESULTS/preopen-us-risk-research-20261110/replay193_november.py'):raise ValueError('reference code mismatch')
    _,sources,_=cli.source_files(pathlib.Path(a.sources),state['signal_date'])
    result=plan(a.market,state['account'],state,sources['companies_current'],True)
    with open(a.output,'x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,allow_nan=False,default=lambda x:x.item())
    print('decision_sha256='+sha(a.output))
if __name__=='__main__':main()
