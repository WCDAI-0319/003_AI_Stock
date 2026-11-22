# tw-add-signal-overlay-robustness-20261122

003｜同股訊號疊加、多指標與部位調整

task_id: tw-add-signal-overlay-robustness-20261122
repo: WCDAI-0319/003_AI_Stock
target_branch: main
task_type: research
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: a846d0e89ebf8f9e2a53bab572bb661b0454c084
predecessor_task_id: tw-add-native-sale-refill-20261122
predecessor_state_blob_sha: 3f7bbc06dbe24a98fdc46e3f7c965322ff3da1ba
predecessor_task_blob_sha: 99620caed554de3bf741929d8fcf1b6c4d61a2d0
predecessor_writer_stopped: true
pending_paper_task_id: tw-add-full-paper-restatement-and-2026-pk-20261122
pending_paper_input_blob_sha: 1f124f8f92f8fa866c3dc00397e4522e1fea1832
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
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
input_path: RESULTS/tw-add-signal-overlay-robustness-20261122/INPUT.md
state_path: RESULTS/tw-add-signal-overlay-robustness-20261122/STATE.md
task_path: RESULTS/tw-add-signal-overlay-robustness-20261122/TASK.md
report_path: RESULTS/tw-add-signal-overlay-robustness-20261122/REPORT.md

- 預計交付：完成訊號先後 × 指標家族 × 加碼／停加碼／減碼／提早退出的四臂費後驗證。交最佳與負結果各有可重播帳，並列 CAGR、期末倍率、最大回撤、完整平倉勝率與分母、逐年對 0050、與可採用或淘汰的規則。
- Roadmap 對應：003 C1 Plan B 的高投報及交易品質研究。原 ADD／011 已凍結，前案確認盤中補買無穩健增量，前兩輪同股訊號只覆蓋部分時間與條件。本單判定同股訊號是否改善部位調整，以及報酬、回撤、勝率的取捨。

input_blob_sha: 5802667ab7ce3a941a243c2c1563f9dd165a00cc
publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_COMPLETED
native_handoff_status: ORIGINAL_THREAD_DIRECTED_JOB_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 5802667ab7ce3a941a243c2c1563f9dd165a00cc
accepted_at: 2026-11-22T20:26:32+08:00
publication_sha: 24018a70bd94155b1f54af85c83f54d0084528cf
native_root_turn_id: 01a20337-f885-74a0-a85a-c8aafb0b3018
host_runtime_record_sha256: dd54f986438204e9c3c1b42da4dfc058d6a60ed10fc280b028d8da285fbe4aaa
observed_main_model: gpt-6.2-sol
observed_main_effort: high
completion_sha: dae3dffffe2ae74ed1b5f98cbd8deb32c972b5c7
ci: PASS_SOURCE_dae3dffffe2ae74ed1b5f98cbd8deb32c972b5c7
local_003_status: VERIFIED_21_WALLETS
coordinator_002_standardized_events: ADMITTED_AND_VERIFIED
research_holdout_2026: SEALED

## 受理及順序

沿原 C_AIStock_2 單一執行緒。歷史研究前單已完成、停止寫入。另有紙上回算待受理，原 C2 可按實際就緒度單線接手兩案。若原 C2 已在處理紙上回算，先完成或安全暫停該回合，再受理此單。紙上帳本由原 21:00 Writer 負責；紙上資料傳輸被卡時，本單的歷史研究可獨立推進。接手後先同步本單與固定 INPUT 的真實受理到本 RESULTS，實際配置依原生回執。

## 驗收

先報單因子與時序，接續跑部位改動與少數有增量的交互，到有可覆核的候選或完整負結果才結案。費後報酬、最大回撤、完整平倉勝率同表。以收益／回撤／勝率的取捨解讀，顯示逐年勝 0050 的影響。詳細研究矩陣、證據與交付位置見 [固定 INPUT](INPUT.md) · [STATE](STATE.md)。

[已完成的盤中補買研究](../tw-add-native-sale-refill-20261122/REPORT.md) · [既有紙上回算工單](../tw-add-full-paper-restatement-and-2026-pk-20261122/TASK.md) · [原 ADD 基準](../tw-b0-return-verification-and-improvement-20261121/REPORT.md)

第一階段紀錄：原 C2 完成六個自有訊號、21 帳、7,714 筆原生意圖、錯期／同額對照及費稅壓力。保留原 ADD，002 兩臂仍缺正式標準化事件。原紙上工單獨立。 [報告](REPORT.md)

partial_deliverable_sha: 6b18eb096a870f83f8c00f4d792d3da4217b93b9
previous_source_ci_run: 45023343193
previous_blocked_scope: COORDINATOR_002_NORMALIZED_EVENTS_AND_COVERAGE
原 C2 已完成獨立 003 階段、停止本工單寫入，保留兩個 002 比較臂的 UNKNOWN。

## 原 C2 續接同股交叉驗證

resumed_at: 2026-11-22T21:21:13+08:00
resumed_native_turn_id: 01a2036a-1510-7fe3-95d2-746c1ba7c802
resumed_host_sha256: a003086f87e6e6234bc01061d1eebd72b3a44e01703430182cd70e66e691bcb6
accepted_mapping_digest: b7a1cc8cde264b4561bfe50376d88fbdd94c374f29b895a75f5e61a31aa13f3e

依本回合使用者授權，先複驗既定 +5% 持股增購、同額對照，再測原停加碼家族的小劑量 −5% 增購與同額對照。沿同一固定 INPUT，保存前輪受理與成果。只用協調端通過範圍和指紋核對的標準化事件。

source_ci_run: 45028973031
cross_replay_status: VERIFIED_32_CROSS_WALLETS_AND_ADD
strategy_adoption: KEEP_FROZEN_ADD_011

原 C2 已完成固定 INPUT 可比較範圍與本回合嚴格 ±5% 驗證，停止本研究工單寫入。事件的精確盤中時鐘與輸出母體以外的 002 事件仍為 UNKNOWN。2026 封存。

[交叉報告](CROSS_REPORT.md) · [來源 CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/45028973031)
