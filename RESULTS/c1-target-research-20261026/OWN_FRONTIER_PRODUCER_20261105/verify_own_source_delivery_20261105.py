from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,copy,gzip,sys,subprocess
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';P=L/'rights_notice_increment';D=R/'RESULTS/c1-target-research-20261026';W=L/'own_dependency_frontier_20261105'
sys.path.insert(0,str(R/'CODE'));sys.path.insert(0,str(L))
from real_share_event_adapter_20261027 import compile_cash_component
from real_share_runtime_20261027 import digest
from verify_own_prefix_20261105 import verify
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks={}
checks['original_INPUT_blob_unchanged']=subprocess.check_output(['git','hash-object','CENTRAL/CODEX_INPUT.md'],text=True).strip()=='774d4e8da14d5b77e9cdf26c4c21a41039dc893c'
checks['frozen_cohort_and_old_full_account_index_unchanged']=all((R/name).read_bytes()==subprocess.check_output(['git','show','HEAD:'+name]) for name in ['RESULTS/c1-target-research-20261026/RIGHTS_COHORT_334.json','RESULTS/c1-target-research-20261026/LEDGER_INDEX.json'])
prior=read(D/'NO_SUBSCRIPTION_VERIFICATION.json')
checks['prior_CODE_tests_and_109_evidence_unchanged']=all(sha(R/n)==h for n,h in prior['files'].items()) and prior['tests_run']==109
checks['old_benchmark_COMPLETE_hashes_unchanged']=all(sha(D/'share_ledgers/56e8cdfc2ce23cd7b720fd38'/n)==h for n,h in read(D/'share_ledgers/56e8cdfc2ce23cd7b720fd38/COMPLETE.json')['files'].items())
pf=read(D/'OWN_ACCOUNT_SOURCE_PREFLIGHT_20261105.json');src=read(D/'OWN_FRONTIER_2748_SOURCE_20261105.json');es=read(P/'overlay_own_frontier_2748_v1.json');parent=read(P/'overlay_routine_source_priority_v1.json')
checks['exact334_keys_retained']=len(es)==334 and [(e['code'],e['model_effective_date']) for e in es]==[(e['code'],e['model_effective_date']) for e in read(D/'RIGHTS_COHORT_334.json')]
checks['future_only2748_payment_delta']=[(x['code'],x['model_effective_date']) for x,y in zip(es,parent) if x!=y]==[('2748','2017-06-22')]
checks['actual_primary_bodies_and_renders_hash_match']=all(sha(R/(r['cache_stem']+'.body'))==r['sha256'] for r in read(D/'OWN_SOURCE_CONTINUATION_MANIFEST_20261105.json')['primary_requests']) and sha(P/'2748_2017_annual_p044_20261105.png')==src['primary_render_sha256']
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:dates=tuple(z['dates'].astype(str))
allow={(s['url'],s['sha256']) for s in pf['allowed_sources']};s=src['source'];allow.add((s['url'],s['sha256']))
kw=dict(seed_keys={(e['code'],e['model_effective_date']) for e in es},calendar=dates,allowed_sources=allow,cutoff='2026-10-12',cash_clock_policy='PAY_DATE_CLOSE_GROSS_UNROUNDED_V1')
lookup={(e['code'],e['model_effective_date']):e for e in es}
for code,day,rate,pay in [('2383','2023-08-24','8.40683084','2023-09-22'),('2748','2017-06-22','2.5','2017-07-19')]:
 c=compile_cash_component(lookup[(code,day)],**kw);checks[code+'_adapter_actual_PASS']=c['terms'].per_share==rate and c['terms'].pay_at==(pay,'CLOSE')
rejections={}
for label,event in [('3533_unknown_payment',copy.deepcopy(lookup[('3533','2017-07-27')])),('2383_unresolved_conflict',copy.deepcopy(lookup[('2383','2023-08-24')]))]:
 if label.startswith('2383'):event['fields']['cash_total_per_old_share']=dict(status='CONFLICT',value=None,values=['8.5','8.40683084'])
 try:compile_cash_component(event,**kw)
 except ValueError as err:rejections[label]=str(err)
