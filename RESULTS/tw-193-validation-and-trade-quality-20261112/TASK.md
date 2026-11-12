# 003 193進攻策略：驗證落地與交易品質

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

publication_status: PUBLISHED_AND_ADMITTED
native_codex_started: true
status: COMPLETE
writer: C_AIStock_2
writer_stopped: true
completion_sha: ac7f9ec3435e91d39b38536fb1cc5f5b1c1fe9cc

- 預計交付：193真實成本身份與完整核帳、執行／權益／容量材料性、勝率及淨報酬中位數改良比較、固定規格與標準化績效匯出。
- Roadmap 對應：003現行193進攻驗證與落地階段，直接交可比較帳戶、實質差距與採用建議；不只交資料／治理檢查。

## 範圍及驗收

固定193為進攻基準，復用前單真實成本重跑與勝率／中位報酬研究；優先交可重播實現規格、193成本重算身份、影響績效的權益／成交／交割／容量差距與材料性、有限品質改良的對照及保留／淘汰建議。先核前案是否已實算，不重跑相同設定。原193、0050及可保留改良版用同資料、同初始NT$1000000、同費用、原盤前一批15票與原買力比較；逐年／滾動列勝率、持倉週期淨報酬中位數、平均與盈虧比、複利、MDD／恢復、最大贏家保留及費用。事件、整零／加碼合併，開放尾端分列，不靠改分母提升指標。相同規則與成本的完整帳戶來源核對、不同成本的新身份、材料性／敏感度及資料限制必交。紙上runtime僅核讀既有公開Repo證據與操作差異，不動Library Excel、排程或LIVE。輸出DATE/NAV/return/currency/cost_basis及資料身份供協調端統整，不載入美股原始資料；不另造與004競爭的跨市場第二套。

## 2026-11-12 現行方向：193進攻策略驗證與落地

使用者於 AI 選股主對話確認分工並授權分別派工。003以193作進攻研究基準，從追求更高回測終值轉向真實成本、權益、成交容量與可重現落地；004另負責美股核心方案。本節為新任務現行目標，優先於下方歷史9/9、70倍及35bps主比較敘述；舊績效、FREEZE和已發布INPUT／受理快照保留當時語義。

1. 固定193原帳身份c7c57a57e07f1034009d8d13。先復用並完成券商公開牌告／可核個人費率、整零最低收費／取整、股票與ETF賣出稅的逐筆重算；未核個人折扣、滑價和衝擊明列，不稱為券商實現績效。35bps僅歷史對照，費率變化與策略增益分報。
2. 改良候選主要評估扣成本完整持倉週期勝率及報酬中位數，並列平均、盈虧比、CAGR、回撤、恢復、集中與大贏家保留。可接受取捨供決策，不把提高勝率但破壞複利自動稱全面改善。原版與候選並列，193不因新研究自動被取代。不要求每輪刷新終值或每年必勝0050；同口徑0050全期、年度及滾動比較均保留。
3. 先查實際持股及材料性，再補影響結論的權益／成交／交割證據，量化容量和真實成本敏感度；不重啟無限考古或相同參數搜尋。紙上紀錄只按既有任務維護，研究不修改其帳本／排程或觸發下單。
4. 新研究2017–2025，2026封存不作選參／新研究評價；既有曝光及紙上帳本沿原任務留存。正式採納及LIVE另授權。
5. 台股帳務與資料仍獨立。跨市場組合比較由協調端以各repo匯出且可公開的標準化績效／風險摘要統整；003不載入004原始行情、費率、策略或manifest。此為本次分工授權，非共享Writer或正式交易授權。

新接續工單：[tw-193-validation-and-trade-quality-20261112](TASK.md)。舊已發布需求由原Writer核真狀態後銜接，固定INPUT不改，資料和精確成果復用。


## 原Writer接續與復用

先fresh核原thread、固定INPUT／STATE與tw-193-real-cost-winrate-median-two-track-20261112，發布不等於原生受理。若舊案RUNNING或狀態不能證實，保留原案，不同時開始本單計算或改寫原中央回執；由同一原Writer在保存前案終態／停止證據後，以本單固定INPUT blob接受並早同步真實回執。舊任務已交付部分精確復用，單一計算者；不新增Writer，不因Roadmap更新自動切換舊已接受配置。常規研究選路、失敗轉向、核帳、必要測試、CI、push和遠端讀回在同TASK完成，不逐checkpoint請使用者批准。正式採納、付費及LIVE仍按既有界線。

