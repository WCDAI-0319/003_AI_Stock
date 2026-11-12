# 固定派工輸入

task_id: tw-193-validation-and-trade-quality-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: a780441a5ec7d0a38402a2073ef1ef65976d35d9
predecessor_task_id: tw-193-real-cost-winrate-median-two-track-20261112
predecessor_execution_status: UNKNOWN_NATIVE
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_PREDECESSOR_CHECK
research_budget_twd: 0
research_window: 2017-2025
holdout: 2026_SEALED
roadmap_alignment_publisher_review: PASS_USER_APPROVED_ROLE_AND_ACCEPTANCE_UPDATE

使用者已核准兩專案分工及雙重驗收，指示「OK，go，分別派工下去」。

固定193為進攻基準，復用前單真實成本重跑與勝率／中位報酬研究；優先交可重播實現規格、193成本重算身份、影響績效的權益／成交／交割／容量差距與材料性、有限品質改良的對照及保留／淘汰建議。先核前案是否已實算，不重跑相同設定。原193、0050及可保留改良版用同資料、同初始NT$1000000、同費用、原盤前一批15票與原買力比較；逐年／滾動列勝率、持倉週期淨報酬中位數、平均與盈虧比、複利、MDD／恢復、最大贏家保留及費用。事件、整零／加碼合併，開放尾端分列，不靠改分母提升指標。相同規則與成本的完整帳戶來源核對、不同成本的新身份、材料性／敏感度及資料限制必交。紙上runtime僅核讀既有公開Repo證據與操作差異，不動Library Excel、排程或LIVE。輸出DATE/NAV/return/currency/cost_basis及資料身份供協調端統整，不載入美股原始資料；不另造與004競爭的跨市場第二套。

先fresh核原thread、固定INPUT／STATE與tw-193-real-cost-winrate-median-two-track-20261112，發布不等於原生受理。若舊案RUNNING或狀態不能證實，保留原案，不同時開始本單計算或改寫原中央回執；由同一原Writer在保存前案終態／停止證據後，以本單固定INPUT blob接受並早同步真實回執。舊任務已交付部分精確復用，單一計算者；不新增Writer，不因Roadmap更新自動切換舊已接受配置。常規研究選路、失敗轉向、核帳、必要測試、CI、push和遠端讀回在同TASK完成，不逐checkpoint請使用者批准。正式採納、付費及LIVE仍按既有界線。