checks['unchanged_source_guards_reject_missing_payment_and_conflict']=rejections=={'3533_unknown_payment':'known unambiguous cash_payment_date required','2383_unresolved_conflict':'conflicting cash_total_per_old_share requires semantic resolution'}
initial=read(D/'OWN_DEPENDENCY_FRONTIER_20261105.json');final=read(D/'OWN_DEPENDENCY_FRONTIER_AFTER_2748_20261105.json');data=(W/'daily.jsonl').read_bytes();prefix=b''.join(data.splitlines(keepends=True)[:111])
checks['original111_rows_byte_preserved']=hashlib.sha256(prefix).hexdigest()==initial['prefix_sha256'] and sha(W/'PRE_2748_REPAIR_STATE.json')==initial['state_sha256']
old=read(W/'PRE_2748_REPAIR_STATE.json');new=read(W/'REBOUND_2748_STATE.json')
checks['future_source_rebind_preserves_book_and_decisions']=old['payload']['state']==new['payload']['state'] and old['payload']['book']['payload']['book_state']==new['payload']['book']['payload']['book_state'] and old['payload']['decision_binding']==new['payload']['decision_binding'] and digest(new['payload'])==new['sha256']
rows=[json.loads(x) for x in data.splitlines()];proof=verify(rows,final['processed_cash_events'])
checks['136_rows_183_fills_independent_Decimal_reduction']=proof==read(D/'OWN_PREFIX_ACCOUNTING_AFTER_2748_20261105.json') and proof['rows']==136 and proof['fills']==183
with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:codes=list(z['codes'].astype(str));raw_actions=z['actions'].copy()
action_day_tickets=[]
for t,row in enumerate(rows):
 affected={codes[int(j)] for j in np.flatnonzero(~np.isclose(raw_actions[t],1.,rtol=1e-12,atol=0.))}
 action_day_tickets.extend((row['date'],o['code']) for o in row['orders'] if o['code'] in affected)
checks['no_action_day_orders_lost_STALE_ACTION_guard_when_zero_owned_events_skipped']=not action_day_tickets
checks['pending3533_before_PREOPEN_own423_whole_shares']=final['frontier']['stopped_before_day']=='2017-07-27' and final['frontier']['blocked_events'][0]['own_eligible_whole_shares']=='423' and rows[-1]['date']=='2017-07-26'
checks['published_daily_gzip_matches_local_exact']=gzip.decompress((D/'own_dependency_prefix_20261105/daily.jsonl.gz').read_bytes())==data
checks['one_new_partial_prefix_zero_complete_strategy_replays']=final['preserved_prior_rows']==111 and final['resumed_new_rows']==25 and final['prior_rows_replayed']==0 and final['full_strategy_accounts_completed']==0 and final['old_account_replays']==0
checks['table_dates_never_admitted']=lookup[('3533','2017-07-27')]['fields']['cash_payment_date']['status']=='UNKNOWN' and not read(D/'OWN_FRONTIER_PAYMENT_CONTEXT_20261105.json')['cash_date_in_overlay']
checks['helper_actual_completion_bound_once']=read(D/'OWN_SOURCE_HELPER_20261105.json')['completion_verified'] and read(D/'OWN_SOURCE_HELPER_20261105.json')['new_source_terms_admitted']==0
checks['producer_snapshots_match_executed_local_bytes']=all((D/'OWN_FRONTIER_PRODUCER_20261105'/n).read_bytes()==(L/n).read_bytes() for n in read(D/'OWN_SOURCE_CONTINUATION_MANIFEST_20261105.json')['producer_snapshots'])
assert all(checks.values()),checks
out=dict(status='PASS_SOURCE_AND_PARTIAL_PREFIX_VERIFICATION_FULL_PAIR_BLOCKED',verified_at_utc=datetime.now(timezone.utc).isoformat(),checks=checks,count=len(checks),negative_guard_results=rejections,source_cash_components=94,selected29_cash_components=13,selected29_cash_gaps=16,affected_tests_rerun=0,prior109_tests_and_package_evidence_reused=True,new_partial_prefixes=1,new_complete_strategy_accounts=0,new_benchmark_accounts=0,old_account_replays=0,full_pair_complete=False,goal_met=False,CI='NOT_RUN',files={p.relative_to(R).as_posix():sha(p) for p in D.glob('OWN_*20261105*') if p.is_file() and p.name!='OWN_SOURCE_DELIVERY_VERIFICATION_20261105.json'})
(D/'OWN_SOURCE_DELIVERY_VERIFICATION_20261105.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(dict(status=out['status'],checks=len(checks),partial_rows=136,full_pair_complete=False)))
