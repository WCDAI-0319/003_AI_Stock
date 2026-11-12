# 193 成交容量研究狀態

task_id: tw-193-executable-capacity-realistic-fills-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: aa30bb1d696e355a18ca240312ba41867c848465
predecessor_task_id: tw-193-validation-and-trade-quality-20261112
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_state_blob_sha: 208228fcf94b545928112b9172c348ec79452836
predecessor_task_blob_sha: 17f1216f5ff4f2664a9a1483d6135bcdd29a0eee
predecessor_research_sha: ac7f9ec3435e91d39b38536fb1cc5f5b1c1fe9cc
predecessor_completion_sha: aa30bb1d696e355a18ca240312ba41867c848465
predecessor_ci_run_id: 43157486957
roadmap_reference_sha: 8fdef20ea614ce886df86ae7b01dd9349fa75f1b
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
reuse_decision: ORIGINAL_C2_ONLY_PENDING_NATIVE_RECEIPT
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
roadmap_alignment_publisher_review: PASS_CAPACITY_MATERIALITY_TO_EXECUTABLE_LEDGER

publication_status: PUBLISHED_AND_ADMITTED
native_codex_started: true
native_routing_status: ADMITTED
status: COMPLETE
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 641e49e50a856609954ab792f8a43d7efc8ec90b
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_turn_id: 01a1ce5e-7347-7d93-bb69-66c74b32bd15
research_executed: true
completion_sha: 0bbd7ef596ba0fa18373e591e26d306efc1c691b
ci: PASS_SOURCE_43168117720

發布時前案已完成且停止；本單其後已由原 C2 受理並完成。既有紙上帳本及自動化沿原身份維護。

## 原生受理

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 以本使用者回合 `01a1ce5e-7347-7d93-bb69-66c74b32bd15` 原生接手；固定 INPUT blob `641e49e50a856609954ab792f8a43d7efc8ec90b`。前案 blob 與已停止狀態核對一致；本單單Writer計算，紙上帳戶及排程不動。

## 本機研究與驗收

證交所STOCK_DAY四份月資料對齊五個超量案例，原檔成交股數與OHLC全部相符；真實股數映射及零股／時段量未知。完成26個v2連續帳戶，盤前量均只讀前一日及更早，局部成交、三種價格／零股假設、資金規模和已交割／同日淨額買力分列；D1/D2為事後單因素定位，非選優。原版100萬M為568.74倍，但零股、價格及權益假設主導，不列實盤績效。高曝險2461／2543／6658股數與現金代理及來源限制另報；真實股利與券商接單仍未知。4項獨立驗證、570項 repo 測試及 package PASS；來源提交 GitHub CI PASS。

## 來源研究與驗收

來源研究提交 `0bbd7ef596ba0fa18373e591e26d306efc1c691b`，GitHub 標準測試 [PASS](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43168117720)。本機另對 26 個情境進行獨立核帳；標準 CI 不等同逐筆真實成交驗證。真實權益股數對應、盤中排隊、券商接單及個人費率仍未知。
