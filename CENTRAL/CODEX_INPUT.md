# C1 雙目標差距與2026落後來源

task_id: c1-dual-target-gap-20261021
repo: WCDAI-0319/003_AI_Stock
status: PUBLISHED_NOT_ADMITTED
base_sha: f58fa2c6f0900d72919dd3c39a545fb403804f3a
decision_source_sha: f58fa2c6f0900d72919dd3c39a545fb403804f3a
executor: 原C_AIStock_1；唯一正式Writer／共享資料處理者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/c1-dual-target-gap-20261021/TASK.md
report_path: RESULTS/c1-dual-target-gap-20261021/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 固定候選及既有帳戶下的比較、持倉損益／成本與資金歸因，涉及PIT及帳務；不是新架構設計。
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
before_input_blob_sha: bb66dee9e3c5e942239877486a44890b22c81aaf
before_state_blob_sha: e20f51031e9032935c54dfd0e58fae283b0ec11a

## 目標與授權

使用者本對話先指示更新SPEC，新增「2026同口徑報酬高於0050」目標，重新確認Roadmap後明確指示「派工吧」。
依固定版本f58fa2c6f0900d72919dd3c39a545fb403804f3a的SPEC／ROADMAP執行本次比較與機制診斷；本包不改策略、不新增策略回測，不自動啟動後續新規則。
前案c1-state-transition-attribution-20261020已COMPLETE／writer_stopped=true，source1aaa6e9abd6ba552f400607018c0b44b3102ac18；其TASK／REPORT／CI原位保留。

## 固定範圍

1. 從RESEARCH_INDEX定位三套RISK_probe／risk_quota6／risk_quota6_original，各原F0與X_local，以及同成本0050的既有結果。核對receipt、版本、期間／日曆、成本及帳戶身份；主比較單邊35bps含總摩擦、Preopen、原OHLC，2017–2025與2026fresh帳戶分列。25／10bps及其他策略身份只引用既有敏感度，不混作主目標。
2. 先整理兩期目標表：歷史倍數／CAGR／嚴格勝0050年數／MDD；2026同起訖策略與0050報酬、差額百分點、資料截止、是否達標。既有缺值保持缺口，不新算帳戶補表。2026已曝光且不完整年度，不稱新OOS或全年成果。
3. 先讀既有2024／2026、現金／成交及最新時序歸因，列已回答與尚缺的證據，只補差異。從已保存2026帳戶明細分析選股／持倉貢獻與權重、現金／曝險、退出再進場與執行成本交互。不得將差額一律歸因未成交、現金或訊號延遲；不能把時序事件報酬相加為可追回alpha。
4. 只從保存產物做一次共享診斷。損益／費用／現金使用明確分母與恒等式；能對回NAV的金額歸因與描述性關聯分開。只有具備可核標籤才分析產業／風格，不憑股名猜分類。不強行製造互斥分解；無可識別證據即UNKNOWN。
5. 比較F0與X_local的歷史增益、2026代價及共同薄弱處，避免只根據歷史9/9宣布優勝。若來源不足，列精確缺檔／缺trace與最小補證方式；不為補缺重跑COMPLETE或任意取raw。

## 交付與停止

一份REPORT＋同TASK必要執行／驗證紀錄，含：
- 六固定候選與0050的雙目標表及同口徑證據引用。
- 既有結論／新增診斷／未知缺口，候選×機制簡短矩陣。
- 可對帳的主要差額來源、集中／少數事件影響、交互與不可相加限制。
- 最多一項有證據的後續單機制建議，說明歷史代價、2026選擇偏誤及需要的最小實驗；證據不足可明確不建議新規則。只交建議，不直接實作或回測。
- 必要受影響合成／保存產物核對及適用source CI；沒有新程式則做一次口徑／來源／連結一致性，不為文書新增全測或研究。
主Agent維持L3，子工作依既有Planner／OR規則按可驗收工作包分級，適任既有helper優先；共享資料一位處理、同級小項合包。主Agent不默默升級，L6封印；唯一配置Jev略過。實際runtime／token缺證記一次UNKNOWN，不加新遙測框架。
帳務／PIT／盤前15實際票及原假設不改；不新增wallet／simulation／account replay／feature build／2026帳戶／年份特例／門檻掃描，不重開H1／M/I/MI／H2或確認天數分支，不改Champion／FREEZE／治理／Gateway／Workboard／002。
Actions因額度／帳務受阻可繼續本地有效工作，保存結果與SHA，雲端CI待補不報PASS，不盲rerun、不改workflow或自動付費。
原Writer接手先核版本與同TASK去重、同步真實RUNNING；完成後保存一致終態／成果SHA／停止，由原Agent／總管驗收，不自開下一研究。僅引用既有DISPATCH_CONTRACT，不新增核稿附錄／進度帳。
