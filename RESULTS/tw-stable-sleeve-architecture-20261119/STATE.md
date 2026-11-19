# tw-stable-sleeve-architecture-20261119｜穩定版獨立研究與 193 B0 進攻池

task_id: tw-stable-sleeve-architecture-20261119
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: ef1cc091297bbc3a2283764f7fdc8e97a5d85c68
predecessor_task_id: tw-193-late-entry-winrate-20261119
predecessor_state_blob_sha: 2baf366a01aefa0d0ea08a7b8b05d14e353ae67b
predecessor_task_blob_sha: 5cc16736d39019d3882a3d81ed8703141bba214b
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 4ba816e60ddad3e61afe53be882f85d8c1e387da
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

- **預計交付**：費後完整帳戶、跨期與成本穩健性對照、可保留的穩定版候選或可核的未達標結論，以及兩池權重研究的接續條件。
- **Roadmap 對應**：承接 CENTRAL/ROADMAP.md 穩健／進攻雙策略及獨立高勝率核心。前案延後進場僅微幅提高勝率並拖累複利，本單以獨立穩定核心驗收，193 B0 進攻池作固定對照。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 88c532166355bcab3d2c75a1bf877283d233463d
research_executed: true
ci: PASS_SOURCE_065c88fb85c984777972e91eb4beff47db7ba5a8
input_path: RESULTS/tw-stable-sleeve-architecture-20261119/INPUT.md
task_path: RESULTS/tw-stable-sleeve-architecture-20261119/TASK.md
report_path: RESULTS/tw-stable-sleeve-architecture-20261119/REPORT.md

## 接球

待原 C_AIStock_2 受理。發布時沒有新回合回執。

## 原生受理

publication_sha: b63d8ddd9efd9243e23bf999bc411d3b5edd207c
accepted_at_utc: 2026-11-19T08:10:30.166459+00:00
accepted_at_taipei: 2026-11-19T16:10:30.166459+08:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f2da-8434-7cc3-b744-1e6564da3f34
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: 945f00d2bcab5e68c24edc56b29be798aa5663b0d71780ec2dedd98369dfcbe1

## 研究成果

已核定 12 新全期帳、四個訓練前綴與六個固定對照。75% 目標未達，原 B0 保留。成果待精確來源 CI。

## 驗收與終態

completion_sha: 065c88fb85c984777972e91eb4beff47db7ba5a8
completed_at_taipei: 2026-11-19T16:27:18.670844+08:00
source_ci_run: 44487355345
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44487355345
source_ci_conclusion: success
source_ci_receipt_sha256: e22a07a8c4c16dac666c74cce41055f8fd667def1c3f780eb01204a86d8e5c2b
full_accounts_computed: 12
full_controls_reused: 6
independent_training_prefixes: 4
research_holdout_2026: SEALED
acceptance: PASS_STUDY_NO_QUALIFYING_STABLE_SLEEVE

原 C_AIStock_2 已交付完整帳與 2×2／時間／市場／容量對照。Plan A 75% 未達，B0 進攻池保持既有研究身分，兩池權重以先有合格穩定曲線為前提。本機 599 測試及 CI 通過，原 Writer 停止本工單寫入。
