# tw-stable-revenue-availability-20261120｜以當時可得的月營收驗證穩定池

task_id: tw-stable-revenue-availability-20261120
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: d1f248e5f176d4e26572ede71d4474d06fdea17f
predecessor_task_id: tw-stable-slots-and-entry-longrun-20261120
predecessor_state_blob_sha: 8e048ac2ca59bb875afc0384179a0df71a3e3364
predecessor_task_blob_sha: 2408022b2e30e450c597cd92185f9bb0470f07d1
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

- **預計交付**：交歷史首發／更正時間、可用覆蓋與缺口，以及原價格策略和加入及時營收後的同條件比較。可用且有增量時完成全期費後帳，否則交可重現的淘汰結論。
- **Roadmap 對應**：Plan A 獨立穩定池的勝率與交易中位數驗收。上一輪價格較早進場沒有改善勝率，直接檢驗當時可得的基本面訊號有無增量，193 B0 留在 Plan B。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 693eb21153bf40f762cd48c088314c5afb5e51b2
research_executed: true
ci: PASS_SOURCE_f7693b4d21cc0106e5bd17e884afd0bb33cd6891
input_path: RESULTS/tw-stable-revenue-availability-20261120/INPUT.md
task_path: RESULTS/tw-stable-revenue-availability-20261120/TASK.md
report_path: RESULTS/tw-stable-revenue-availability-20261120/REPORT.md

## 發布與接手

使用者於 2026-11-20 台北時間授權派工。Roadmap Alignment PASS，依上列驗收與[前案工單](../tw-stable-slots-and-entry-longrun-20261120/TASK.md)。復用唯一原 C_AIStock_2。遠端已證前案停止；原生查詢未回傳，等待本單實際接手。原執行緒先核 main、固定 INPUT blob、同名 TASK 與 STATE，再同步真實受理、記回合和實際模型。研究單發布與接手回執分開。

## 研究與驗收

前案 [固定 011 的名額與較早進場完整帳](../tw-stable-slots-and-entry-longrun-20261120/REPORT.md) 已驗收，名額及價格早訊均未得到可配權的穩定池。這次沿原 eligible universe 查官方歷史月營收，復用已驗證來源與快照，核對「第一版實際公開時間」及更正的生效時間，列版本與來源證據。期末、法定申報期限、現在下載時間均不能當首發；缺值標 UNKNOWN，日內時刻不明時僅在有證據的保守下一個可交易時點使用。交年份與產業覆蓋，另查同樣本和完整母體的選擇偏差。

只測原價格訊號與固定價格＋可用月營收，名單、退出、與已核 011 成交、單邊 35 bps、T+2、整零股、15 檔等口徑一致。2017–2021 定義凍結，2022–2025 鎖定檢驗並標示已觀察過。列輸家降低與贏家保留、早進場追高差異、按年份與產業分層及同資料覆蓋對照。訊號可用且跨期有實質增量時，同一工單直接做到 2017–2025 連續費後帳，對照價格基準、193 B0 與 0050，報費後完整持有勝率及筆數、75% 目標差距、交易中位數、CAGR、回撤、終值、曝險、成本與逐年結果。若首發證據或增量不足，交可重現的覆蓋／偏差或負結果，沿用已驗證基準，不升格。

固定 INPUT 僅從本工單目錄讀取，中央紙上試跑入口、21:00 排程、正式帳與兩池配權都不動。可寫範圍為本工單目錄、必要隔離研究程式／測試及既有研究進度入口；使用既有免費合法資料，2026 封存。原 C2 同單同步 RUNNING 後，完成來源 SHA、實際主模型回執、測試、對應 CI 與停寫；普通 checkpoint 和可復原錯誤自行完成。

## 原生受理

publication_sha: a3e450c0c57c60ae35f074b84d171d4faadc39dd
accepted_at_utc: 2026-11-20T08:05:30.032520+00:00
accepted_at_taipei: 2026-11-20T16:05:30.032520+08:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f7fb-cad4-7122-a2ce-412c59db23ef
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: a6774a71275ee76ac80002032f8b71e0721e6c0fae0454f48863b3dd40458c8a

## 研究成果與待驗來源 CI

驗收為可重現的覆蓋負結論。當時可證的月營收年增資料只覆蓋原 C 644 段首次入選中的 4 段，後段 222 段中的 1 段。可辨識的結清完整持倉為零，完整新帳驗收門檻未觸發。舊 C、193 B0 與 0050 費後帳身分保留。

| 工作 | 執行、分配與驗收 |
| --- | --- |
| 公布版本與更正 | 復用原 /root/baseline_entry_funnel 的同一原生配置。完成官方 11 項探針，宿主觀測 Sol 6.2 high，主 Writer 驗收。 |
| 母體覆蓋與同樣本 | 原 C_AIStock_2 維持單一 Writer，捕捉 19 日／18 組限期公告，整合官方例證與 63 份產業截面；固定規則的歷史資料及比較輸出已重現。 |

[研究報告](REPORT.md) · [官方來源](OFFICIAL_SOURCE_NOTES.md) · [覆蓋稽核](COVERAGE_AUDIT.json) · [原生分工](DELEGATION.json)

## 驗收與終態

completion_sha: f7693b4d21cc0106e5bd17e884afd0bb33cd6891
completed_at_taipei: 2026-11-20T16:30:01.775661+08:00
source_ci_run: 44702563473
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44702563473
source_ci_conclusion: success
source_ci_receipt_sha256: c124bfc8c33604da32c67e111b546e69090abc07898c3809aa3066c4fb2e3e96
research_holdout_2026: SEALED
acceptance: PASS_COVERAGE_AUDIT_INSUFFICIENT_FOR_PAIRED_PORTFOLIO

交付官方版本／更正證據、逐年與產業覆蓋、原價格與固定營收閘門的同樣本比較。已知原候選 4／644 段、後段 1／222 段，結清持倉沒有可比樣本，裁定保留原 C 與 193 B0。原 Writer 停止本工單寫入。
