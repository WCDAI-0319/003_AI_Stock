# tw-193-late-entry-winrate-20261119｜193 急漲轉弱後的首次買進與勝率

task_id: tw-193-late-entry-winrate-20261119
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 6df9e708a9f3ecda9e80481a1a86f5af2c5788df
predecessor_task_id: tw-193-paper-forward-observation-20261119
predecessor_state_blob_sha: 119cb735948cff42de85a4c3d57883363c3d0e9c
predecessor_task_blob_sha: a6baa29eea2f6549827b594e7ac99814c206166d
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 4ba816e60ddad3e61afe53be882f85d8c1e387da
research_reference_blob_sha: 531dad27388d2b9e0a176254c06062aafe5ac69f
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL62_HIGH
requested_main_model: gpt-6.2-sol
requested_main_effort: high
observed_main_model: gpt-6.2-sol
observed_main_effort: high
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：拆解訊號、買力／限價與成交延遲，以同一 193 歷史基準比較延後買或首筆縮小，交費後持倉勝率、複利、大贏家與交易漏斗。
- **Roadmap 對應**：承接 CENTRAL/ROADMAP.md 高勝率架構與長線進出場研究，直接驗收新進場機制是否改善完整持倉費後勝率並保留大贏家。11/13 的弱市近高點暫緩是歷史對照，11/18 紙上樣本僅提示急漲已轉弱及首次部位的新增量。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 6dd2553023d6f9da228774ccb3e0711b31125a0f
research_executed: true
ci: PASS_SOURCE_667be03ee9ca69746f72da8675145fbf78b8d88a
input_path: RESULTS/tw-193-late-entry-winrate-20261119/INPUT.md
task_path: RESULTS/tw-193-late-entry-winrate-20261119/TASK.md
report_path: RESULTS/tw-193-late-entry-winrate-20261119/REPORT.md

## 接球

已發布，待原 C_AIStock_2 回執。前案已結案，本輪受理與實際模型尚待原宿主確認。

## 原生受理

publication_sha: 0a52b7fd15869ecd10ac9e582b1c33eb6f512050
accepted_at_utc: 2026-11-19T06:13:47.704721+00:00
accepted_at_taipei: 2026-11-19T14:13:47.704721+08:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f26e-f6dc-73a1-9a1c-1c07803b4d5c
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: 7d724331fc16381ba188e7f49ec9ad0ef139cb0dd8fef643ece6398f9eb69db8

## 研究成果

完整研究帳及漏斗已交付。待精確來源提交 CI，詳見 REPORT.md 與 VERIFICATION.json。

## 驗收與終態

completion_sha: 667be03ee9ca69746f72da8675145fbf78b8d88a
completed_at_taipei: 2026-11-19T14:33:02.713042+08:00
source_ci_run: 44472583028
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44472583028
source_ci_conclusion: success
source_ci_receipt_sha256: cece7af4ff8efa94ebdfb997aaae2063dcec5cc73b2a42a2ff7ce157ce04c91e
research_accounts_computed: 7
research_accounts_reused: 1
sampled_full_window_trading_sessions: 2194
research_holdout_2026: SEALED
acceptance: PASS_RETAIN_ORIGINAL

原 C_AIStock_2 已交付三臂配對、完整帳、成交壓力、逐年和大贏家核對。本機 599 項測試及套件通過，成果來源 SHA 的 CI 通過。原 Writer 停止本工單寫入。
