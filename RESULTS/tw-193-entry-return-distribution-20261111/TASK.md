# tw-193-entry-return-distribution-20261111

task_id: tw-193-entry-return-distribution-20261111
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
publication_status: PUBLISHED_AND_ADMITTED
native_codex_started: true
native_routing_status: ADMITTED
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
historical_account: c7c57a57e07f1034009d8d13
source_head_sha: 6068de7a1b6edb922943d6f8dee1b9313d7add05
related_issue: https://github.com/WCDAI-0319/003_AI_Stock/issues/1
status: COMPLETE
writer: C_AIStock_2
writer_stopped: true
completion_sha: 137be77ac7955948cb8267eee71b985bd3b99640

- 預計交付：193 倍策略 2017–2025 每筆進場報酬逐年分布、逐筆明細、可配對與未知分母、權益和費用假設、核帳及可重播證據。
- Roadmap 對應：C1 已保存模型帳本的績效與持股路徑分析；使用者直接要求逐年拆解進場後表現，復用已完成歷史資料。

發布者判定 PASS。使用者明確要求直接研究已保存 193 版逐筆進場績效。原紙上任務持續等待 21:00 自然排程驗收，兩項成果與寫入範圍可分離；此次以獨立同目錄 INPUT／STATE／TASK 發布，保留既有中央工作身分。原 C2 若確認可安全接手，即依原生回執在本單執行，不等待既有自然排程結果。

## 執行

歷史帳本 RESULT 目錄為 `RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13`，identity original_A_strong_recycle、2017–2025、OHLC、初始 100 萬、單邊 35 bps。重用原本已存 fills、holdings、來源與公司行動，核對帳本、權益及日序，不重跑原策略。已初查成交 8,014 筆；簡單買賣股數配對有 81 次缺口，應重核時序與權益，未知不補零。

以每次買入為 lot，預先定義 FIFO、費用與分批賣出分攤、公司行動與股息處理，依進場年歸類。已完整出場 lot 的淨報酬主表逐年列筆數、勝率、中位數、平均及負報酬、0–10%、10–30%、30–50%、50–100%、100% 以上的筆數／比例與持有天數。對未出清另列期末估值，無法配對另列數量及原因；分母需守恆。現有資料不足以認證股利及配股時，報告可確定部分與明確限制。

核對股數、成本、費用、分批交易、分割和權益案例，保存逐筆明細、年度表、核帳、可重播入口、資料身分及測試回執。交報告並推送遠端讀回。必要時先交可核部分及具體缺口。不得改原策略、帳本、紙上 Excel 或排程，不宣稱是真實券商績效。一般處理自行決策。

## 接手

原 C_AIStock_2 為唯一預定 Writer。核原 thread 執行狀態及既有範圍，避免與其他寫入衝突；本單只寫本目錄及必要的新研究程式、測試／索引。發布不代表原生接手，實際受理時記真實執行身分及回執。

## 原生受理

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 以使用者本回合 `01a1ca2e-d81c-70d0-b77f-ea993dc46735` 原生接手；INPUT blob `682bc5e81b863f57c207e9d5e7299d2407c12a2a`，不修改既有紙上工單。

## 研究成果與核帳

按已存 193 帳本與原 panel `81e43d5c…` 先套同日合成權益係數、再按原票事件時序 FIFO。3,470 進場 lot：3,394 已出場、76 期末未出清、模型配對未知0；4,544 賣票無缺口，逐日持股0差異，逐股損益最大誤差 0.000000026 元。逐年及 ≥5% 每5%級距、逐筆 lot／賣票分配、來源hash、重播與4項測試見 [REPORT](REPORT.md)。合成報酬單位不可當實股權益，3,470 筆權益均未認證，歷史費率維持雙邊各35bps。原策略、原紙上帳本及排程均未修改。

## 完成與驗收

成果 source `137be77ac7955948cb8267eee71b985bd3b99640` 已推送並讀回；GitHub CI #97 成功：https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43006290047。本機 570 項 Repo 測試、4 項逐筆核帳測試、封存身分檢查與六項產物重播一致均通過。終態以本研究交付為範圍；真實公司權益仍 UNKNOWN，不冒稱實股績效。原 Writer 已停止。
