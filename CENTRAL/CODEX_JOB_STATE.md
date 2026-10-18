# CODEX_JOB_STATE — 目前唯一任務

task_id: c1-cost25-20261019
input_path: CENTRAL/CODEX_INPUT.md
input_blob_sha: 03e020135aef5886a09722adb040e026487fdbf1
dispatch_base_main: 00cdca0f974be32eab77e35c58656f2c2d433fcf
decision_source_sha: 00cdca0f974be32eab77e35c58656f2c2d433fcf
runtime_mapping_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
status: RUNNING
native_codex_started: true
executor: 原 C_AIStock_1；唯一正式Writer／共享計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
project_decision_actor: claw_aistock
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
source_channel_id: C0C866E6LJF
source_thread_ts: 1792297404.966239
task_path: RESULTS/c1-cost25-20261019/TASK.md
report_path: RESULTS/c1-cost25-20261019/REPORT.md

accepted_input_blob_sha: 03e020135aef5886a09722adb040e026487fdbf1
accepted_publication_state_blob_sha: b9d07939cfc24762b3db3aa301f428582f358fdb
accepted_publication_commit: 02b3da153a427555295871762ed884dce8149bed
accepted_at: 2026-10-19T00:25:58.548701+08:00
acceptance_commit: 34d5ed9507ae74fa512ecf6433a56a82b62d5174
request_id: null
native_receipt_turn_id: 01a14fd4-3265-7e10-a2ed-5fdf8c41611a
completion_sha: null
writer_stopped: false
research_status: COMPLETE_FIVE_NEW_TWO_COMPACT_REUSED_NO2026
local_validation: PASS_180_TESTS_PACKAGE_10970_DAYS_67473_EXECUTION_14_KPI_WITH_COMPACT_LIMITS
cloud_ci: PENDING_SOURCE_COMMIT
workboard_sync: NOT_PERFORMED_NO_NATIVE_ENTRY

## 發布邊界

input_blob_sha由發布者計算；dispatch_base_main填實際expected-head。
以最新INPUT/STATE blob條件更新，不強制覆寫。
本檔不是native受理；native=false不證明無執行者。
發布者不建立TASK/RUNNING，不捏造accepted或native欄位。
正式readback後原Agent核Writer與同TASK去重，才派一次。
UNKNOWN先status，不換ID或重送。

## 已核前輪證據

predecessor_task_id: c1-xlocal-path-robustness-20261018
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_source_agent_acceptance: ACCEPTED_LIMITED_RESEARCH_DELIVERY
predecessor_completion_sha: ef104cd1d1b76e5548db8e49e5f8bedcae3f18d9
predecessor_closure_sha: 00cdca0f974be32eab77e35c58656f2c2d433fcf
predecessor_native_turn_id: 01a14f3b-309e-72f1-8fe4-7b0e50b7381b
predecessor_ci_run: 39133489100
predecessor_ci_head_sha: ef104cd1d1b76e5548db8e49e5f8bedcae3f18d9
predecessor_ci_conclusion: success

## 原AgentK25-01核稿決定

c1-cost25-20261019；L3（帳務）；三套依c00cdca；25bps/OHLC；
三套F0/X_local加0050，最多7歷史帳戶；35bps復用。
邊界及驗收沿path稿；內容以同稿CODEX_INPUT.r2.md為準。
accepted/request/native仍null；發布不等於受理，不建立TASK或RUNNING。
