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
case=dict(old['case'],source_scenario='SECONDARY_PUBLIC_TABLE_TOOL_EXTRACT_ASSUMPTION_V1',future_source_repair=dict(label=label,overlay_sha256=sha(overlay),parent_overlay_sha256=sha(prior_overlay),preserved_prefix_sha256=sha(W/'daily.jsonl'),preserved_state_sha256=sha(W/'current_state.json'),processed_event_changes=0,changed_keys=changed))
identity=dict(old['identity'],event_terms_sha256=digest(case));b=study.prepare();panel=b['panel'];codes=tuple(map(str,panel['codes']));dates=tuple(map(str,panel['dates']));cfg=copy.deepcopy(b['row']['fingerprint']['settings']['cfg']);ctrl,planner=study.decision_chain(b)
runtime=ResearchRuntime('1000000',{},tuple(b['calendar']),identity);bridge=OwnAccountBridge(runtime,codes,cfg,planner,ctrl,marks=dict.fromkeys(codes),last_seen=dict.fromkeys(codes,''),last_date=None)
assert digest(original['payload'])==original['sha256'];assert original['payload']['book']['payload']['identity']==old['identity'];capsule=copy.deepcopy(original);capsule['payload']['book']['payload']['identity']=identity;capsule['payload']['book']['sha256']=digest(capsule['payload']['book']['payload']);capsule['sha256']=digest(capsule['payload'])
assert capsule['payload']['state']==original['payload']['state'] and capsule['payload']['book']['payload']['book_state']==original['payload']['book']['payload']['book_state'];bridge.restore(capsule);start=bridge.t;assert start==len(rows)
save(W/(label+'_PRIOR_STATE.json'),original);save(W/(label+'_STARTED.json'),dict(at_utc=datetime.now(timezone.utc).isoformat(),case=case,identity=identity,start=start,no_automatic_retry=True));save(W/(label+'_REBOUND_STATE.json'),capsule)
processed=copy.deepcopy(old['processed_cash_events']);skips=copy.deepcopy(old['zero_own_exposure_actions_skipped']);frontier=None
try:
 source_code=(L/'own_dependency_frontier_20261105.py').read_text(encoding='utf8');loop=source_code.split(' for t,day in enumerate(dates):\n',1)[1].split(' assert frontier,',1)[0]
 loop='for t in range(start,len(dates)):\n day=dates[t]\n'+''.join(line[1:]+'\n' for line in loop.splitlines());loop=loop.replace("W/'SOURCE_FRONTIER.json'","W/(label+'_FRONTIER.json')")
 # An owned-event-only input must not let a zero-owned raw-action code trade.
 # Check before any row/state is persisted; a mismatch is a concrete repair,
 # not permission to continue with a missing corporate-action guard.
 loop=loop.replace(" row=dict(date=day", " assert not any(o['code'] in {codes[int(j)] for j in affected} and o.get('status')!='STALE_ACTION' for o in result['orders']), 'ZERO_OWNED_RAW_ACTION_ORDER_GUARD_REQUIRES_REPAIR'\n row=dict(date=day")
 exec(compile(loop,'<saved-causal-loop-unprocessed-approved-secondary-tail>','exec'),globals())
 assert (W/'daily.jsonl').read_bytes().startswith(prefix)
 proof=verify(rows,processed);save(D/(label+'_ACCOUNTING_20261105.json'),proof)
 summary=dict(case=case,frontier=frontier,processed_cash_events=processed,zero_own_exposure_actions_skipped=skips,partial_new_prefix_only=frontier is not None,full_strategy_accounts_completed=int(frontier is None),old_account_replays=0,benchmark_reruns=0,new_market_or_signal_data=0,identity=identity,producer_sha256=sha(Path(__file__)),prefix_sha256=sha(W/'daily.jsonl'),state_sha256=sha(W/'current_state.json'),scientific_complete=frontier is None,preserved_prior_rows=start,resumed_new_rows=len(rows)-start,prior_rows_replayed=0,source_overlay_path=str(overlay.relative_to(R)).replace('\\','/'),accounting=proof)
 save(D/(label+'_FRONTIER_20261105.json'),summary);print(json.dumps(dict(frontier=frontier,new_rows=len(rows)-start,rows=len(rows),accounting=proof),ensure_ascii=True),flush=True)
except Exception as exc:
 save(W/(label+'_ERROR_NO_RETRY.json'),dict(type=type(exc).__name__,error=str(exc),traceback=traceback.format_exc(),last_persisted_day=rows[-1]['date'],start=start));raise
