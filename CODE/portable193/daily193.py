#!/usr/bin/env python3
"""Candidate 193 daily continuation; no Library, brokerage or network writes."""
import argparse,copy,hashlib,inspect,json,pathlib,sys,tempfile
import numpy as np
import planner193 as planner
from transaction193 import transact
from final193 import final_state
from read_final193 import summarize
from strategy160 import runtime
import daily_paper_cli as cli
import daily_settlement
from fubon_cost_netting_replay import research_engine, replace_once

def read(path):return json.loads(pathlib.Path(path).read_bytes())
def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def clean(obj):return json.loads(json.dumps(obj,ensure_ascii=False,allow_nan=False,default=lambda x:x.item()))
def write(path,obj):path.write_text(json.dumps(clean(obj),ensure_ascii=False,sort_keys=True,separators=(',',':')),encoding='utf-8')
def check_checkpoint(folder):
    folder=pathlib.Path(folder);m=read(folder/'checkpoint193.json')
    if m['schema']!='strategy193.checkpoint.v1':raise ValueError('checkpoint schema')
    bootstrap=m.get('bootstrap',{})
    if bootstrap.get('classification')!='RETROSPECTIVE_MODEL_MIGRATION' or bootstrap.get('evidence_zip_sha256')!='abbafd8735866f54e145267bc27f9427a9364dc727cbef9c37dcb23a433d5e13':raise ValueError('missing retrospective bootstrap provenance')
    required={'account.json','decision.json','next_state.json','market.npz'}
    if set(m['files'])!=required:raise ValueError('checkpoint inventory')
    for name,wanted in m['files'].items():
        if sha(folder/name)!=wanted:raise ValueError('checkpoint hash mismatch: '+name)
    if 'settlement_sha256' in m and sha(folder/'settlement.json')!=m['settlement_sha256']:raise ValueError('settlement hash mismatch')
    account=read(folder/'account.json');decision=read(folder/'decision.json');state=read(folder/'next_state.json')
    if decision.get('schema')!='strategy193.decision.v1' or state.get('schema')!='strategy193.controller.v1' or state.get('stage')!='POST_DECISION':raise ValueError('invalid decision or controller schema')
    if (decision['account_sha256']!=planner.digest(account) or decision['state_sha256']!=planner.digest(state) or
        state['last_signal_date']!=account['signal_date'] or state['last_order_date']!=account['order_date'] or
        decision['plan']['date']!=account['order_date'] or decision['plan']['signal']!=account['signal_date']):
        raise ValueError('checkpoint account/decision/controller binding mismatch')
    return m,account,decision,state

def settle_fubon(account,orders,bars,day,calendar,actions):
    simulate,tax,commission,reserve=research_engine(True);fee=.001425
    source=inspect.getsource(daily_settlement.settle_session)
    source=replace_once(source,"float(o['quantity']) * float(o['limit_price']) * 1.0035","reserve(o, fee)")
    source=replace_once(source,"trade_date, .0035, 'OHLC'","trade_date, fee, 'OHLC'")
    scope=dict(daily_settlement.__dict__,execute_batch=simulate.__globals__['execute_batch'],reserve=reserve,fee=fee)
    exec(source,scope)
    result=scope['settle_session'](account,orders,bars,day,calendar,actions)
    for fill in result['fills']:
        if not np.isclose(fill['fee'],commission(fill,fill['notional'],fee)+fill['notional']*tax(fill['code'],fill['side'])):raise ValueError('fee mismatch')
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--checkpoint',required=True,type=pathlib.Path);p.add_argument('--sources',required=True,type=pathlib.Path);p.add_argument('--output-root',required=True,type=pathlib.Path);args=p.parse_args()
    if not __debug__:raise ValueError('optimized Python is not permitted')
    terminal_decision=read(args.checkpoint/'decision.json')
    if terminal_decision.get('schema')=='strategy193.final.v1':
        print(json.dumps(summarize(args.checkpoint),ensure_ascii=False))
        return
    checkpoint,account,prior,state=check_checkpoint(args.checkpoint);day=account['order_date']
    if day>'2026-11-30':raise ValueError('outside observation period')
    manifest,sources,identities=cli.source_files(args.sources,day)
    baseline=checkpoint['source_baseline']
    if baseline['revenue_sha256']!=identities['revenue_previous']['body_sha256'] or baseline['companies_sha256']!=identities['companies_previous']['body_sha256']:raise ValueError('prior sources differ from checkpoint baseline')
    request={'checkpoint_sha256':sha(args.checkpoint/'checkpoint193.json'),'sources_sha256':sha(args.sources),'source_identities':identities}
    def compute(out):
        market=out/'market.npz';cli.prepare_market(args.checkpoint,account,manifest,sources,market)
        trading,calendar,trade_actions,next_actions=cli.validate_sources(args.checkpoint,account,market,manifest,sources)
        old=runtime.read_market(args.checkpoint/'market.npz');panel=runtime.read_market(market);n=len(panel['dates'])
        if runtime.panel_hash(old)!=state['market_prefix_sha256'] or runtime.panel_hash(panel,n-1)!=state['market_prefix_sha256']:raise ValueError('historical market prefix changed')
        if state['last_order_date']!=day or state['last_signal_date']!=account['signal_date']:raise ValueError('stale state')
        if state['identity']!=planner.dependency_identity():raise ValueError('source/environment changed')
        codes=panel['codes'].astype(str).tolist();orders=prior['plan']['tickets'];required=set(account['positions'])|{x['code'] for x in orders};bars={}
        for code in required:
            if code not in codes:raise ValueError('holding missing from market')
            i=codes.index(code);bars[code]={k:float(panel[k][-1,i]) for k in ('open','high','low','close','volume')};bars[code]['reference']=float(panel['close'][-2,i])
        settlement=settle_fubon(account,orders,bars,day,calendar,trade_actions)
        if day=='2026-11-30':
            next_account,decision,next_state=final_state(account,settlement,state,runtime.panel_hash(panel))
            next_account.update(calendar=list(calendar),trading_calendar=list(trading),actions_today=[])
            decision.update(account_sha256=planner.digest(next_account),state_sha256=planner.digest(next_state))
        else:
            next_day=trading[trading.index(day)+1];next_account=copy.deepcopy(account)
            next_account.update(signal_date=day,order_date=next_day,positions=settlement['positions'],bank_cash=settlement['bank_cash'],trade_obligations=settlement['trade_obligations'],calendar=list(calendar),trading_calendar=list(trading),actions_today=list(next_actions))
            result=planner.plan(market,next_account,state,sources['companies_current']);next_state=result['post_state'];decision={'schema':'strategy193.decision.v1','plan':result['plan'],'account_sha256':planner.digest(next_account),'state_sha256':planner.digest(next_state)}
        for name,obj in [('account.json',next_account),('decision.json',decision),('next_state.json',next_state),('settlement.json',settlement)]:write(out/name,obj)
        files={name:sha(out/name) for name in ('account.json','decision.json','next_state.json','market.npz')}
        write(out/'checkpoint193.json',{'schema':'strategy193.checkpoint.v1','files':files,'bootstrap':checkpoint['bootstrap'],'runtime':checkpoint['runtime'],'source_baseline':{'revenue_sha256':identities['revenue_current']['body_sha256'],'companies_sha256':identities['companies_current']['body_sha256']},'source_identities':identities,'settlement_sha256':sha(out/'settlement.json')})
    status=transact(args.output_root,day,request,compute)
    print(json.dumps({'status':status,'trade_date':day},ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError,ArithmeticError,TypeError) as e:
        print('ERROR: '+str(e),file=sys.stderr);sys.exit(2)
