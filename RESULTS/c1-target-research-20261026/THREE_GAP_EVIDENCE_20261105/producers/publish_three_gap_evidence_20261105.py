from pathlib import Path
from datetime import datetime,timezone
import sys,json,hashlib,gzip,csv,collections,subprocess
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';D=R/'RESULTS/c1-target-research-20261026';C=L/'three_gap_primary_20261105';P=L/'rights_notice_increment';W=L/'own_dependency_frontier_20261105';E=D/'THREE_GAP_EVIDENCE_20261105';E.mkdir(exist_ok=True);sys.path.insert(0,str(R/'CODE'))
from real_share_event_adapter_20261027 import compile_cash_component
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rel=lambda p:str(p.relative_to(R)).replace('\\','/')
def save(p,v):
 assert not p.exists(),str(p)
 p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def copy(src,dst):assert not dst.exists();dst.write_bytes(src.read_bytes());assert sha(src)==sha(dst)
pf=read(C/'three_gap_primary_final_PREFLIGHT.json');overlay=P/'three_gap_primary_payment_overlay.json';assert sha(overlay)==pf['summary']['overlay_sha256'];es=read(overlay);keys={(e['code'],e['model_effective_date']) for e in es};allowed={(x['url'],x['sha256']) for x in pf['allowed_sources']}
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:calendar=tuple(z['dates'].astype(str))
components=[]
for e in es:
 item=dict(code=e['code'],model_effective_date=e['model_effective_date']);a=e['fields'].get('cash_total_per_old_share',{})
 if a.get('status') not in ['KNOWN','CONFLICT']:a=e['fields'].get('cash_per_old_share',{})
 if a.get('status')=='KNOWN' and a.get('value')=='0':item['status']='EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED'
 else:
  try:
   c=compile_cash_component(e,seed_keys=keys,calendar=calendar,allowed_sources=allowed,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1');item.update(status='COMPILED_CASH_COMPONENT_ONLY',capture_at=c['capture_at'],terms=c['terms']._asdict(),amount_field=c['amount_field'],full_event_admitted=False)
  except ValueError as err:item.update(status='CASH_COMPONENT_NOT_COMPILED',reason=str(err))
 components.append(item)
assert json.loads(json.dumps(components))==pf['cash_components'];counts=dict(collections.Counter(x['status'] for x in components));assert counts=={'COMPILED_CASH_COMPONENT_ONLY':112,'EXPLICIT_ZERO_CASH_COMPONENT_NOT_REQUIRED':16,'CASH_COMPONENT_NOT_COMPILED':207}
original=read(P/'secondary2027delivery_overlay.json');changed=[(a['code'],a['model_effective_date']) for a,b in zip(es,original) if a!=b];assert changed==[('8454','2026-06-11'),('3055','2026-07-13')]
front=read(D/'SECONDARY_EVIDENCE_20261105/final_frontier.json');assert sha(W/'daily.jsonl')==front['prefix_sha256'] and sha(W/'current_state.json')==front['state_sha256'];assert len((W/'daily.jsonl').read_bytes().splitlines())==403
matrix=list(csv.DictReader((D/'THREE_GAP_FINAL_STATUS_29_20261105.csv').open(encoding='utf-8-sig')));assert len(matrix)==29 and sum(x['cash_component_status']=='COMPILED_CASH_COMPONENT_ONLY' for x in matrix)==28;assert [(x['code'],x['event']) for x in matrix if x['cash_component_status']!='COMPILED_CASH_COMPONENT_ONLY']==[('6477','2020-08-03')]
assert subprocess.check_output(['git','hash-object','CENTRAL/CODEX_INPUT.md'],text=True).strip()=='774d4e8da14d5b77e9cdf26c4c21a41039dc893c';subprocess.run(['git','diff','--exit-code','47c6fc87f9a08f401f559fac633ff41bd5697e8e','--','CODE','tests'],check=True,stdout=subprocess.DEVNULL)
for source,name in [(overlay,'source_overlay.json.gz'),(C/'three_gap_primary_final_PREFLIGHT.json','cash_preflight.json.gz')]:
 dst=E/name;assert not dst.exists();dst.write_bytes(gzip.compress(source.read_bytes(),mtime=0));assert gzip.decompress(dst.read_bytes())==source.read_bytes()
name='three-priority-cash-source-directions-20261105';native=read(L/(name+'_integration.json'));assert native['completion_verified'] and native['source_terms_adopted']==0
for suffix in ['packet','call','receipt','integration']:copy(L/(name+'_'+suffix+'.json'),E/(name+'_'+suffix+'.json'))
producers=['prepare_three_gap_sources_20261105.py','fetch_three_gap_primary_20261105.py','fetch_anji_registrar_form_20261105.py','integrate_three_gap_clock_20261105.py','integrate_three_gap_clock_v2_20261105.py','integrate_three_gap_clock_v3_20261105.py','integrate_three_gap_clock_v4_20261105.py','integrate_momo_registrar_payment_20261105.py','integrate_momo_registrar_payment_v2_20261105.py','publish_three_gap_evidence_20261105.py'];(E/'producers').mkdir(exist_ok=True)
for name in producers:copy(L/name,E/'producers'/name)
errors=['three_gap_initial_source_allowlist_error_20261105.json','three_gap_source_literal_encoding_error_20261105.json','three_gap_direct_code_guard_failure_20261105.json','momo_source_amount_allowlist_error_20261105.json']
for name in errors:copy(L/name,E/name)
source_receipts=[]
for p in C.glob('*.receipt.json'):
 v=read(p);body=p.with_name(p.name.replace('.receipt.json','.body'))
 if v.get('sha256'):assert body.exists() and sha(body)==v['sha256'],p
 source_receipts.append(dict(receipt=rel(p),record=v,body_local_only=rel(body) if body.exists() else None))
 copy(p,E/p.name)
for name in ['fubon_public_momo_detail.body','fubon_public_momo_listing.body','gfortune_public_anji_detail.body','gfortune_public_dividend_companies.body','twse_jul_closure_index.body','twse_jul10_closure_detail.body']:copy(C/name,E/(name.replace('.body','.json')))
# Public page script/HTML bodies stay ignored; API endpoints are supported only
# by recorded public client mappings, no user-session or private app access.
source_context=dict(remaining6477=dict(issuer_historical_page=read(C/'anji_meeting_archive.receipt.json'),distinct_2022_issuer_report_link=read(C/'anji_2022_issuer_report_proxy.receipt.json'),registrar_current_only=read(C/'gfortune_public_anji_detail.body'),admission='TARGET2020_UNKNOWN_CURRENT2026_NOT_SUBSTITUTED'),TCH_notice=dict(receipt=read(C/'tch_typhoon_notice.receipt.json'),admission='CONTEXT_ONLY_RETURNED_CHECK_RELIEF_NOT_MOMO_PAYMENT_CONDITION_PROOF'),momo_primary_history_choice=dict(date='2026-07-13',issuer_conditional13_or14_preserved=True,actual_bank_receipt=False,source_priority_authorized=True),source_navigation='Official public news form+declared client; public registrar forms and published anonymous report endpoints only; no credentials/cookies/access-denial retry')
save(E/'source_context.json',source_context)
manifest=dict(created_utc=datetime.now(timezone.utc).isoformat(),acceptance_commit='258de955899d5ed3216e47821ee659aa94cdd77c',original_input_blob='774d4e8da14d5b77e9cdf26c4c21a41039dc893c',source_requests=source_receipts,old_official_FAQ_and_registrar_source_bodies_reused=True,new_overlay_local=rel(overlay),new_overlay_sha256=sha(overlay),new_preflight_local=rel(C/'three_gap_primary_final_PREFLIGHT.json'),new_preflight_sha256=sha(C/'three_gap_primary_final_PREFLIGHT.json'),all_evidence_files={rel(p):sha(p) for p in E.rglob('*') if p.is_file()},raw_official_pdf_local=rel(C/'twse_jul10_closure_pdf.body'),raw_official_pdf_sha256=sha(C/'twse_jul10_closure_pdf.body'),visual_render_local=rel(C/'twse_jul10_closure_p1.png'),visual_render_sha256=sha(C/'twse_jul10_closure_p1.png'),all_source_bodies_local_only_except_small_public_report_JSON=True,errors_retained=True)
save(D/'THREE_GAP_SOURCE_MANIFEST_20261105.json',manifest)
save(D/'THREE_GAP_DELIVERY_VERIFICATION_20261105.json',dict(status='PASS_TWO_OF_THREE_PRIORITY_CASH_GAPS_RESOLVED_ONE_ORIGINAL_SOURCE_BLOCKED',verified_utc=datetime.now(timezone.utc).isoformat(),all335_components_freshly_recompiled=True,source_rows=335,original334_keys_unchanged=True,new_necessary_events_this_batch=0,only_two_unprocessed_event_changes=changed,cash_counts=counts,original334_cash_components=111,necessary_extra_cash_components=1,selected29_cash_components=28,selected29_cash_gaps=1,remaining_event=['6477','2020-08-03'],new_account_days=0,old_account_replays=0,benchmark_reruns=0,full_strategy_accounts_completed=0,full_pair_complete=False,goal_met=False,original403_prefix_sha256=front['prefix_sha256'],original403_resume_state_sha256=front['state_sha256'],CODE_and_tests_unchanged_since='47c6fc87f9a08f401f559fac633ff41bd5697e8e',prior105_tests_and_package_reused=True,tests_rerun=0,package_rerun=0,code_clock_adapter_modified=False,raw_OFFICIAL_PDF_visual_page1_checked=True,source_projection_and_primary_historical_choice_not_literal_amended_notice_or_bank_receipt=True,issuer_conditional_payment_fields_retained=True,fraction_assumption_pending=True,fraction_assumption_applied=False,native_helper_FINAL_once_verified=True,native_helper_completion_digest=native['completion_event_sha256'],helper_source_terms_adopted=0,actual_helper_model_effort_tokens='UNKNOWN',main_requested_snapshot='SOL_HIGH',main_effective='UNKNOWN',astra_requested=False,new_market_or_signal_datasets=0,CI='NOT_RUN',LIVE='NOT_RUN',manifest_sha256=sha(D/'THREE_GAP_SOURCE_MANIFEST_20261105.json')))
print(json.dumps(dict(status='PASS',selected29=28,gaps=1,source_rows=335,cash_components=112,new_account_days=0,helper_completion_verified=True,evidence_files=sum(1 for p in E.rglob('*') if p.is_file()))))
