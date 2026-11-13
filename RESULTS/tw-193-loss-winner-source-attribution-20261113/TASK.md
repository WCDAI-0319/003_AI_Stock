# tw-193-loss-winner-source-attribution-20261113

task_id: tw-193-loss-winner-source-attribution-20261113
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 6db9cba9beefdf853e36d5b00d27746483b09a30
predecessor_task_id: tw-193-winrate-loss-diagnosis-entry-exit-20261113
predecessor_state_blob_sha: 109fa3d7f43dcc0e43d23e775db94214a1fa1f6d
predecessor_task_blob_sha: 2a3c619c88ab934743b309c52d09ecce311fd65c
predecessor_writer_stopped: true
roadmap_reference_sha: 44137afd5dac824d5d84c53a0703937019b2bbcd
spec_reference_sha: 2dfcdf725c71e5d80131942d207d8359d8ff2cd6
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：拆解虧損與大贏家的買入來源／持倉週期，找出可以事前辨識的交集，交可核的勝率與複利取捨。
- **Roadmap 對應**：193／15檔研究基準勝率42.87%，前案進退場E／X／C未同時改善勝率和終值；本單直接分析交易來源與贏家保留。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 76da93ce301f51fb6dde2dac5d7e9adde8d9a426
accepted_input_blob_sha: 76da93ce301f51fb6dde2dac5d7e9adde8d9a426
completion_sha: 4c787a49ef861635958439202e6431e2cb3bf007
research_executed: true
ci: PASS_SOURCE_43406747148

## 使用者授權與範圍
使用者同意003下一步並明示「派工003 4」。復用已完成193／最多15檔、無每日15票基準及已結束1,052個持倉週期、829筆可用盤前特徵、前案E／X／C與Williams帳本；不重跑相同技術門檻或已完成帳。原C2唯一Writer。
## 歸因與交付
按實際買入來源（訊號池／進場與強勢再配置／持倉加碼等，以原欄位事實為準）、市場狀態、起始年與持倉週期交叉，核虧損、盈利與大贏家（事先明列門檻並同時交連續分布）。包含勝率／樣本數、中位與均值、盈虧比、已實現淨損益、曝險與費用；各欄無來源標UNKNOWN，不能捏造池來源。期末開倉分列，不以延遲出場或拆分週期灌高勝率。完整持倉淨貢獻核回帳，交年度及按初始本金與NAV適當分母之表；重疊原因不得重複加總。
事後結果只作描述；能做決策的特徵只用當時可得值，檢查樣本量、分年穩定、多重比較與倖存偏誤。對照基準的贏家與輸家，說明刪除某來源同時會損及哪些贏家及可能錯失資金；規劃意圖不等於成交。先交已測與未測覆蓋，避免重複A2/E1/警報及同門檻。如果證據足夠支持新規則，凍結少量事前可得假說，依需要完整2017–2025連續帳戶及容量／成本壓力配對，列勝率、中位數、CAGR、MDD、大贏家、現金與費用；無可信新機制就交可核負結論，不為跑帳湊數。普通處理自主完成，所有年份跑完再一起解決，保留正式模型不變。

## 執行、驗收及邊界
交REPORT及可核明細／來源和帳本hash；僅驗新增分析與必要測試，未執行CI明記。原C_AIStock_2沿原thread，接手前核本機在途、main、INPUT blob及來源；同步真實受理後工作；普通缺口及負例自主做完、驗收並推送，無需再等一般GO。本環境無法直接喚起原thread；Git發布不代表受理／開算。
2017–2025研究，2026封存；不改正式紙上帳本／排程／FREEZE／Champion、不付費、不下單；兩repo資料、費率、帳務與Writer不混用。
## 發布者檢查
Roadmap Alignment Gate: PASS；本單直接完成當前已授權研究需求，預計交付與Roadmap欄各一次且在首個二級標題前，手工檢查未執行本地publication-check。前案STATE／TASK均核停止，宿主即時狀態及配置UNKNOWN，原端核對；reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_CHECK；spawn_reason: NONE。L3/SOL_HIGH為請求，observed UNKNOWN；不自動升級。

## 原 C2 受理

原始對話 `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 在使用者 Do 回合於 `2026-11-13T18:00:25+08:00` 接受；核前案 COMPLETE／writer_stopped true、本機無相關Python研究在途及固定 INPUT blob `76da93ce301f51fb6dde2dac5d7e9adde8d9a426`。observed model／effort UNKNOWN；2017–2025研究，2026封存，正式帳本與排程不動。

## 本機歸因與驗收

原帳hash核對：1,052已結束、57未出清；3,302買票與1,109完整持倉逐票費用／損益守恆。第一筆買入可證強勢回收受益188筆79贏109輸，含4個>=20%贏家；其餘864筆372贏492輸，含50個>=20%贏家。前段強勢受益勝率32.93%對44.89%，後段49.06%對40.86%，方向相反；後來成為受益者屬事後存活條件，原始選股池來源UNKNOWN。沒有足夠穩定的事前機制，不新增帳戶；逐年5%分布、退出年淨損益、期末未實現及互斥曝險均已交。獨立驗證逐票／NAV／費稅／曝險／200個盤前樣本、570 repo測試與package PASS；來源CI #117 通過。2026封存及正式帳、排程不動。

## 正式結案

來源提交 `4c787a49ef861635958439202e6431e2cb3bf007`；[來源CI #117](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43406747148) PASS。原Writer完成並停止；無穩健事前候選，因此未新增回測。2026封存，正式帳本與排程未改。
