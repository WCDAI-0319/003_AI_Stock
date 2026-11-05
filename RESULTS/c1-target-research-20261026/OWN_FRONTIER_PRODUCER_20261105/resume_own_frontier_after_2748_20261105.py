from pathlib import Path
import sys,json,hashlib,copy,re
from datetime import datetime,timezone
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';P=L/'rights_notice_increment';D=R/'RESULTS/c1-target-research-20261026';W=L/'own_dependency_frontier_20261105'
sys.path.insert(0,str(R/'CODE'));sys.path.insert(0,str(L))
import uncapped_study_20261027 as study
from real_share_bridge_20261027 import OwnAccountBridge
from real_share_no_subscription_20261104 import ResearchRuntime,bind_identity
from real_share_runtime_20261027 import base,digest,canonical
from real_share_event_adapter_20261027 import compile_cash_component,_source_refs
from verify_own_prefix_20261105 import verify
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert not (W/'REPAIR_2748_STARTED.json').exists(),'No repeat of a started repair'
old=read(D/'OWN_DEPENDENCY_FRONTIER_20261105.json');original=read(W/'current_state.json');prefix=(W/'daily.jsonl').read_bytes();rows=[json.loads(x) for x in prefix.splitlines()]
assert sha(W/'daily.jsonl')==old['prefix_sha256'] and sha(W/'current_state.json')==old['state_sha256'] and len(rows)==111 and rows[-1]['date']=='2017-06-21'
prefix_proof=verify(rows,old['processed_cash_events']);assert prefix_proof['status'].startswith('PASS')
parent=P/'overlay_routine_source_priority_v1.json';es=read(parent);before=copy.deepcopy(es)
e=next(e for e in es if (e['code'],e['model_effective_date'])==('2748','2017-06-22'))
source=read(L/'2748_frontier_2017_primary_request_20261105.json');assert source['status']=='RETRIEVED' and sha(R/(source['cache_stem']+'.body'))==source['sha256']
hits=read(L/'2748_2017_annual_frontier_hits_20261105.json');page=next(h for h in hits['hits'] if h['page']==44);text=re.sub(r'\s','',page['text'])
assert all(x in text for x in ['106/05/31','105\u5e74\u5ea6\u76c8\u9918\u5206\u6d3e\u6848','106\u5e747\u670819\u65e5','2.5'])
assert e['fields']['real_ex_date']['value']=='2017-06-22' and e['fields']['cash_per_old_share']['value']=='2.5'
assert any(c['source_sha256']=='6525637074d31ecc87f986231d6a70b2e598e3d23f7a234d889afa988f914fd4' for c in e['evidence']['real_ex_date'])
claim=dict(value='2017-07-19',source_id=source['id'],source_url=source['url'],source_sha256=source['sha256'],locator='PDF p44 printed40;106/05/31 shareholder decision105FY distribution execution: cash2.5 distributed106/07/19; visually inspected. Join issuer historical PDF p1 FY105/cash2.5/ex106/06/22/meeting106/05/31, not year-only.',source_role='ISSUER_PRIMARY')
e['fields']['cash_payment_date']=dict(status='KNOWN',value=claim['value'],values=[claim['value']]);e['evidence']['cash_payment_date']=[claim]
e['payment_resolution']='ISSUER_EXPLICIT_ANNUAL_EXECUTION_AND_EXACT_HISTORICAL_EVENT_LINK';e['revision_chain_complete']=False;e['ready_for_real_share_ledger']=False
overlay=P/'overlay_own_frontier_2748_v1.json';save(overlay,es)
changed=[(x['code'],x['model_effective_date']) for x,y in zip(es,before) if x!=y];assert changed==[('2748','2017-06-22')]
assert all(day>rows[-1]['date'] for _,day in changed)
pf=read(D/'OWN_ACCOUNT_SOURCE_PREFLIGHT_20261105.json');allowed={(s['url'],s['sha256']) for s in pf['allowed_sources']};allowed.add((source['url'],source['sha256']))
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:sessions=tuple(z['dates'].astype(str))
c=compile_cash_component(e,seed_keys={(x['code'],x['model_effective_date']) for x in es},calendar=sessions,allowed_sources=allowed,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1')
replacement=dict(code=e['code'],model_effective_date=e['model_effective_date'],status='COMPILED_CASH_COMPONENT_ONLY',capture_at=c['capture_at'],terms=c['terms']._asdict(),amount_field=c['amount_field'],full_event_admitted=False)
components=[replacement if (x['code'],x['model_effective_date'])==('2748','2017-06-22') else x for x in pf['cash_components']]
assert sum(x['status']=='COMPILED_CASH_COMPONENT_ONLY' for x in components)==94
save(D/'OWN_FRONTIER_2748_SOURCE_20261105.json',dict(event=['2748','2017-06-22'],terms=replacement,source=source,source_overlay_sha256=sha(overlay),parent_overlay_sha256=sha(parent),exact_binding=claim['locator'],primary_render_sha256=sha(P/'2748_2017_annual_p044_20261105.png'),history_render_sha256=sha(P/'2748_dividend_p001_20261105.png'),source_admitted=True,revision_chain_or_first_publication_certified=False,third_party_tables_applied=False,global_cash_components=94,selected29_cash_components=13))
events={(e['code'],e['model_effective_date']):e for e in es};cash={(x['code'],x['model_effective_date']):x for x in components}
case=dict(old['case'],future_source_repair=dict(kind='ONLY_UNPROCESSED_2748_CASH_PAYMENT',overlay_sha256=sha(overlay),parent_overlay_sha256=sha(parent),preserved_prefix_sha256=old['prefix_sha256'],preserved_state_sha256=old['state_sha256'],processed_event_changes=0))
identity=dict(old['identity'],event_terms_sha256=digest(case))
b=study.prepare();panel=b['panel'];codes=tuple(map(str,panel['codes']));dates=tuple(map(str,panel['dates']));cfg=copy.deepcopy(b['row']['fingerprint']['settings']['cfg']);ctrl,planner=study.decision_chain(b)
runtime=ResearchRuntime('1000000',{},tuple(b['calendar']),identity);bridge=OwnAccountBridge(runtime,codes,cfg,planner,ctrl,marks=dict.fromkeys(codes),last_seen=dict.fromkeys(codes,''),last_date=None)
assert digest(original['payload'])==original['sha256'];assert original['payload']['book']['payload']['identity']==old['identity']
capsule=copy.deepcopy(original);capsule['payload']['book']['payload']['identity']=identity;capsule['payload']['book']['sha256']=digest(capsule['payload']['book']['payload']);capsule['sha256']=digest(capsule['payload'])
assert capsule['payload']['state']==original['payload']['state'] and capsule['payload']['book']['payload']['book_state']==original['payload']['book']['payload']['book_state']
bridge.restore(capsule);assert bridge.t==111 and bridge.last_date=='2017-06-21';start=bridge.t
save(W/'PRE_2748_REPAIR_STATE.json',original);save(W/'REPAIR_2748_STARTED.json',dict(case=case,identity=identity,at_utc=datetime.now(timezone.utc).isoformat(),preserved_prefix_rows=start,prefix_proof=prefix_proof,no_automatic_retry=True));save(W/'REBOUND_2748_STATE.json',capsule)
processed=copy.deepcopy(old['processed_cash_events']);skips=copy.deepcopy(old['zero_own_exposure_actions_skipped']);frontier=None
# Reuse the exact already executed diagnostic loop body, changing only its start
# index and the separate immutable output name. No old session is simulated.
source_code=(L/'own_dependency_frontier_20261105.py').read_text(encoding='utf8')
loop=source_code.split(' for t,day in enumerate(dates):\n',1)[1].split(" assert frontier,",1)[0]
loop='for t in range(start,len(dates)):\n day=dates[t]\n'+''.join(line[1:]+'\n' for line in loop.splitlines())
loop=loop.replace("W/'SOURCE_FRONTIER.json'","W/'SOURCE_FRONTIER_AFTER_2748.json'")
exec(compile(loop,'<saved-source-dependency-loop-unprocessed-tail>','exec'),globals())
assert frontier and (W/'daily.jsonl').read_bytes().startswith(prefix)
proof=verify(rows,processed);save(D/'OWN_PREFIX_ACCOUNTING_AFTER_2748_20261105.json',proof)
summary=dict(case=case,frontier=frontier,processed_cash_events=processed,zero_own_exposure_actions_skipped=skips,partial_new_prefix_only=True,full_strategy_accounts_completed=0,old_account_replays=0,benchmark_reruns=0,new_market_or_signal_data=0,identity=identity,producer_sha256=sha(Path(__file__)),prefix_sha256=sha(W/'daily.jsonl'),state_sha256=sha(W/'current_state.json'),scientific_complete=False,preserved_prior_rows=start,resumed_new_rows=len(rows)-start,prior_rows_replayed=0,source_overlay_path=str(overlay.relative_to(R)),accounting=proof)
save(D/'OWN_DEPENDENCY_FRONTIER_AFTER_2748_20261105.json',summary)
print(json.dumps(dict(frontier=frontier,preserved_rows=start,new_rows=len(rows)-start,accounting=proof),ensure_ascii=True))
