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

## 接球
前案已停止；原C_AIStock_2核宿主在途及固定INPUT後真受理。Git發布不是原生啟動，2026封存。

## 原 C2 受理

原始對話 `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 在使用者 Do 回合於 `2026-11-13T18:00:25+08:00` 接受；核前案 COMPLETE／writer_stopped true、本機無相關Python研究在途及固定 INPUT blob `76da93ce301f51fb6dde2dac5d7e9adde8d9a426`。observed model／effort UNKNOWN；2017–2025研究，2026封存，正式帳本與排程不動。

## 本機歸因與驗收

原帳hash核對：1,052已結束、57未出清；3,302買票與1,109完整持倉逐票費用／損益守恆。第一筆買入可證強勢回收受益188筆79贏109輸，含4個>=20%贏家；其餘864筆372贏492輸，含50個>=20%贏家。前段強勢受益勝率32.93%對44.89%，後段49.06%對40.86%，方向相反；後來成為受益者屬事後存活條件，原始選股池來源UNKNOWN。沒有足夠穩定的事前機制，不新增帳戶；逐年5%分布、退出年淨損益、期末未實現及互斥曝險均已交。獨立驗證逐票／NAV／費稅／曝險／200個盤前樣本、570 repo測試與package PASS；來源CI #117 通過。2026封存及正式帳、排程不動。

## 正式結案

來源提交 `4c787a49ef861635958439202e6431e2cb3bf007`；[來源CI #117](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43406747148) PASS。原Writer完成並停止；無穩健事前候選，因此未新增回測。2026封存，正式帳本與排程未改。
