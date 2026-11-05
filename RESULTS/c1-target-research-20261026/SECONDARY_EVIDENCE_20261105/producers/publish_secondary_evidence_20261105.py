from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal
import json,csv,hashlib,gzip,sys,subprocess,collections
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';W=L/'own_dependency_frontier_20261105';P=L/'rights_notice_increment';C=L/'approved_secondary_payment_v1';E=D/'SECONDARY_EVIDENCE_20261105';E.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
 assert not p.exists(),str(p)
 p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def copy(src,dst):
 assert not dst.exists(),str(dst)
 dst.write_bytes(src.read_bytes());assert sha(src)==sha(dst)
def rel(p):return str(p.relative_to(R)).replace('\\','/')
sys.path.insert(0,str(L));sys.path.insert(0,str(R/'CODE'))
from verify_own_prefix_20261105 import verify
from real_share_event_adapter_20261027 import compile_cash_component
import numpy as np
front=read(D/'secondary6_FRONTIER_20261105.json');rows=[json.loads(x) for x in (W/'daily.jsonl').read_text(encoding='utf8').splitlines()];assert len(rows)==403 and rows[-1]['date']=='2018-08-23';assert sha(W/'daily.jsonl')==front['prefix_sha256'] and sha(W/'current_state.json')==front['state_sha256']
proof=verify(rows,front['processed_cash_events']);assert proof['rows']==403 and proof['fills']==1043
assert front['accounting']['declined_subscriptions_independently_verified']==1
proof.update(prefix_sha256=sha(W/'daily.jsonl'),state_sha256=sha(W/'current_state.json'),declined_subscription_verification_reused_from_saved_stage=front['accounting']['declined_subscriptions_independently_verified'],no_engine_or_planner_execution=True)
save(D/'SECONDARY_FINAL_ACCOUNTING_20261105.json',proof)
oldraw=gzip.decompress((D/'own_dependency_prefix_20261105/daily.jsonl.gz').read_bytes()) if (D/'own_dependency_prefix_20261105/daily.jsonl.gz').exists() else None
if oldraw is None:
 candidates=list(D.glob('**/*daily*.gz'));candidates=[p for p in candidates if len(gzip.decompress(p.read_bytes()).splitlines())==136];assert len(candidates)==1,candidates;oldraw=gzip.decompress(candidates[0].read_bytes())
assert len(oldraw.splitlines())==136 and (W/'daily.jsonl').read_bytes().startswith(oldraw)
for src in [W/'daily.jsonl',P/'secondary2027delivery_overlay.json']:
 target=E/(src.name+'.gz');assert not target.exists();target.write_bytes(gzip.compress(src.read_bytes(),mtime=0));assert gzip.decompress(target.read_bytes())==src.read_bytes()
