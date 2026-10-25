# Codex Input — A 與匹配父項的固定 70% 歷史前綴比較

task_id: c2-prefix70-paired-20261026
repo: WCDAI-0319/003_AI_Stock
branch: main
executor: C_AIStock_2 / Codey
codex_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
research_source_commit: 332ebe985b527800a156263fb1e5b274c1b7d183
candidate_a_account_id: a6a751acb76aa81e048802d0
candidate_a_saved_receipt_sha256: f577e73ac938746edb01b10436f8eec4f7ff1ba275b28db25066d361cc7a84a4
predecessor_task_id: c2-saved-evidence-review-20261024
research_rounds_limit: 1
historical_wallets_limit: 2
forward_wallets_limit: 0
total_wall_minutes_limit: 60
report_channel_id: C0C866E6LJF
report_thread_ts: 1792583514.025689

## 目標與唯一執行者

本單接續既有主線，只回答一個問題：保存候選 A 在預先固定的最早 70% 共同歷史交易日上，相對自己的匹配父項，扣成本績效與回撤如何。這是一張完整研究單：先在同單核定來源與確切日期，再做有界比較；不是先另派前置小任務，也不是 API／平台建置。

原 C2 為唯一 Writer 與共享研究計算者。沿 README、DISPATCH_CONTRACT、WORKSPACE_POLICY 及本單 INPUT／STATE 合法受理，先同步本次真實 accepted INPUT blob、時間與 native turn 至 STATE／本單 TASK，再進行實質工作。不要重送已完成的 project-pairs:00000047；00000050 只屬前置核查，不是本研究的受理或研究結果。不能移用任何舊 turn／回執。請求配置維持 L3／SOL_HIGH／gpt-6.1-sol high；observed 配置無證據仍為 UNKNOWN。

## 階段一：同單解析來源，先凍結日期

只在 C2 自身原有合法來源內，解析固定研究 commit 的 A 與其匹配父項的精確 account ID、receipt hash、規則／引擎／輸入 manifest／交易及交割日曆版本、起始本金與初始化。A 的已保存識別為 known_weak_buy_veto / drift_deadband_F0 / OHLC / historical / 35bps；上述 SHA-256 是該 A receipt 的既存 artifact hash，不是本單新驗證、所有 A 變體或父項的通用 hash。父項必須由真實來源配對，不猜 ID、不把其他背景或路徑變體當父項。

依相同資料版本的原歷史範圍，列出雙方共同且可合法核實、嚴格遞增的交易日 d1…dN；不含 2026。先核共同範圍與缺日：原應相同而缺失、版本不合或交割支援不足時停止並列缺口，不能默默刪日或縮期間使比較成立。固定 n = floor(0.70 × N)，前綴為 d1 至 dn，兩端含入。N 或 n 不足則停止，不改百分比、年份或規則。

在讀取／比較該前綴績效以作本次判斷之前，將 N、n、精確起訖日期、雙方身分、來源版本及此取整規則寫入同一 TASK 的凍結紀錄。先前歷史已曝光須明示；本單不是未曝光 holdout，不以此宣稱新的樣本外證據。不得先看績效選切點，也不得以全期間終日、任選年份或最佳片段替代。凍結是同單內部 checkpoint，不新增審批、TASK、發布或等待另一張研究單。

## 階段二：只做這一組有界比較

來源、合法權限與階段一凍結均成立後，在同單內完成 A 對其匹配父項的一次固定前綴比較。先找合法保存的 exact-prefix 成果；身分、日期、初始化、成本與引擎完全一致即可重用，沒有必要就不重算。全期間總績效不是 exact-prefix 成果；若從保存逐日資料合法導出前綴指標，標清導出方法與來源，仍計入本單分析時間，不冒稱既存結果。

最多 1 研究輪、2 個新增歷史帳戶；可只需 0 或 1 個，不為耗滿預算重跑。自實質工作開始，兩階段、必要核驗與計算合計最多 60 分鐘，於 TASK 留起止與實耗；超限停止計算，僅保存及交付已完成部分。零新增 2026／forward 帳戶或診斷。只用原引擎、原 OHLC 路徑、單邊 35 bps（來回 70 bps，不另疊稅）、相同本金與相同初始化，以及已核相同資料／帳務。不得因看見結果重選切點、調參、改原算法、提出新假說、加背景或路徑變體。

交付雙方 cost-net return／倍數、CAGR、MDD 及差值，列實際期間、成本、資料／帳戶身分、重用或新增、必要 PIT／成交／買力／交割限制與未驗證項。日期／價格／帳務等真資料缺口不能猜補；研究抽象不能冒充實盤認證。MDD「不得惡化」僅是總管待裁定提案，不是本單新硬門檻，不取代使用者最大化投報及 SPEC 的既有偏好；只如實呈現取捨，不自動採納策略或宣布整體目標達成。

## 寫入、核驗與停止

只可新增 RESULTS/c2-prefix70-paired-20261026/ 下本單 TASK、REPORT、凍結／來源索引及必要可重現交付物，並更新本單必要 CENTRAL/CODEX_JOB_STATE.md。原引擎若需最小日期切片／呼叫／指標導出 harness，可只在本新結果目錄另存，限串接既有算法、固定輸入與日期；不改 CODE、MODEL、原策略、原帳務算法或既有測試。沒有這種不改算法的可行路徑就停並報精確缺口，不自行修引擎。執行輸出／cache／log 用既有 gitignored DATA/local；依 WORKSPACE_POLICY 保留必要結果，不覆寫原帳戶或 raw。

INPUT 發布後固定不改；不修改前案 TASK／REPORT、CURRENT_STATUS、ROADMAP、研究 raw、FREEZE、Champion／LIVE 或其他檔。原已完成工作與 Git 歷史、PIT UNKNOWN、曝光 2026 分類及原研究 CI 欠項原樣保留。不開新 API、權限、憑證、CI／CI 重試，不新增 Writer；普通 route 不讀 key。必要受影響核驗沿既有流程並計入本單時間，不把舊 tests／package 或 source CI 升格為本次 PASS；成果 source、實際本地核驗、遠端 CI 與上層驗收分列，純文件 closure 可沿既有 [skip ci]，不得冒稱自身 CI PASS。

外層 Agent 無須先讀其被拒的文件；本單不擴張 C2 或任何人的讀取權限。C2 自身合法入口若拒絕、來源缺失或身分無法核齊，停受影響動作，記 exact action／target／reason 與 denied／pending／unknown，不換身分或入口繞過。對上只交合法必要摘要、限制與來源，不轉交受拒原文、完整回執、raw、私人資料或憑證。

完成比較、到上限或遇不可合法補足的缺口，均保存真實狀態與停止事實；只在交付和必要證據齊備時稱 COMPLETE，否則明列 BLOCKED 與未完成項。正常 non-force push 至 003 並讀回；總管收摘要後裁定採否／接續。本單不授權第二輪、下一題、Champion／LIVE 或自動策略採納。

