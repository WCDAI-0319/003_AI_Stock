# tw-stable-sector-pullback-20261120｜強產業內的回檔與上漲買點

task_id: tw-stable-sector-pullback-20261120
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 5d62fd6b0998bfbc68943a4ea3a5572389745d22
predecessor_task_id: tw-stable-revenue-availability-20261120
predecessor_state_blob_sha: cce39a1297816f04d647862924caaa8fd41db46c
predecessor_task_blob_sha: 89592a7a443303a815d991a4aa15cb3cbcb4dba5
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
observed_main_effort: xhigh
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：交可交易歷史產業身份的覆蓋、四組同日比較、費後效果及樣本穩定性；符合條件則完成 011 連續帳與保留／淘汰建議。
- **Roadmap 對應**：Plan A 獨立穩定池的 75% 完整持倉費後勝率及交易中位數。此前早進場、名額修正未達標，月營收只覆蓋 4／644 次；用當時可得產業及價格測新的買點。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 185eba38f786532d18d5c00481f5e5fa9759ea94
research_executed: true
ci: PASS_SOURCE_e0a1dc0263141b776933b0a3aa60bb499a8c645d
input_path: RESULTS/tw-stable-sector-pullback-20261120/INPUT.md
task_path: RESULTS/tw-stable-sector-pullback-20261120/TASK.md
report_path: RESULTS/tw-stable-sector-pullback-20261120/REPORT.md

## 發布與接手

依 2026-11-20 使用者授權派原 C_AIStock_2 至明確 checkpoint。Roadmap Alignment PASS，前案範圍與終態見[原工單](../tw-stable-revenue-availability-20261120/TASK.md)。先核本單固定 INPUT、STATE、TASK 和原執行緒受理回執，按 repo 程序接手。

## 驗收與研究

先核歷史時點可證的市場／產業歸屬及變更日、樣本流失與逐年覆蓋。可用者先跑，不用現在的成分回填。復用既有產業快照、價格、權益與 011 執行引擎，辨明僅供事後歸類的來源。把完整的當時可交易母體按「強產業／普通產業」×「個股短線回檔／已上漲」分四格。先寫下當時可用的強弱與回檔定義、持有窗及分期，產業強度排除該股自我貢獻或量化其影響。先確定不是原 C、E、相對強勢或美股門檻的重複。使用同日、流動性與中期趨勢相近的對照及一致進出場規則；比較強產業內回檔相對上漲及此差距與普通產業的差。分年、分產業、樣本及日期群聚、費後中位數、勝率、尾端損失和錯過大贏家分報。缺足夠成交通路時，價格診斷與完整平倉勝率分開。

2017–2021 定義並凍結，再作 2022–2025 已知歷史分期核對。跨期有一致且不由極少股／日導出的費後效果時，在同單跑同本金、同買力、費稅／滑價／容量／15 檔口徑一致的 011 連續帳。和原 C、193 B0／011、0050 比較交易勝率與中位數、CAGR、終值、MDD、曝險及樣本。若訊號無優勢交淘汰原因；來源不足則給出可驗區間、覆蓋偏差及哪種資料會改判。不得降低 75% 目標來把候選稱為通過。193 B0 僅作進攻對照，本單不做兩池配權。獨立研究目錄、必要研究程式與測試是寫入範圍；中央紙上單和 21:00 正式帳不動。

本單只用合法免費的 2017–2025 歷史研究資料，2026 封存。原 C_AIStock_2 為唯一 Writer。在同單處理可復原錯誤、負結果與所有獨立可行項目，做到本案明確的研究 checkpoint，在報告交原因、與目標差距和單一下一步建議。正式策略、帳戶、排程、股票名單與交易授權保持原設定。依原程序記錄受理、實際模型、成果提交、對應 CI 及停止事件。

## 原生受理

publication_sha: 2bb0de0b9655462bb2f22963b6373ba59191f676
accepted_at_utc: 2026-11-20T09:09:36.528012+00:00
accepted_at_taipei: 2026-11-20T17:09:36.528012+08:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f836-1ea0-7c33-b03e-72864456eae4
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: 3abb69a14fe48f85c3a64a5991443a4d6ca9bd4cd4fb1f5545ee6cdf39eeade5

工單請求 Sol 6.2 high，原執行緒宿主實際顯示 Sol 6.2 xhigh。兩者各依原證據記錄。

## 交付驗證及待精確來源 CI

已核九份官方公告的 155 筆改類。原 C 有 1,331 個可證股日，最多同時具 3 個合格產業參照，沒有可組成的官方四格。事後快照提供 7,398 組完整 T+10 價格診斷。強產業回檔的後段日期等權配對差 −0.13 個百分點，區塊重抽區間跨零。

| 分工 | 證據 |
| --- | --- |
| 產業來源／改類 | 復用原 /root/baseline_entry_funnel，宿主同回合驗證 Sol 6.2 high，已核動態分類反例與官方事件。 |
| 配對與裁定 | 原 C_AIStock_2 唯一 Writer，原請求 Sol 6.2 high，宿主觀察 Sol 6.2 xhigh。凍結配對、價格成本及資料時鐘，已重現。 |

[研究報告](REPORT.md) · [來源查核](SECTOR_SOURCE_NOTES.md) · [研究稽核](STUDY_AUDIT.json) · [分工回執](DELEGATION.json)

## 驗收與終態

completion_sha: e0a1dc0263141b776933b0a3aa60bb499a8c645d
completed_at_taipei: 2026-11-20T17:25:01.003801+08:00
source_ci_run: 44709989692
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44709989692
source_ci_conclusion: success
source_ci_receipt_sha256: cca019ba6b6720c1c3647d91494c1b05a3fdcb58bce29c7e68574b188e5d5171
research_holdout_2026: SEALED
acceptance: PASS_DATED_MEMBERSHIP_AUDIT_AND_NEGATIVE_PROXY_CHECKPOINT

交付 155 筆官方有效分類事件、兩種身份逐年覆蓋及四格事後價格比較。原 C 有 1,331 個官方可證股日，無完整四格。事後樣本後段第 10 日回檔差 −0.13 點，未觸發新連續帳。保留原 C 與 193 B0。原 Writer 停止本工單寫入。