events=read(P/'secondary2027delivery_overlay.json');parent=read(P/'overlay_recovered_primary_payments_v1.json');assert len(events)==335 and len(parent)==334
keys=lambda es:{(e['code'],e['model_effective_date']) for e in es}
assert keys(events)-keys(parent)=={('2030','2018-07-20')} and keys(parent)<=keys(events)
pf=read(D/'secondary2027delivery_PREFLIGHT.json');allowed={(s['url'],s['sha256']) for s in pf['allowed_sources']};components={}
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:calendar=tuple(z['dates'].astype(str))
for e in events:
 k=(e['code'],e['model_effective_date']);a=e['fields'].get('cash_total_per_old_share',{})
 if a.get('status') not in ['KNOWN','CONFLICT']:a=e['fields'].get('cash_per_old_share',{})
 if a.get('status')=='KNOWN' and a.get('value')=='0':status='EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED';item=dict(code=k[0],model_effective_date=k[1],status=status)
 else:
  try:
   v=compile_cash_component(e,seed_keys=keys(events),calendar=calendar,allowed_sources=allowed,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1');item=dict(code=k[0],model_effective_date=k[1],status='COMPILED_CASH_COMPONENT_ONLY',capture_at=v['capture_at'],terms=v['terms']._asdict(),amount_field=v['amount_field'],full_event_admitted=False)
  except ValueError as err:item=dict(code=k[0],model_effective_date=k[1],status='CASH_COMPONENT_NOT_COMPILED',reason=str(err))
 components[k]=item
assert json.loads(json.dumps(list(components.values())))==pf['cash_components']
counts=dict(collections.Counter(x['status'] for x in components.values()));assert counts=={'COMPILED_CASH_COMPONENT_ONLY':110,'EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED':16,'CASH_COMPONENT_NOT_COMPILED':209}
matrix=list(csv.DictReader((D/'RECOVERED_PRIMARY_STATUS_29_20261105.csv').open(encoding='utf-8-sig')));assert len(matrix)==29
for r in matrix:
 k=(r['code'],r['event']);e=next(x for x in events if (x['code'],x['model_effective_date'])==k);component=components[k];r['cash_component_status']=component['status'];r['saved_fullbody_payment']=e['fields']['cash_payment_date'].get('value') or 'UNKNOWN_OR_DISCOVERY_ONLY';r['cash_gap']=component.get('reason','');r['payment_source_role']=';'.join(sorted({v.get('source_role','PRIMARY_OR_PRIOR_QUALIFIED') for v in e['evidence'].get('cash_payment_date',[])}));r['full_event_admitted']='False';r['new_wallet_eligible']='False'
selected=sum(x['cash_component_status']=='COMPILED_CASH_COMPONENT_ONLY' for x in matrix);assert selected==26
mp=D/'SECONDARY_STATUS_29_20261105.csv';assert not mp.exists()
with mp.open('w',encoding='utf-8',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(matrix[0]));writer.writeheader();writer.writerows(matrix)
producer_names=['secondary_payment_sources_20261105.py','integrate_secondary_frontier_20261105.py','integrate_secondary_six_rows_20261105.py','apply_secondary_payment_increment_20261105.py','add_necessary_primary_event_20261105.py','resume_secondary_account_20261105.py','resume_secondary_account_components_v2_20261105.py','resume_secondary_account_guarded_v3_20261105.py','resume_secondary_account_guarded_v4_20261105.py','recover_saved_account_metadata_20261105.py','verify_own_prefix_20261105.py','record_own2018_native_deviation_20261105.py','integrate_raw_guard_review_20261105.py','integrate_bonus_delivery_and_final_20261105.py','integrate_bonus_delivery_v2_20261105.py','publish_secondary_evidence_20261105.py']
(E/'producers').mkdir(exist_ok=True)
for name in producer_names:copy(L/name,E/'producers'/name)
native=[]
for name in ['approved-secondary-payment-table-discovery-20261105','raw-action-zero-owned-guard-review-20261105','own2018-next-payment-table-directions-20261105','free-bonus-2027-owned-primary-direction-20261105']:
 v=read(L/(name+'_integration.json'));native.append(v)
 for suffix in ['packet','call','receipt','integration']+(['actual_call'] if name.startswith('own2018-') else []):copy(L/(name+'_'+suffix+'.json'),E/(name+'_'+suffix+'.json'))
assert sum(bool(x.get('completion_verified')) for x in native)==3 and sum(x.get('guard_error')=='NATIVE_CALL_INTENT_MISMATCH' for x in native)==1
for name in ['bridge_raw_action_RED.log','bridge_raw_action_GREEN.log','real_share_affected_suite_GREEN.log']:copy(C/name,E/name)
assert 'Ran 105 tests' in (E/'real_share_affected_suite_GREEN.log').read_text(encoding='utf8') and (E/'real_share_affected_suite_GREEN.log').read_text(encoding='utf8').rstrip().endswith('OK')
state=read(W/'current_state.json');assert state['payload']['code_identity']['real_share_bridge_20261027.py']==sha(R/'CODE/real_share_bridge_20261027.py')
for p in W.glob('secondary*_STARTED.json'):copy(p,E/p.name)
for p in W.glob('secondary*_ERROR_NO_RETRY.json'):copy(p,E/p.name)
copy(L/'bonus_delivery_initial_assertion_error_20261105.json',E/'bonus_delivery_initial_assertion_error_20261105.json')
tablefiles=[]
for p in C.glob('*.json'):
 if p.name.endswith('.receipt.json') or 'table_extract' in p.name or 'full_row' in p.name or p.name.startswith('3533_saved'):
  copy(p,E/p.name);tablefiles.append(dict(file=rel(E/p.name),sha256=sha(p)))
copy(D/'secondary6_FRONTIER_20261105.json',E/'final_frontier.json');copy(D/'secondary2027delivery_PREFLIGHT.json',E/'cash_preflight.json')
inputsha=subprocess.check_output(['git','hash-object','CENTRAL/CODEX_INPUT.md'],text=True).strip();assert inputsha=='774d4e8da14d5b77e9cdf26c4c21a41039dc893c'
prior=read(D/'OWN_SOURCE_DELIVERY_VERIFICATION_20261105.json');priorfiles=prior['files'];preserved=[]
for path,h in priorfiles.items():
 assert sha(R/path)==h,path
 preserved.append(dict(path=path,sha256=h))
stage_chain=[]
for label,fn in [('secondary1','secondary1_FRONTIER_20261105.json'),('secondary2','SECONDARY_GUARD_RECOVERED_PREFIX_20261105.json'),('secondary3','secondary3_RECOVERED_FRONTIER_20261105.json'),('secondary4','secondary4_FRONTIER_20261105.json'),('secondary5','secondary5_FRONTIER_20261105.json'),('secondary6','secondary6_FRONTIER_20261105.json')]:
 v=read(D/fn);stage_chain.append(dict(stage=label,file=rel(D/fn),sha256=sha(D/fn),rows=v.get('frontier',{}).get('completed_prefix_rows',v.get('accounting',{}).get('rows')),last_day=v.get('frontier',{}).get('last_completed_day',v.get('accounting',{}).get('last_day'))))
save(D/'SECONDARY_CONTINUATION_MANIFEST_20261105.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),base_commit='51f72a70397ac57c14840ced3723ba97fbda53ce',source_scenario='SECONDARY_PUBLIC_TABLE_TOOL_EXTRACT_ASSUMPTION_V1',table_source_artifacts=tablefiles,stage_chain=stage_chain,all_local_stage_hashes={rel(p):sha(p) for p in D.glob('*PREFLIGHT*.json')},preserved_prior_delivery_files=preserved,evidence_files={rel(p):sha(p) for p in E.rglob('*') if p.is_file()},raw_primary_retained_locally=True,complete_resume_state=dict(path=rel(W/'current_state.json'),sha256=sha(W/'current_state.json'),publication='LOCAL_ONLY_HASH_BOUND'),raw_http_hash_not_extract_hash=True))
save(D/'SECONDARY_CONTINUATION_VERIFICATION_20261105.json',dict(status='PASS_SOURCE_COMPONENTS_AND_403_DAY_PREFIX_FULL_PAIR_PENDING_FRACTION_POLICY',verified_utc=datetime.now(timezone.utc).isoformat(),accepted_input_blob=inputsha,original334_keys_retained=True,necessary_owned_extra_events=1,own2030_explicit_100_share_qualification=True,source_rows=335,original334_cash_components=109,necessary_extra_cash_components=1,all_cash_components=110,selected29_cash_components=26,selected29_cash_gaps=3,full_event_admission_not_inferred=True,full_pair_complete=False,goal_met=False,original136_prefix_bytes_preserved=True,prefix_rows=403,saved_fills=1043,prefix_sha256=sha(W/'daily.jsonl'),resume_state_sha256=sha(W/'current_state.json'),independent_decimal_accounting=proof,old_account_replays=0,benchmark_reruns=0,new_full_strategy_accounts=0,prefix_resumed_days_total=267,affected_tests_passed=105,affected_tests_execution='Fresh current work, exact retained log; no repetition after unchanged code',package_check='PASS_20261105_ACTUAL_EXEC_COMMAND_EXIT0_726_SOURCE_IDENTITIES_NO_SIMULATION',source_cash_components_recompiled_here=335,helper_actual_FINALs=4,helper_canonical_completion_verified=3,helper_noncanonical_call_rejected=1,helper_effective_models='UNKNOWN',helper_tokens='UNKNOWN',main_requested_snapshot='SOL_HIGH',main_effective='UNKNOWN',astra_requested=False,code_review='No material issue, requested regressions added and included in105',errors_retained=['secondary2 raw-action guard assertion before unsaved day','secondary3 unstarted binding mismatch; later saved-prefix metadata path error','source-delivery aggregate-floor assertion; no account execution'],blocked_next_event=['2027','2018-08-24'],fraction_original_terms='UNKNOWN',fraction_assumption_pending=True,fraction_assumption_applied=False,blocked_preopen_applied=False,share_delivery_bound='2018-09-27',conditional_example_fraction_cash='8_UNAPPROVED_NOT_BOOKED',new_market_or_signal_datasets=0,CI='NOT_RUN_USER_PROHIBITED',LIVE='NOT_RUN'))
print(json.dumps(dict(status='PASS',rows=403,fills=1043,selected29=26,gaps=3,full_pair_complete=False,evidence_files=sum(1 for x in E.rglob('*') if x.is_file()))))
