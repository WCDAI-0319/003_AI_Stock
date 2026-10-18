# CODEX_JOB_STATE — 目前唯一任務

task_id: c1-xlocal-state-ablation-20261018
input_path: CENTRAL/CODEX_INPUT.md
input_blob_sha: 118a3e02603a885ab9afc78852fe354dfd60cc0f
dispatch_base_main: d12bfe92b5c6b929bd0a59ee12ce8c57cdb050c1
decision_source_sha: d12bfe92b5c6b929bd0a59ee12ce8c57cdb050c1
runtime_mapping_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
status: COMPLETE
native_codex_started: true
executor: 原 C_AIStock_1；唯一正式 Writer／共享計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
project_decision_actor: claw_aistock
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 固定狀態消融，涉及退出風險語意、PIT、持倉與帳務
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
recommended_main_profile: SOL_HIGH
recommended_main_model: gpt-6.1-sol
recommended_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
task_path: RESULTS/c1-xlocal-state-ablation-20261018/TASK.md
report_path: RESULTS/c1-xlocal-state-ablation-20261018/REPORT.md
source_channel_id: C0C866E6LJF
source_thread_ts: 1792297404.966239
owner_decision_at_utc: 2026-10-18T12:19:45Z

accepted_input_blob_sha: 118a3e02603a885ab9afc78852fe354dfd60cc0f
accepted_publication_state_blob_sha: 5a62f612af8a8a8b20f6cf902e3481313a359db3
accepted_publication_commit: 2664a017d5cc23b48b315ae0d07826af6e69b612
accepted_at: 2026-10-18T20:30:21.913719+08:00
acceptance_commit: 3761d80267bbc874264f52cf215423b7a0d615fd
request_id: null
native_receipt_turn_id: 01a14efb-24c0-7e82-a0f0-80f037b51c54
completion_sha: 99767b9e34a46042182d7f48789d2bab88b6049a
writer_stopped: true
research_status: COMPLETE_SIX_HISTORICAL_NO2026
local_validation: PASS_171_TESTS_PACKAGE_13164_ACCOUNT_DAYS_43_METRICS
cloud_ci: PASS_EXACT_SOURCE_SHA_39128709328
workboard_sync: NOT_PERFORMED_DEFERRED

## 初始發布與機械欄位

本檔為初始發布內容，不是native受理證據。
input_blob_sha由既有發布者計算最終INPUT的實際Git blob並填入。
dispatch_base_main須核對expected-head，不假填發布後commit。
若最新HEAD／控制檔不同，先核差異，不強制覆寫或合併範圍。

所有accepted／request／turn／完成欄位保持null，
由實際受理或驗收證據填入，不借前案值。
本次發布者不建立初始TASK、不寫RUNNING、不啟Codex。
PUBLISHED_NOT_ADMITTED／native=false不證明Writer閒置或無執行者。

正式發布與readback到位後，原Agent核原Writer與同task去重，
才向原Codex一次正式交付。
UNKNOWN先status核對原request，不換ID、重播、盲重送。
本任務不處理舊queued、SDK或權限修復。

## 前案驗收／停止證據

predecessor_task_id: c1-position-exit-confirmation-20261018
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_source_agent_acceptance: ACCEPTED_LIMITED_RESEARCH_DELIVERY
predecessor_completion_sha: 40a35b3be1944c483739bce89d261e431be6fc65
predecessor_closure_sha: d12bfe92b5c6b929bd0a59ee12ce8c57cdb050c1
predecessor_native_turn_id: 01a14d51-c1f2-7232-9248-b7fd85da5112
predecessor_ci_run: 39099241827
predecessor_ci_head_sha: 40a35b3be1944c483739bce89d261e431be6fc65
predecessor_ci_conclusion: success
predecessor_verify_check: success
predecessor_closure_ci: NO_WORKFLOW_RUN_FOUND
predecessor_task_blob_sha: cace089358a9740b670730c87178c57d61b7ff2d
predecessor_report_blob_sha: d003c76f12f801c1b1990e0ba0baf6d9231b48e1
before_input_blob_sha: 6332cbec5ca520aa8d00be5ae07100b25fa423ac
before_state_blob_sha: 22b49a2b8acbe08847c654d9c4cc364293859fec

