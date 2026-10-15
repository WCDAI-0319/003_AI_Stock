# CODEX_INPUT — C1 P1 資金與盤前配票優化

task_id: c1-p1-capital-order-20261015
status: PUBLISHED_NOT_ADMITTED
target: WCDAI-0319/003_AI_Stock/main
base_sha: 94cf5b8c99d9e11cc9c10da71aa2f5309ffe48ca
authorization: 使用者 GO；GPT 派工、原 Codex 唯一正式 Writer

## 目標
以現有 C1 287.25×（2017–2025）為基準，研究盤前買力預留、重要退場優先、未成交委託與 15 票配額配置；優先改善閒置資金及持倉追蹤落差，主目標為最大化最終複利。

## 執行
讀 README → CURRENT_STATUS → ROADMAP／OPEN_PROBLEMS → SPEC／MODEL，依 DISPATCH_CONTRACT、Skills、RESEARCH_INDEX 與既有 C1 主報告執行；2024／2026 失分假說參照 `HISTORY/research_snapshots/c1_2024_2026_plan_20261013/FINDINGS_AND_IMPROVEMENT_PLAN.md`。原 Jev 與治理任務均已結案，不重開。

固定既有選股核心及公平比較口徑；只測新的盤前訂單／預留／排序差異，先小批次單變量、再必要組合。復用已完成研究、輸入、帳務與測試，不重跑舊696格。兩種資金政策分開比較，不挪用未成交賣款；每日開盤前一次定價／定量，買賣實際委託合計≤15（非持股數）。2017–2025 為研究／滾動檢查；2026 已曝光，僅診斷不選參數；禁止未來資訊與年份特例。

## 交付
同一 TASK、必要新版本／可重現結果，與基準並列倍數、CAGR、MDD、年度（含2024）、0050、現金拆解、成交／未成交、委託票數、換手、集中度及成本代價。結果不佳如實保留，不擅自改現行 Champion／FREEZE。

使用既有 Planner／routing／Skills、最小受影響驗證；完成已授權範圍再 Push main，回報 SHA、CI、績效與下一步。Slack 送達≠Codex 受理；宿主拒絕時回報原錯誤，不重送、不新增 writer、也不擴建治理。
