# 任務狀態

task_id: tw-193-winrate-dynamic-multidirection-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 2a6e5c2092d63c7b0699296a1a1eb55bff1e6e07
predecessor_task_id: tw-193-winner-loser-entry-features-20261112
predecessor_completion_sha: 60f180720145768db27350272fc5749a858ebda5
historical_account: c7c57a57e07f1034009d8d13
research_window: 2017-2025
research_budget_twd: 0

publication_status: PUBLISHED_AND_ADMITTED
native_codex_started: true
native_routing_status: ADMITTED
status: COMPLETE
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: d8de8ffd121861fc685123d49aee1b8a961a1028
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_turn_id: 01a1cdc0-25e1-7d70-be0f-581fedfb2ade
research_executed: true
completion_sha: ea18b7061102a3cca596ed1a8dc3e5416e88d4e8
ci: PASS_SOURCE_ea18b7061102a3cca596ed1a8dc3e5416e88d4e8

研究計算、來源提交與 CI 驗收完成。

## 原生受理

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 以使用者本回合 `01a1cdc0-25e1-7d70-be0f-581fedfb2ade` 原生接手；INPUT blob `d8de8ffd121861fc685123d49aee1b8a961a1028`。前案已完成；紙上帳本與排程不作修改。

## 研究成果與本機驗收

事前固定 A1／A2 與 E1，以同一原始帳務完整重跑及比較原帳；原帳逐日 NAV 最大差 2.98e-8 元。三候選各依已平倉完整週期、原版與候選各自的逐票 FIFO、持股和股票貢獻核帳，含 OLHC 路徑及雙邊各 50bps 壓力比較；多方向矩陣、成熟標籤及資料代理限制見 REPORT。原版／A1／A2／E1 終值分別 193.09／114.40／52.66／183.70 倍；已平倉週期勝率 41.69%／40.43%／43.21%／39.49%。未宣稱取得同時改善勝率及終值的候選。5 項研究專項測試、570 項 Repo 測試及 package PASS；來源 CI 已通過。

## 來源提交與驗收紀錄

研究來源提交 `ea18b7061102a3cca596ed1a8dc3e5416e88d4e8`；[GitHub CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43148188998) 通過。CI 執行 Repo 標準檢查；依賴本機來源的研究專項核驗、逐日核帳與候選回放另於本機通過，不能稱 CI 已重跑完整歷史研究。
