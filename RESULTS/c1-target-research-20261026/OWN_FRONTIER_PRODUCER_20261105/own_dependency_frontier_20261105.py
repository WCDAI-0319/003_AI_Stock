"""One new causal prefix; stop before first owned source-incomplete action.

This is source-dependency diagnosis, not an admitted full real-share account.
Never repeats a STARTED prefix and never uses old-wallet holdings as its state.
"""
from pathlib import Path
import sys,json,hashlib,copy,traceback
from datetime import datetime,timezone
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';W=L/'own_dependency_frontier_20261105'
sys.path.insert(0,str(R/'CODE'))
import uncapped_study_20261027 as study
from real_share_bridge_20261027 import OwnAccountBridge
from real_share_no_subscription_20261104 import ResearchRuntime,bind_identity
from real_share_runtime_20261027 import base,digest,canonical
from real_share_event_adapter_20261027 import _source_refs
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pf=read(D/'OWN_ACCOUNT_SOURCE_PREFLIGHT_20261105.json');overlay=L/'rights_notice_increment/overlay_routine_source_priority_v1.json'
assert sha(overlay)==pf['summary']['overlay_sha256']
events={(e['code'],e['model_effective_date']):e for e in read(overlay)}
cash={(c['code'],c['model_effective_date']):c for c in pf['cash_components']}
allowed={(s['url'],s['sha256']) for s in pf['allowed_sources']}
case=dict(version='FIXED160_OPTION1_SOURCE_DEPENDENCY_PREFIX_V1',purpose='STOP_BEFORE_FIRST_OWNED_UNQUALIFIED_ACTION_NO_PERFORMANCE',overlay_sha256=sha(overlay),initial_cash='1000000',cutoff='2026-10-12',fee='0.0035',old_account_replay=False)
assert not W.exists(),'Existing STARTED/prefix retained; no repeat'
W.mkdir();save(W/'STARTED.json',dict(case=case,started=datetime.now(timezone.utc).isoformat(),no_automatic_retry=True))
task=D/'TASK.md';task.write_bytes(task.read_bytes()+b'\n\nOwn dependency diagnostic predeclared: one new causal prefix, fresh NT$1m, fixed160/option1/B/35bps, no old wallet initialized or replayed. Source-qualified pure cash only; detect all saved raw action flags across2040codes, capture own prior priced-close quantity. Zero owned exposure skips only that account event; seed334/deferred208 never assumed universally irrelevant. Stop atomically BEFORE first owned unknown/nonzero bonus/subscription/unbound event; preserve all prefix bytes/state without reporting comparative returns. No full strategy account admitted and no full-period run authorized by this diagnostic.\n')
try:
 b=study.prepare();panel=b['panel'];codes=tuple(map(str,panel['codes']));dates=tuple(map(str,panel['dates']));cfg=copy.deepcopy(b['row']['fingerprint']['settings']['cfg'])
 assert len(codes)==2040 and len(dates)==2380 and dates[-1]=='2026-10-12'
 ctrl,planner=study.decision_chain(b)
 identity=bind_identity(dict(strategy_id=case['version'],capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',signal_input_sha256=digest(b['ids']),raw_prices_sha256=sha(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz'),event_terms_sha256=digest(case),cutoff='2026-10-12',single_side_fee='0.0035'))
 runtime=ResearchRuntime('1000000',{},tuple(b['calendar']),identity)
 bridge=OwnAccountBridge(runtime,codes,cfg,planner,ctrl,marks=dict.fromkeys(codes),last_seen=dict.fromkeys(codes,''),last_date=None)
 rows=[];skips=[];processed=[];frontier=None
 for t,day in enumerate(dates):
  affected=np.flatnonzero(~np.isclose(panel['actions'][t],1.,rtol=1e-12,atol=0.));actions=[];blocked=[]
  for j in affected:
   code=codes[int(j)];key=(code,day);event_id='SOURCE_EVENT:'+code+':'+day;owned=bridge.eligibility.get((code,event_id))
   assert owned is not None or t==0
   quantity=base.number(owned.quantity) if owned else base.ZERO
   if quantity==0:
    skips.append(dict(code=code,event=day,own_quantity='0',account_specific_only=True,seed_key=key in events));continue
   e=events.get(key);gaps=[];component=cash.get(key)
   if not e:gaps.append('OWN_HELD_ACTION_OUTSIDE_SEED_REQUIRES_NECESSARY_NEW_SOURCE')
   elif not component or component['status']!='COMPILED_CASH_COMPONENT_ONLY':gaps.append(component.get('reason',component.get('status','NO_CASH_COMPONENT')) if component else 'NO_CASH_COMPONENT')
   if e:
    for field in ['stock_bonus_per_old_share','subscription_shares_per_old_share']:
     f=e['fields'].get(field,{})
     if f.get('status')!='KNOWN' or f.get('value')!='0':gaps.append(field+'='+str(f.get('value'))+' requires separate qualified action')
     else:
      try:_source_refs(e,field,'0',allowed)
      except ValueError as err:gaps.append(str(err))
   if gaps:
    blocked.append(dict(code=code,event=day,own_eligible_whole_shares=str(quantity),own_eligibility=owned._asdict(),source_gaps=gaps,seed_key=key in events));continue
   raw=component['terms'];terms=base.CashTerms(raw['event_id'],raw['code'],tuple(raw['ex_at']),tuple(raw['pay_at']),raw['per_share'],tuple(raw['evidence']))
   actions.append((terms,owned));processed.append(dict(code=code,event=day,own_eligible_whole_shares=str(quantity),cash_rate=terms.per_share,pay_at=terms.pay_at))
  if blocked:
   frontier=dict(stopped_before_day=day,last_completed_day=bridge.last_date,completed_prefix_rows=len(rows),blocked_events=blocked,phase='BEFORE_PREOPEN_NO_BLOCKED_EVENT_APPLIED',own_account_comparison_admitted=False);save(W/'SOURCE_FRONTIER.json',frontier);break
  result=bridge.step(day=day,signal_date=dates[t-1] if t else None,prior_weights=b['targets'][t-1] if t else np.zeros(len(codes)),raw_ohlc=np.stack([panel[k][t] for k in ['open','high','low','close']],axis=-1),volume_shares=panel['volume'][t],price_basis='RAW_UNADJUSTED',volume_unit='SHARES',actions=actions)
  row=dict(date=day,nav=result['nav'],bank_cash=str(bridge.runtime.book.bank_cash),trade_cash=str(bridge.runtime.book.trade_cash_total),cash_receivable=str(bridge.runtime.book.cash_claims_total),fills=result['fills'],orders=result['orders'],confirmed_preopen=result['confirmed_preopen'],reserved_preopen=result['reserved_preopen'],capacity=result['capacity'])
  rows.append(row)
  if t+1<len(dates):
   for j in np.flatnonzero(~np.isclose(panel['actions'][t+1],1.,rtol=1e-12,atol=0.)):
    code=codes[int(j)];event_id='SOURCE_EVENT:'+code+':'+dates[t+1]
    component=cash.get((code,dates[t+1]));refs=tuple(component['terms']['evidence']) if component and component['status']=='COMPILED_CASH_COMPONENT_ONLY' else ('SOURCE_DEPENDENCY_PROBE_ONLY_RAW_ACTION_FLAG:'+identity['raw_prices_sha256'],)
    bridge.capture_eligibility(event_id,code,(day,'CLOSE'),refs)
  with (W/'daily.jsonl').open('a',encoding='utf8') as f:f.write(canonical(row)+'\n')
  save(W/'current_state.partial.json',bridge.snapshot());(W/'current_state.partial.json').replace(W/'current_state.json')
  if t%25==0:print('OWN_SOURCE_PREFIX',len(rows),day,flush=True)
 assert frontier,'Full-period completion not an expected source diagnostic outcome'
 summary=dict(case=case,frontier=frontier,processed_cash_events=processed,zero_own_exposure_actions_skipped=skips,partial_new_prefix_only=True,full_strategy_accounts_completed=0,old_account_replays=0,benchmark_reruns=0,new_market_or_signal_data=0,identity=identity,producer_sha256=sha(Path(__file__)),prefix_sha256=sha(W/'daily.jsonl'),state_sha256=sha(W/'current_state.json'),scientific_complete=False)
 save(D/'OWN_DEPENDENCY_FRONTIER_20261105.json',summary);print(json.dumps(frontier,ensure_ascii=True),flush=True)
except Exception as err:
 save(W/'ERROR_NO_RETRY.json',dict(type=type(err).__name__,error=str(err),traceback=traceback.format_exc()));raise
