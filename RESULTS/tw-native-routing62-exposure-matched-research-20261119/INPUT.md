# tw-native-routing62-exposure-matched-research-20261119｜6.2 原生路由先行與退出補位風險拆解

task_id: tw-native-routing62-exposure-matched-research-20261119
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 7b7854f4fa5807e08463c4f85ebcb98fb1dd1adb
predecessor_task_id: tw-routing-cash-execution-attribution-20261118
predecessor_state_blob_sha: 09115b6decab07e80c642f989ae8b71fb881b164
predecessor_task_blob_sha: 25399185a97f3ae874a9ddbcf7a4815061cbd4b5
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 489cfb26a588c4b7546b374c0d5f56f47c004a49
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL62_HIGH
requested_main_model: gpt-6.2-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：先實裝並驗證 6.2 路由，再交 193／0050／R／清理退出殘留候選的同口徑完整帳與曝險配對，逐年驗收並說明取捨。
- **Roadmap 對應**：承接 193 進攻基準與高勝率臂的長線研究；11/18 已找到補位卡住的原因，本單拆清報酬改善有多少來自提高曝險、多少來自資金部署，檢驗可減回撤的版本。

## 第一階段｜實裝 6.2 並做同入口原生驗收

1. 原執行緒接球，核既有回合已停止寫入、固定 INPUT 及最新 main，先保存受理回執。主回合明確請求 `gpt-6.2-sol`／`high`。本階段可以做路由修補與唯讀小測，研究等下列開跑條件。
2. 從 11/18 的 routing 回執找出缺失的宿主生效證據，沿正式發布／接單／路由入口修實作。重用已登記的 6.2 profile，讓本單會用到的 L3 透過正式解析入口取得 6.2 Sol high；同驗 L4 xhigh／L5 max 的 6.2 對應及舊快照相容，只有逐級有生效證據才把該級啟用。本單 L3 生效是研究前置；未使用的 L4／L5 分項交現況。L1／L2 原用途與 L6 封印依原授權。全域自動派工旗標依既有宿主驗收。
3. 先用同一正式入口做短測，保存路由 commit、profile、實際原生 call、thread／turn 或 run ID、宿主來源、requested model／effort、observed model／effort 及時點。主執行器和實際承接研究的子 Agent 各自核對；原生 requested 參數、設定、角色自述、測試 PASS 或上一輪回執不能代替本輪實際生效證據。先有正式入口的路由修補及本單實際使用 6.2 Sol high 的同回合宿主證據，再開跑研究。只顯示模型而未顯示 effort 時逐欄記錄並續查；如不能滿足、宿主拒絕或不可用，保留確切失敗／UNKNOWN，研究階段停在待啟動。
4. 研究完成時用真實完成事件及最終回執再核研究 run 生效的模型／effort；逐一列本單主執行器及參與研究的子 Agent，交是否實際用了 6.2，並將 routing 測試、研究本身、來源 CI 與策略裁決各自標明。

## 第二階段｜研究工作包

復用 11/18 已稽核的 R、退出殘留清理 X、193 衍生 B0 與 0050；193 沿用已驗基準身分。先用固定資訊時鐘把釋出的持股名額、實際新增曝險、大贏家覆蓋、費稅與回撤區間逐一對上。以相同排序、同成本／容量做「原退出／清理殘留 × 原曝險／事前定義曝險限制」配對。曝險限制只能用下單前資訊，禁止用後看全期波動或實際期末曝險去修改歷史委託；交等曝險或可核的近似誤差。若第一個機制失效或資料允許，基於已知原因再做少量事前固定變體，直接完成整包。

2017–2025、同 NT$100 萬、同前案分項費稅與 T+2、既有盤前買力與 15 檔准入，報前案 000／001／011 的同口徑結果；記錄合成權益例外及零股證據限制。交逐年對 0050、全期 CAGR、最大回撤與恢復、完整持倉期費後勝率／單筆中位數、附曝光與費用歸因。優先查 2024–2025 落後及尾部回撤；按比較是否翻轉決定補哪些成交與公司行動證據。以現有 193/B0、Plan A 淨勝率 75%、Plan B CAGR >75% 分別交結論與缺口。研究只寫本 repo 及其研究輸出；紙上帳、排程、FREEZE、Champion、LIVE 與券商不在授權內。

## 接球與結案

原 Writer 單線承接本 repo；既有快照與前案維持原身分。階段檢查留在同一 TASK。本次發布僅固定工單。