## 工作包與交付證據

| 工作包 | 負責 | 範圍／依賴 | 驗收 |
|---|---|---|---|
| 原生受理與復用 | 原C_AIStock_2，L3/SOL_HIGH | 原thread與前案固定輸入，先核真狀態 | 原接受blob、實際thread／turn、前案保存及停止證據 |
| 帳戶與材料性 | 同一Writer及共享計算者 | 僅本repo合法資料、成本及新研究身份 | 相同基準／候選核帳、差異和限制，不重算精確成果 |
| 比較與結案 | 同一Writer | 依完整帳戶證據，必要測試及CI | 報告、設定／來源／輸出hash、逐年及滾動表、source SHA與遠端讀回 |

建議單線，避免共享資料重讀及帳務衝突；原runtime mapping來源CENTRAL/AI_RUNTIME_LEVELS.json，請求L3 Sol high，實際模型及tokens UNKNOWN，受理者按當時映射保存快照。宿主原thread無可用原生followup工具，協調端只能發布，不能宣稱已啟動。研究零新增費用；本單不動正式模型／紙上帳本／排程／LIVE。fix_priority: 必修；fix_reason: 落實本回合核准目標與驗收；governance_impact: 新方向接續，不熱改已發布或已受理工作。


## 2026-11-12 接續優先序澄清

使用者本回合：「之前有未受理派工？還需要嗎 roadmap都調整了」，接續前回合核准新分工並分別派工。協調端據此撤回已被取代的獨立待辦，避免重複研究。

前案 tw-193-real-cost-winrate-median-two-track-20261112 的獨立派工指示已撤回並由本單取代。前案檢查只防止在途雙寫，不要求前案先完成回測。未開始則直接記取消並接本單；已執行則原Writer保存後停止並核實回執。成本／資料／帳戶的可用精確成果直接復用，以193驗證落地與交易品質為主。固定INPUT保留，本次較新使用者優先序留TASK；不重開Writer、不偽造原生停止。

## 原生接手與前案核查

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 使用者本回合 `01a1ce0c-0e2c-72d2-8a2d-236991f028fe` 接手，固定 INPUT blob `601260cd3b4eafbebcb8dc6e919215ccbaa9b9f6`。前案發布後原thread未受理、未執行，已由原 Writer 記 CANCELLED／writer_stopped；不先重做已撤回前案。營收、實股權益與滑價依資料可信程度限制結論。

## 費用獨立核對注意

第一次逐筆整元重算使用 pandas 預設浮點解析，某成交金額在整元邊界被改變最後一個浮點位，出現1元差；改用 round_trip 精確讀回保存浮點後，逐票以 Decimal 原費率、最低費和各情境取整獨立比較。原始帳本不改，邊界差作為取整方法限制保留。

## 研究與本機驗收

原193、A2、E1及0050採同一富邦牌告費稅代理、原歷史資料與100萬元初始連續帳戶重跑；列逐年／252日滾動、已平倉週期、FIFO買組、事件曝險、成本取整、路徑、容量5%／10%事後壓力及標準化TWD NAV匯出。原193／A2／E1／0050主情境期末229.824／63.916／241.636／4.867倍；容量5%下原版／A2／E1為84.461／50.922／74.705倍。牌告外推歷史、帳單取整、實股權益及盤中容量未認證，不作正式實盤認證或升級模型。5項獨立核驗、570項repo測試及package PASS，來源CI已通過。

## 來源驗收與未認證界線

研究來源提交 `ac7f9ec3435e91d39b38536fb1cc5f5b1c1fe9cc`；[GitHub CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43157486957) 通過。CI 為 repo 標準檢查，專項歷史重跑與逐筆核帳另於本機通過。研究交付完成；券商實際折扣與取整、真實權益、盤中容量及成交認證仍為 UNKNOWN，未作實盤或正式策略採納。