上述blob與停止／CI資料來自固定decision_source_sha的唯讀成果包：
.openclaw/tmp/003-c1-review-delivery-d12bfe92-20261018T1210/MANIFEST.json

原Agent已讀TASK／REPORT／STATE、規則封存、本地驗證、
CI_EVIDENCE及WRITER_STOP_EVIDENCE，接受前案限定研究交付。
不將前案研究驗收等同原生helper嚴格receipt全鏈路通過；
helper返回身份缺口、observed runtime與token仍UNKNOWN。
不冒稱closure CI PASS或Workboard已同步。

## 本輪固定範圍

三probe候選各兩種消融：
X_local_without_M、X_local_without_I。
最多六個新增2017–2025連續歷史帳戶。
不新增同時移除M/I版本，不掃參，不重跑精確同設定。

復用F0／X_global／完整X_local／0050與原來源／帳務。
只移除指定額外允許條件，原硬guard、UNKNOWN安全集合、
一次退出確認、原入場／權重／恢復／資金／PIT保持不變。
35bps單邊含稅總摩擦、15實際票、Preopen／T+2／1m。
不能隔離額外條件與原硬保護時停止該模擬並記具體缺口。

本輪不新增2026模擬，也不用2026選條件。
保留Champion／FREEZE，LIVE／C2／C3仍DEFERRED；
FORWARD未見資料仍WAITING，Workboard原生同步仍DEFERRED。

## 原Writer實際受理規則

原Writer正式收到後核發布commit／兩blob與唯一task，
固定accepted INPUT身份與時間，建立唯一初始TASK，
將STATE記RUNNING／native_codex_started=true，
實質修改／長計算前單次commit/push並核遠端。
失敗分列本機受理與遠端未同步，不捏造成功回執。
後續checkpoint留同TASK，不逐階段push。

## 完成驗收與停止

實作研究／本地驗證／雲端CI分列；
完整對照、事件分母、逐日帳務、獨立KPI、
必要行為tests／package／source exact-SHA CI留同TASK。
六個新帳戶完成或逐項具體阻擋；負例不擴網格。

完成／中止由原Writer在TASK與STATE保存一致真實終態、
completion_sha與writer_stopped。
原Writer停止，待原Agent判讀／採納；
不冒充原Agent已驗收，不由此初始STATE授權下一研究。

## Actual original-Writer admission

Header/currentTASK reflect accepted once; fixed blob/publication, predecessor stopped, original current native turn and clean local fast-forward verified. No sameTASK existed. Initial receipt pushed before implementation; native request reference inTASK, transport request_id not invented.

## 本輪終態回執

source_sha: 99767b9e34a46042182d7f48789d2bab88b6049a
ci_run_id: 39128709328
ci_head_sha: 99767b9e34a46042182d7f48789d2bab88b6049a
ci_status: completed
ci_conclusion: success
ci_verify_job_id: 117679215347
ci_verify_conclusion: success
source_agent_acceptance: PENDING_ORIGINAL_AGENT_REVIEW
strict_helper_native_binding: BLOCKED_NATIVE_RECEIPT_NativeResponseIdentityMismatch
observed_model_effort_tokens_cost_cache: UNKNOWN
new_historical_wallets: 6
new_2026_wallets: 0
independent_account_days: 13164
independent_kpi_identities: 16
metric_scalars_per_identity: 43
local_tests: PASS_171
package: PASS
champion_changed: false
next_research_started: false
closure_ci: NARRATIVE_ONLY_REFER_SOURCE_CI_NO_OWN_CHECK_CLAIM
stop_recorded_at: 2026-10-18T20:52:31.318822+08:00

三probe均維持完整X_local；六消融沒有同時勝自己的fullX與F0，研究負例交付完成。原Writer停止，原Agent驗收待其動作；目前turn的自然終態由final回傳後上層觀測，未偽造事件。Workboard原生同步未做/DEFERRED，真未見FORWARD仍WAITING；無新任務或外部訊息。來源/驗證/CI及完整停止證據在同TASK。
