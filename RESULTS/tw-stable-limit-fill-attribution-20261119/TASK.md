# tw-stable-limit-fill-attribution-20261119｜穩定池未觸限價的機會與可成交性驗證

task_id: tw-stable-limit-fill-attribution-20261119
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 026ffabf9c790196c5c293aa2e76a65ed81014c4
predecessor_task_id: tw-stable-sleeve-architecture-20261119
predecessor_state_blob_sha: 6e420a43d54bd1c3588d55a53b5dda3333d03b5a
predecessor_task_blob_sha: be9fb2c80f261c6b6feeb9e1aef8d92c06ab7c7f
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

- **預計交付**：交付去重後的進場機會帳、同一訊號的未成交收益診斷、同一 011 假設的有限限價反事實，以及偏重選股品質或委託價的判定；負結果可驗收。
- **Roadmap 對應**：承接穩定版獨立研究與 Plan A/B。前案 C／011 有 3,839 個空手送單股日，其中至少 3,397 個未觸原限價；本單直接驗收穩定核心低複利是否主要來自入場執行，已保存 B0 保持固定。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: d29c1ee16a3d398f266d89bad6f57ddc6d395044
research_executed: true
ci: PASS_SOURCE_7db8e127c20c5fc0591f9bc89c556ecbe7ca56a7
input_path: RESULTS/tw-stable-limit-fill-attribution-20261119/INPUT.md
task_path: RESULTS/tw-stable-limit-fill-attribution-20261119/TASK.md
report_path: RESULTS/tw-stable-limit-fill-attribution-20261119/REPORT.md

## 發布與接手

Roadmap Alignment PASS。由使用者在 2026-11-19 明示派工 all next。已核[前案 TASK](../tw-stable-sleeve-architecture-20261119/TASK.md)及[STATE](../tw-stable-sleeve-architecture-20261119/STATE.md)已結案停寫，本單直接提供上列可驗收研究。由原 C_AIStock_2 依現行派工規範核固定 INPUT、原生回執與同一工作範圍。允許讀本 repo 既有成果和合法必要來源，寫入限本工單成果、必要研究程式及其測試和生命週期回執。受理前不計為研究已啟動。

## 研究與驗收

1. 復用 [前案逐次進場與票據](../tw-stable-sleeve-architecture-20261119/REPORT.md) 及同窗資料，固定 C 原策略、C／011、B0／011、同成本 0050，各自保持身份。把重複掛單合併成可重現的零持股機會段，按首次可證訊號保留名額/買力、實際限價、停牌或資料缺失、滑價後可觸、容量及其他原因。缺正式撮合證據保持 UNKNOWN；區別「原始低價沒觸」與「原始有觸，滑價或容量模擬未成」，並記未成首日與後來成交的差異。
2. 先看同年、市況、排名區間及流動性下，首次成交／未觸價／有觸未成等組的 5／10／20 日可核收益、勝率、尾端及缺失；全部使用相同事前起算和同口徑價，事件日僅作診斷，價路跨未核權益事件留未知。另以同步同類 0050 比較，避免把普漲當成選股優勢。固定早段 2017–2021 查覆蓋及確認規則，2022–2025 保留作後段檢驗，2026 封存。
3. 針對 C／011 跑小型配對實驗：原限價與原限價提高一個合法跳動單位（只改首次買進限價，仍維持既有盤前防追價規則與可交易上限）；若整合允許，另做事前設上限的開盤成交敏感度，明標代理及用途。固定同一 10 bps、兩道 5% 容量、費稅、T+2、買力、出場與選股。價格未觸仍不算成交，留買力排擠及換手。交配對的新增成交數、成交後費後完整持倉勝率、CAGR、MDD、曝險及 0050 差距；把僅選股樣本的事後診斷和完整帳的交易反事實分清楚。若新成交沒有提升後段淨效益，回到穩定核心訊號。若有用，留研究候選及可觀測限制。
4. 未授權買賣，不改紙上或主線 193/B0、資料封存、正式帳本／排程、FREEZE／Champion／LIVE。不重掃成交量 1%／5%／10% 或用本次負結果重跑所有原案。等有可驗證的獨立穩定曲線才進兩池配權。

## 原生受理

publication_sha: 8ead6eb98bb3bf778d064cdb4633e00a58bcba92
accepted_at_utc: 2026-11-19T12:11:28.780144+00:00
accepted_at_taipei: 2026-11-19T20:11:28.780144+08:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f3b7-272e-7dd1-87bb-a69b95c40474
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: 4e92b9f61ce6d5a04cd7df630c5b7a61cc25a7b207608843ad556cedafeab5b3

## 實際分工與驗證

| 執行 | 工作 | 證據 |
|---|---|---|
| 原生復用 baseline_entry_funnel | 獨立生成 C／011 去重機會及配對診斷，限本工單分配檔案 | OPPORTUNITY_AUDIT.json、DELEGATION.json，宿主證實同回合 6.2-sol/high |
| 原 C_AIStock_2 | 鎖定診斷口徑、重現原限價、上移下一合法 tick、舊 B0／0050 只讀復用，唯一執行新連續帳 | EXECUTION_AUDIT.json、ACCOUNT_COMPARISON.csv、逐票及配對 |
| 原 C_AIStock_2 | 獨立勾稽名額、價格、資金、T+2、費稅、容量、現金及 NAV，整合成果 | REPORT.md。後段未支持採加價，回到選股與訊號。 |

## 驗收與終態

completion_sha: 7db8e127c20c5fc0591f9bc89c556ecbe7ca56a7
completed_at_taipei: 2026-11-19T20:25:35.046699+08:00
source_ci_run: 44523230105
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44523230105
source_ci_conclusion: success
source_ci_receipt_sha256: 7e031c797bc405fbf49e08e77047d676d38b285c15eadfc0543ced9d09af077a
research_holdout_2026: SEALED
acceptance: PASS_STUDY_RETAIN_ORIGINAL_LIMIT_AND_RETURN_TO_SIGNALS

原 C_AIStock_2 已交付 644 段機會、配對價路與同一 011 的原限價和加一 tick 完整帳。加價未改善後段淨效益，B0 保持固定。599 項本機測試與成果來源 CI 通過，原 Writer 停止本工單寫入。
