# tw-add-native-sale-refill-20261122

003｜ADD 原賣單成交後的盤中補買

task_id: tw-add-native-sale-refill-20261122
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 54ab89544576c7d746fae89a04a924eafad52c5a
predecessor_task_id: tw-add-replacement-and-buy-allocation-20261121
predecessor_state_blob_sha: c29a18d451123cfdddd93569f22167d5c5baa6ed
predecessor_task_blob_sha: 819ea9c1b76c2cd16bf3a1b9e56e1280ce2cffdc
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

- 預計交付：以 2017–2025 同一初始資金連續回放 ADD 原版與盤中補買，完成先高後低／先低後高四組帳，交逐日買力漏斗、實際模型補買股數與金額、費後年化、終值、最大回撤、逐年對 0050 和可驗證的採納或收束結論。
- Roadmap 對應：003 Plan B 高投報研究。最新 ADD／011 為 87.573 倍、64.45% CAGR；前案換股及改分配無穩健增量，本單驗現金利用率與可成交改善能否直接縮小費後 CAGR 距離 75% 的研究差距，並逐年核 0050。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 1a67fd90212eb136e4014642c3516dd3ebbfbcc8
input_blob_sha: 1a67fd90212eb136e4014642c3516dd3ebbfbcc8
accepted_at: 2026-11-22T11:02:05+08:00
publication_sha: 56911209da6a9f0115b04a96f890cdb9e9365ae2
native_root_turn_id: 01a20133-6604-7d32-8500-cc8dabb18e8f
host_runtime_record_sha256: 673e240831be6f054bd726c2fd74cfb25bd31a4b7f3e0af07f52d346a2c4b47b
research_executed: true
ci: PASS_SOURCE_adcd28f0101ec3f28c5961fd0697c846358efdf3
runtime_plan_digest: ef3de8256fa5f557e8fdf335e28463264b321aa6bc1a15351979e4c053e5dc3d
input_path: RESULTS/tw-add-native-sale-refill-20261122/INPUT.md
task_path: RESULTS/tw-add-native-sale-refill-20261122/TASK.md
report_path: RESULTS/tw-add-native-sale-refill-20261122/REPORT.md

## 發布與接手

Roadmap Alignment PASS。原 [結案工單](../tw-add-replacement-and-buy-allocation-20261121/TASK.md) 記錄 Writer 停止及成果 `36c582b22c2cc58c4f3f36585dc741619cf36841`；其 [來源 CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44916457895) 通過。由原 C_AIStock_2 核對本資料夾固定 INPUT／STATE／TASK，真實受理後同步狀態。本研究使用獨立 RESULTS 入口。

## 研究執行與交付

已核對原 ADD／OHLC 舊帳和 0050／OHLC 舊帳，完成六個連續帳戶（四組策略加兩組基準）、逐筆補買與逐日買力漏斗。歷史初篩重現 836 日，模型實際補買分別為 OHLC 579 日、OLHC 521 日。原 ADD 保留，兩種盤中價序的費後年化均下降。2026 維持封存。

原 C_AIStock_2 沿同一執行緒執行。歷史初篩由既有助理重用完成。主 Writer 與助理皆實測 gpt-6.2-sol／high。599 項本機專案測試、7 項工單測試、套件驗證與全期對帳已通過。

- 分工及原生終態證據：[DELEGATION.json](DELEGATION.json)
- 逐日及逐筆驗證與來源指紋：[AUDIT.json](AUDIT.json)
- 研究結論：[REPORT.md](REPORT.md)

## 驗收與終態

completion_sha: adcd28f0101ec3f28c5961fd0697c846358efdf3
completed_at_taipei: 2026-11-22T11:19:08.586256+08:00
source_ci_run: 44979811208
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44979811208
source_ci_conclusion: success
source_ci_receipt_sha256: 4cc6f65ebb21d78af44110063b5d1f3ceb351110543b89d432494e7cca7a69d2
research_holdout_2026: SEALED
acceptance: PASS_FOUR_CELLS_CAUSAL_LEDGER_REJECT_REFILL_RETAIN_ADD

兩種盤中價序下，賣成後補買均使全期費後年化低於原 ADD。核回 836 日初篩與所有補買票資金時鐘，保留原 ADD。原 Writer 停止本工單寫入。
