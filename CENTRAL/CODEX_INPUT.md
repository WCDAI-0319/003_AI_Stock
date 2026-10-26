# Codex Input — A 與匹配父項的 70%／30% 配對穩健性研究

task_id: c2-paired-robustness-20261026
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
matched_parent_account_id: 5e605028fedda8858d743c5e
matched_parent_receipt_sha256: 85f5b99d8f6dfd12b773ab7e2ae9efa808be3734c15f08e032113820817e13c3
predecessor_task_id: c2-prefix70-paired-20261026
predecessor_result_source_sha: 95fa3cd7658830a79ff48ab9853fc99b66d9d15e
research_rounds_limit: 2
historical_wallets_limit: 4
forward_wallets_limit: 0
total_wall_minutes_limit: 180
report_channel_id: C0C866E6LJF
report_thread_ts: 1792583514.025689

## 已批准範圍與接手

使用者已於 2026-10-26 明確同意本研究包的「2 輪／4 帳戶／180 分鐘」上限。目標是補足 A 對其匹配父項的必要配對重現與固定歷史分段穩健性證據，沿本包內部 checkpoint 自行接續至採否、真實缺口或限額，不逐小步再問 GO。API 改造、平台建置或權限修復不作研究前置，也不在本包內；本包不是無限研究或整個專案已完成的授權。

沿 README、DISPATCH_CONTRACT、WORKSPACE_POLICY 與固定 INPUT／STATE，由原 C2 合法受理。原 C2 是唯一 Writer 與共享研究計算者；保持原 session、L3／SOL_HIGH／gpt-6.1-sol high，observed 配置無宿主證據仍記 UNKNOWN。先將本次 accepted INPUT blob、accepted_at、真實新 native turn 與本單 TASK 單次同步遠端，再實質工作。47、50、53 均不能重送或挪作本單受理；53 已 COMPLETE／STOPPED。

## 同單先核來源，一次凍結兩段

僅在 C2 自己既有合法範圍核固定來源 A／父項的 account ID、保存 receipt hash、規則與引擎身分、輸入 manifest、交易／交割日曆、原始初始化及 warmup 契約。A 為 known_weak_buy_veto / drift_deadband_F0 / OHLC / historical / 35bps。上述 hash 是已保存 receipt artifact 身分，不冒稱本單已重驗；不得以其他背景／路徑變體替換父項。來源或合法存取不足就列精確缺口，不猜補、不加新 raw。

列相同資料版本的完整共同歷史交易日 d1…dN，嚴格遞增且不含 2026；對照應有日曆核缺日、重複與交割支援。原應相同卻缺失或版本不同時停止相關計算，不能靜默用交集刪去壞日、縮期間或硬填日期。固定 n = floor(0.70 × N)：第一段 d1…dn，第二段 d(n+1)…dN，各含端點，無重疊，合起來覆蓋同一完整共同範圍；N、n 或餘段不足則停止，不另選年份／比例。

在執行本單比較及根據新績效判斷前，於同一 TASK／凍結交付物一次記下 N、n、兩段精確日期、來源版本、成本、原初始化／warmup 以及採否與第二輪必要性的判斷口徑。53 保存的 N=2194、n=1535、前段 2017-01-03 至 2023-04-20 僅供核對，不是無條件填值；若重新合法核出的來源／日期矛盾，保存差異並停查，不任選一方或移切點。歷史與 53 前綴績效均已曝光，兩段不是新的未曝光 holdout，也不是統計上獨立新樣本。

同段 A 與父項須同本金、同初始化政策、同資料／日曆／warmup 範圍與當時可得訊號。第二段使用原引擎既有可支持的獨立初始化契約，明列初始持倉、現金、應收付及其他原算法所需狀態；warmup 只能用當時可得歷史，不含未來資料，暖機範圍和計分範圍分開。不得用 A／父項各自前段期末倉位冒充相同獨立初始化。若原引擎無法不改算法地支援此切段，保留缺口，不現造重置算法。

## 兩輪研究與預算

第一輪只做前 70% 的 A／父項必要獨立配對重現，最多 2 個新增歷史帳戶。先查 exact 設定、期間、來源、初始化與 warmup 均一致的已完成獨立結果；可復用就復用，不重算已完成帳戶。53 是從兩條保存因果 NAV 新導出指標、沒有新帳戶模擬，必須和本次獨立引擎重現清楚分列，不能把再切一次保存 NAV 算成補足獨立重現。若與保存前綴結果不符，先查身分、初始化、日期、指標及可重現性；不為追平結果調參、改算法或重跑負例。

