"""Resume saved own causal account with approved future-only source repairs."""
from pathlib import Path
import sys,json,hashlib,copy,traceback
from datetime import datetime,timezone
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';P=L/'rights_notice_increment';D=R/'RESULTS/c1-target-research-20261026';W=L/'own_dependency_frontier_20261105'
sys.path.insert(0,str(R/'CODE'));sys.path.insert(0,str(L))
import uncapped_study_20261027 as study
from real_share_bridge_20261027 import OwnAccountBridge
from real_share_no_subscription_20261104 import ResearchRuntime
from real_share_runtime_20261027 import base,digest,canonical
from real_share_event_adapter_20261027 import _source_refs
from verify_own_prefix_20261105 import verify
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
label=sys.argv[1] if len(sys.argv)>1 else 'secondary1';pfpath=Path(sys.argv[2]) if len(sys.argv)>2 else D/'APPROVED_SECONDARY_PAYMENT_PREFLIGHT_20261105.json';overlay=Path(sys.argv[3]) if len(sys.argv)>3 else P/'overlay_approved_secondary_frontier_v1.json';oldpath=Path(sys.argv[4]) if len(sys.argv)>4 else D/'OWN_DEPENDENCY_FRONTIER_AFTER_2748_20261105.json'
assert not (W/(label+'_STARTED.json')).exists(),'Started continuation is never automatically repeated'
old=read(oldpath);original=read(W/'current_state.json');prefix=(W/'daily.jsonl').read_bytes();rows=[json.loads(x) for x in prefix.splitlines()];assert sha(W/'daily.jsonl')==old['prefix_sha256'] and sha(W/'current_state.json')==old['state_sha256']
es=read(overlay);pf=read(pfpath);assert sha(overlay)==pf['summary']['overlay_sha256'];events={(e['code'],e['model_effective_date']):e for e in es};cash={(c['code'],c['model_effective_date']):c for c in pf['cash_components']};allowed={(s['url'],s['sha256']) for s in pf['allowed_sources']}
prior_overlay=R/old['source_overlay_path'];prior_events={(e['code'],e['model_effective_date']):e for e in read(prior_overlay)}
changed=[k for k,e in events.items() if prior_events.get(k)!=e];assert all(k[1]>rows[-1]['date'] for k in changed),changed
case=dict(old['case'],purpose='FULL_FIXED160_REAL_SHARE_COMPARISON_AUTHORIZED_WITH_CAUSAL_SOURCE_BOUNDARIES',bridge_raw_action_guard_repair=dict(previous_code_identity=original['payload']['code_identity'],new_bridge_sha256=sha(R/'CODE/real_share_bridge_20261027.py'),preserved_saved150_rows_guard_violations=0),source_scenario='SECONDARY_PUBLIC_TABLE_TOOL_EXTRACT_ASSUMPTION_V1',future_source_repair=dict(label=label,overlay_sha256=sha(overlay),parent_overlay_sha256=sha(prior_overlay),preserved_prefix_sha256=sha(W/'daily.jsonl'),preserved_state_sha256=sha(W/'current_state.json'),processed_event_changes=0,changed_keys=changed))
identity=dict(old['identity'],event_terms_sha256=digest(case));b=study.prepare();panel=b['panel'];codes=tuple(map(str,panel['codes']));dates=tuple(map(str,panel['dates']));cfg=copy.deepcopy(b['row']['fingerprint']['settings']['cfg']);ctrl,planner=study.decision_chain(b)
runtime=ResearchRuntime('1000000',{},tuple(b['calendar']),identity);bridge=OwnAccountBridge(runtime,codes,cfg,planner,ctrl,marks=dict.fromkeys(codes),last_seen=dict.fromkeys(codes,''),last_date=None)
assert digest(original['payload'])==original['sha256'];assert original['payload']['book']['payload']['identity']==old['identity'];capsule=copy.deepcopy(original);capsule['payload']['book']['payload']['identity']=identity;capsule['payload']['book']['sha256']=digest(capsule['payload']['book']['payload']);capsule['sha256']=digest(capsule['payload'])
code_changes=[k for k,v in bridge.code_identity.items() if original['payload']['code_identity'].get(k)!=v];assert code_changes in ([],['real_share_bridge_20261027.py']);capsule['payload']['code_identity']=copy.deepcopy(bridge.code_identity);assert original['payload']['decision_binding']['signature']==bridge._decision_binding['signature'];binding_changes=[k for k,v in bridge._decision_binding['sources'].items() if original['payload']['decision_binding']['sources'].get(k)!=v];assert binding_changes in ([],['CODE/real_share_bridge_20261027.py']);capsule['payload']['decision_binding']=copy.deepcopy(bridge._decision_binding);capsule['sha256']=digest(capsule['payload'])
assert capsule['payload']['state']==original['payload']['state'] and capsule['payload']['book']['payload']['book_state']==original['payload']['book']['payload']['book_state'];bridge.restore(capsule);start=bridge.t;assert start==len(rows)
save(W/(label+'_PRIOR_STATE.json'),original);save(W/(label+'_STARTED.json'),dict(at_utc=datetime.now(timezone.utc).isoformat(),case=case,identity=identity,start=start,no_automatic_retry=True));save(W/(label+'_REBOUND_STATE.json'),capsule)
processed=copy.deepcopy(old['processed_cash_events']);skips=copy.deepcopy(old['zero_own_exposure_actions_skipped']);frontier=None
from real_share_no_subscription_adapter_20261104 import compile_declined_subscription_component
from real_share_no_subscription_20261104 import POLICY
from decimal import Decimal,ROUND_FLOOR
declined=copy.deepcopy(old.get('processed_declined_subscriptions',[]))
try:
 for t in range(start,len(dates)):
  day=dates[t];affected=np.flatnonzero(~np.isclose(panel['actions'][t],1.,rtol=1e-12,atol=0.));actions=[];blocked=[];day_cash=[];day_declined=[]
  for j in affected:
   code=codes[int(j)];key=(code,day);event_id='SOURCE_EVENT:'+code+':'+day;owned=bridge.eligibility.get((code,event_id));assert owned is not None
   quantity=base.number(owned.quantity)
   if quantity==0:skips.append(dict(code=code,event=day,own_quantity='0',account_specific_only=True,seed_key=key in events));continue
   e=events.get(key);component=cash.get(key);gaps=[];event_actions=[]
   if e is None:gaps.append('OWN_HELD_ACTION_OUTSIDE_SEED_REQUIRES_NECESSARY_NEW_SOURCE')
   else:
    try:
     if e['fields']['real_ex_date']['value']!=day:raise ValueError('exact event mapping required')
     _source_refs(e,'real_ex_date',day,allowed)
     if component and component['status']=='EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED':_source_refs(e,'cash_per_old_share','0',allowed)
     elif component and component['status']=='COMPILED_CASH_COMPONENT_ONLY':
      raw=component['terms'];terms=base.CashTerms(raw['event_id'],raw['code'],tuple(raw['ex_at']),tuple(raw['pay_at']),raw['per_share'],tuple(raw['evidence']));event_actions.append((terms,owned));day_cash.append(dict(code=code,event=day,own_eligible_whole_shares=str(quantity),cash_rate=terms.per_share,pay_at=terms.pay_at))
     else:raise ValueError(component.get('reason',component.get('status','NO_CASH_COMPONENT')) if component else 'NO_CASH_COMPONENT')
    except ValueError as exc:gaps.append(str(exc))
    bonus=e['fields'].get('stock_bonus_per_old_share',{})
    try:
     if bonus.get('status')!='KNOWN' or bonus.get('value')!='0':raise ValueError('NONZERO_OR_UNKNOWN_FREE_BONUS_REQUIRES_SEPARATE_TERMS')
     _source_refs(e,'stock_bonus_per_old_share','0',allowed)
    except ValueError as exc:gaps.append(str(exc))
    sub=e['fields'].get('subscription_shares_per_old_share',{})
    try:
     if sub.get('status')!='KNOWN':raise ValueError('UNKNOWN_PAID_SUBSCRIPTION_COMPOSITION')
     if sub['value']=='0':_source_refs(e,'subscription_shares_per_old_share','0',allowed)
     else:
      compiled=compile_declined_subscription_component(e,seed_keys=set(events),calendar=dates,allowed_sources=allowed,cutoff='2026-10-12',policy=POLICY);event_actions.append((compiled['terms'],owned));day_declined.append(dict(code=code,event=day,own_eligible_whole_shares=str(quantity),source_ratio=compiled['terms'].new_per_old,source_evidence=compiled['terms'].evidence,policy=POLICY,expected_payment='0',expected_new_shares='0'))
    except ValueError as exc:gaps.append(str(exc))
   if gaps:blocked.append(dict(code=code,event=day,own_eligible_whole_shares=str(quantity),own_eligibility=owned._asdict(),source_gaps=gaps,seed_key=key in events))
   else:actions.extend(event_actions)
  if blocked:
   frontier=dict(stopped_before_day=day,last_completed_day=bridge.last_date,completed_prefix_rows=len(rows),blocked_events=blocked,phase='BEFORE_PREOPEN_NO_BLOCKED_EVENT_APPLIED',own_account_comparison_admitted=False);save(W/(label+'_FRONTIER.json'),frontier);break
  result=bridge.step(day=day,signal_date=dates[t-1],prior_weights=b['targets'][t-1],raw_ohlc=np.stack([panel[k][t] for k in ['open','high','low','close']],axis=-1),volume_shares=panel['volume'][t],price_basis='RAW_UNADJUSTED',volume_unit='SHARES',actions=actions,raw_action_codes=tuple(codes[int(j)] for j in affected))
  assert not any(o['code'] in {codes[int(j)] for j in affected} and o.get('status')!='STALE_ACTION' for o in result['orders']),'ZERO_OWNED_RAW_ACTION_ORDER_GUARD_REQUIRES_REPAIR'
  row=dict(date=day,nav=result['nav'],bank_cash=str(bridge.runtime.book.bank_cash),trade_cash=str(bridge.runtime.book.trade_cash_total),cash_receivable=str(bridge.runtime.book.cash_claims_total),fills=result['fills'],orders=result['orders'],confirmed_preopen=result['confirmed_preopen'],reserved_preopen=result['reserved_preopen'],capacity=result['capacity'])
  processed.extend(day_cash);declined.extend(day_declined);rows.append(row)
  if t+1<len(dates):
   for j in np.flatnonzero(~np.isclose(panel['actions'][t+1],1.,rtol=1e-12,atol=0.)):
    code=codes[int(j)];event_id='SOURCE_EVENT:'+code+':'+dates[t+1];component=cash.get((code,dates[t+1]));refs=tuple(component['terms']['evidence']) if component and component['status']=='COMPILED_CASH_COMPONENT_ONLY' else ('SOURCE_DEPENDENCY_PROBE_ONLY_RAW_ACTION_FLAG:'+identity['raw_prices_sha256'],);bridge.capture_eligibility(event_id,code,(day,'CLOSE'),refs)
  with (W/'daily.jsonl').open('a',encoding='utf8') as f:f.write(canonical(row)+'\n')
  save(W/'current_state.partial.json',bridge.snapshot());(W/'current_state.partial.json').replace(W/'current_state.json')
  if t%25==0:print('OWN_SOURCE_CONTINUATION',len(rows),day,flush=True)
 assert (W/'daily.jsonl').read_bytes().startswith(prefix)
 proof=verify(rows,processed);actual=bridge.runtime.subscription_declines;assert len(actual)==len(declined)
 for expected in declined:
  actual_row=next(r for r in actual if r.terms.code==expected['code'] and r.terms.ex_at[0]==expected['event']);q=Decimal(expected['own_eligible_whole_shares']);ratio=Decimal(expected['source_ratio']);whole=(q*ratio).to_integral_value(rounding=ROUND_FLOOR)
  assert actual_row.eligible_quantity==q and actual_row.entitlement_quantity==q*ratio and actual_row.whole_quantity==whole and actual_row.fraction_quantity==q*ratio-whole
  assert all(getattr(actual_row,k)==0 for k in ['payment','reserved_cash','new_shares','certificate_quantity','right_value']);assert actual_row.decision=='IRREVERSIBLY_DECLINED'
 proof['declined_subscriptions_independently_verified']=len(declined);save(D/(label+'_ACCOUNTING_20261105.json'),proof)
 summary=dict(case=case,frontier=frontier,processed_cash_events=processed,processed_declined_subscriptions=declined,zero_own_exposure_actions_skipped=skips,partial_new_prefix_only=frontier is not None,full_strategy_accounts_completed=int(frontier is None),old_account_replays=0,benchmark_reruns=0,new_market_or_signal_data=0,identity=identity,producer_sha256=sha(Path(__file__)),prefix_sha256=sha(W/'daily.jsonl'),state_sha256=sha(W/'current_state.json'),scientific_complete=frontier is None,preserved_prior_rows=start,resumed_new_rows=len(rows)-start,prior_rows_replayed=0,source_overlay_path=str(overlay.resolve().relative_to(R)).replace('\\','/'),accounting=proof)
 save(D/(label+'_FRONTIER_20261105.json'),summary);print(json.dumps(dict(frontier=frontier,new_rows=len(rows)-start,rows=len(rows),accounting=proof),ensure_ascii=True),flush=True)
except Exception as exc:
 save(W/(label+'_ERROR_NO_RETRY.json'),dict(type=type(exc).__name__,error=str(exc),traceback=traceback.format_exc(),last_persisted_day=rows[-1]['date'],start=start));raise