第一輪核驗後，如仍有影響 A 保留／否定／證據不足判斷的分段穩健性缺口，且來源與預算足夠，就由原 C2 在同單自行續第二輪，不等新派工或另問 GO。第二輪只做已凍結餘 30% 的 A／父項配對，最多 2 個新增歷史帳戶；先復用合法 exact 結果。獨立初始化帳戶與全期連續 NAV 的後段切片是不同問題，分列、不可冒稱相同，不能拿其中一種替另一種通過驗收。若第一輪已足以結案、無有價值的剩餘缺口或無可行原算法入口，就記理由結案／BLOCKED，不為耗滿額度做第二輪。

整單最多 2 研究輪、4 個新增歷史帳戶；各輪最多 2 個，允許少用或全復用，未用額度不移作新題／變體。自本單開始實質來源核驗時計算總牆鐘，來源核驗、凍結、warmup、計算、必要核驗與分析合計最多 180 分鐘；於 TASK 留開始時間、截止、實耗及各輪／帳戶用量。不得以 checkpoint、重啟、重命名、重試或暖機排除重置預算；失敗的新帳戶計算嘗試亦記入實際用量，不以失敗退回可用額度。到限停止計算，只保存與交付已有部分。零新增 2026／forward 帳戶或診斷。

原引擎／算法、OHLC、單邊 35 bps（來回 70 bps，不另疊稅）及固定來源不變。不調參追失敗年份、不改切點、不換假說或重跑已否定機制，不增加背景／路徑變體，不升 Champion／LIVE。PIT 首次版本／代理、已曝光歷史及 2026、成交與買力／交割研究抽象均保留，不能由重現成功倒填成真實 PIT 或實盤認證。

## 交付、寫入與停止

每個已做段落列 A／父項 cost-net return／倍數、CAGR、MDD 及差值，實際日期、初始化／warmup、來源身分、核驗、重用或新增、執行用量與必要限制；與 53 的保存 NAV 導出結果分開。依 SPEC 及使用者最大化投報目標作保留／否定／證據不足判斷，明列理由與剩餘缺口；MDD 如實揭露，「不得惡化」仍只是總管提案，不自行變成新硬門檻或取代既有偏好。不自動採納策略，不以本包完成宣稱全專案或 2026 目標達成。

只可新增 RESULTS/c2-paired-robustness-20261026/ 下 TASK、REPORT、凍結／來源索引、必要配對結果、回執與最小可重現 harness，並更新本單必要 CENTRAL/CODEX_JOB_STATE.md。harness 只串接原算法、固定資料、日期與已存在初始化入口，不改 CODE、MODEL、原策略／帳務算法或既有測試；若需改算法就停並報缺口。執行輸出／cache／log 沿既有 gitignored DATA/local，必要成果依原政策保存；不覆寫原帳戶、raw、歷史報告或 FREEZE。

INPUT 發布後固定；不改前案 TASK／REPORT、CURRENT_STATUS、ROADMAP 或其他檔，不清理／刪除歷史。必要受影響本地核驗計入 180 分鐘，精確復用仍適用的舊證據；本單不啟動／重試 CI，不 finalize、不付費、不開 API、不讀／新增憑證、不改權限、不增 Writer。提交使用 [skip ci] 避免啟動 CI，保留本地核驗與 CI 分列及 CI 未驗狀態；不能把舊 PASS 或未執行 CI 當成本單 PASS，也不重寫原 CI 欠項。

本單不解除任何拒絕。外層 Agent 不必先讀其被拒文件，publish-inspect 的 PUBLICATION_AUTHORIZATION_REQUIRED 不能由本單代理重試／冒充解除；C2 僅在自身合法正式受理後工作。存取被拒就停該動作，記 exact action／target／reason 與 denied／pending／unknown，不換入口或身分。對上只交合法必要摘要、限制與來源，不轉交受拒原文、完整私有回執、raw、私人資料或憑證。

內部科學 checkpoint 繼續本包已批准範圍，不逐階段 push 或新設審批；到採否、真缺口或限額即保存真實終態與 writer_stopped。必要證據齊備才稱 scoped COMPLETE，否則 BLOCKED 並列可直接接續的精確缺口。只對 003 main 正常 non-force push 並讀回。原 Agent 向既有 ClawCommander 交摘要，由總管裁定真正超界／下一包；本單不自行第三輪、擴額或啟動下一題。

