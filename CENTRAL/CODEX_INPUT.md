# CODEX_INPUT — C1 成交後完整帳戶對照
task_id: c1-buy-fill-wallet-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 39fe5206402fa23ab390365782471f427cb3c9a1
executor: 原 C_AIStock_1 Codex；單一Writer／唯一價格與帳務計算者
authorization: 使用者2026-10-16 21:48「Go 做到下一個決策點」
delivery: 固定INPUT/STATE；原Codex對話Do job；不走Slack

## 目標／停止點
沿已完成完整ROADMAP第一優先，一次連續完成五個固定Preopen候選的「原版F0／理想成交診斷／首次建倉1.00 F1」完整連續帳戶、驗證、報告、main發布與exact-SHA CI。回答：這些股票若買到，依原獲利／持有／出場規則走完，整體報酬與代價是多少？
下一決策點＝可驗收完整結果及瓶頸，供使用者決定後續市場狀態條件化應先調買法、資金、訊號或出場。完成到這裡停止；不自動執行M/I/MI條件掛價、牛熊分類、訊號提前、選股／停利／停損優化、下一研究或Champion替換。

## 增量讀與原成果復用
README→CURRENT_STATUS→ROADMAP→INPUT/STATE→同task_id唯一TASK；必要讀SPEC、DISPATCH_CONTRACT／WORKSPACE_POLICY與選用Skills。精確引用：
- RESULTS/c1-preopen-35bps-candidates-20261016/REPORT.md及原五候選receipt／wallet（成果8af323b2ff37cdb7b886579e7e427dd13f40703c）。
- RESULTS/c1-buy-fill-rootcause-20261016/REPORT.md／VERIFIED.json、來源hash及先驗H1定義（成果7c9e9c083fe9e929fedf40a12d658cb827501588）。
- 原候選程式／manifest／cache及INTEGRATE身份，只讀必要差異；MODEL/LATEST_MODEL作版本指標。
原696／44格、35bps12wallet、20診斷及已完成Roadmap不重跑；精確相同來源／規則／成本的基準直接REUSE，不複製整套舊帳戶／價格面板。

## 固定比較與研究口徑
五候選：P3、CAPITAL_quota6、RISK_probe、risk_quota6、risk_quota6_original；只Preopen，不加settled搜尋。
NT$1m，2017–2025同一不中斷帳戶，不每年重設；單邊35bps總摩擦、不另疊稅費。此為使用者目前指定口徑，SPEC原10bps數字是舊口徑，不拿來取代本輪35bps。不改SPEC擴治理。
相同來源、PIT／公司行動／缺價代理、原合法tick／venue／交易日與交割，盤前一次決定股數／價格／配置；實際所有委託含未成、ETF、整零拆票合計≤15，不是持倉最多15檔。不重複預留、不預支當日未成賣款。
近期選優先2017–2025九年逐年嚴格勝同成本0050，再最大化複利；MDD與集中只報，不作新增篩選。未達9/9如實保留，不降門檻、加年份／股票例外或以2026挑winner。

## 三種對照：各候選同帳戶比較
F0：原35bps帳戶、同成本0050按精確身份復用，對齊期間／成本與0050模型差異；原10bps僅來源參照，不新增成本掃描。
IDEAL：原選股／風險／獲利／出場／Planner規則保持，對新帳戶當日重新產生且已獲預留／票位的合格BUY，僅放寬普通「限價未觸」條件、假設按該單原限價成交。事前統一適用於所有合格BUY，不從F0事後UNFILLED或未來贏家挑單；不額外補未排入需求。事件/資料失效、停牌/鎖價、venue不符與其他原資格排除照舊，SELL成交完全照原引擎。已可成交BUY保留原成交定價，不把本可更便宜的fill無故改成limit。對僅放寬條件的BUY逐筆標記assumed_fill與實際OHLC價差／金額、排除者分列，顯示理想假設來源。不是實盤成交策略，也不是保證收益上界；新買到虧損股可能更差。
F1：所有盤前首次建倉BUY限價＝原盤前參考價×1.00，其他加碼／已知恢復／parking依先驗H1場景互斥定義保持原規則，不只對事後未成單改價。先沿原診斷檢查first_entry/risk_recovery/add_existing/parking定義，於新結果前在TASK宣告可依當時帳戶重現的分類與零持股/殘留處理，不以未來狀態分類；若語意與H1不一致先明列差異，不悄改成新假說。限價在股數計算／買力分配前設定，合法tick、重新預留／取整拆票／排票，不可事後改票面價而保留原數量。沿原OHLC/venue合成路徑判斷，未觸仍未成；不稱實盤已可成交。不掃1.005/1.01或新增H2。

固定的是策略規則，不是F0未來交易清單。新成交後逐日依新帳戶持倉、現金、待交割、prior NAV重新產生依賴目標／加碼／風控／獲利出場／配票；純外生來源精確復用。不把漏買收益直接加回NAV、不沿用已不適用的原SELL，不改成5/10/20日固定賣出。不拼年度或candidate最佳段落。
舊程式/FREEZE保持原bytes；新實作放新工作副本或最小adapter，只改本任務所需BUY成交條件／定價hook，保留SELL與帳務語意。執行前綁本輪程式/候選/來源/情境身份與明確假設。

## 一次執行到交付
1. 綁原五候選／來源／原0050／成本身份，確認新情境相對F0真正差異與場景定義。直接驗原receipt，不為基準開完整重播。
2. 五候選IDEAL與F1歷史完整連續帳戶（最多10個真正新情境，已有精確receipt則REUSE）；有限合成測試先核hook／盤前分類／預留股數／15票／SELL未變／不含事件強制成交，最小修補後續跑同TASK。中途正常排錯／驗證不用逐次請示。
3. 歷史結果／方案身份先固定，之後相同五候選兩情境做2026-01-02至既有2026-10-12 fresh1m已曝光診斷（最多10個新情境），與2017連續倍數分開；不用2026改規則、排序或補測新價位，不稱新OOS。沒有新前瞻資料抓取。
4. 每候選F0/IDEAL/F1列全期倍數、總投報率、CAGR、逐年報酬／0050超額／勝出年數、MDD與修復、波動/Sharpe/Calmar、成交/未成、換手/費用、曝險/經濟現金/已交割/預留未成/未預留買力、實際權重峰值/主要股淨利及正獲利貢獻。2025特列但不只為補0.2843pp選方案。2026另表。
5. 按candidate×first_entry/add_existing/risk_recovery/parking作最小交互歸因：新增買到、原已成變貴／縮量、後續資金/票位排擠、持有/退出/再進場與費用。交易路徑改變的描述與可精確帳務分解分開，非可識別因果項不硬拆可加總pp；不要為漂亮歸因再開全套消融網格。全期/逐年結果與逐股集中一起看，不以成交率或標記收益作改善結論。
6. 一份REPORT＋compact比較CSV／必要完整新帳戶訂單/模擬成交/持倉/現金/NAV／來源hash與可重現入口、獨立帳務/來源核對及必要測試／package/exact-SHA既有CI。一張「下個決策」表：各候選是否達9/9及複利變化；IDEAL與F1差距；支持先研究買法/資金/訊號/出場的證據與未知，最多2–3項後續假說，非預選winner或直接切Champion。若無增益保留否定結論，不自行擴搜。

## 寫入、協作與停止
寫新CODE/c1_buy_wallet_20261016/或最小入口/tools/tests、RESULTS/c1-buy-fill-wallet-20261016/唯一TASK/REPORT/身份/新帳戶，必要CURRENT_STATUS/ROADMAP/RESEARCH_INDEX/STATE導航；runtime/cache用DATA/local既有規範。不改舊RESULTS/CODE/MODEL/Champion/FREEZE；002/TW_Stock/DATA/Initial_Files遞迴唯讀，只向003提交。
原Writer單線、唯一價格/帳務計算者；共用面板不分派。Jev依policy按需，固定明示研究SOL_HIGH請求不為展示呼叫；實際host不可觀測記UNKNOWN。沿既有routing/Skills，不引入鎖/ACK/新治理或額外審批。
同一TASK持續到結果/驗證/main發布與CI核實，不在每checkpoint停。若原本機關鍵資料確實不可得，先核最小既有來源，明列真實阻擋，不編造KPI、不稱部分結果已完成；不為可復用缺口重跑舊研究。無法跨越的資料/語意問題如實回報。
完成本輪交付後停止於決策點；未授權下一優化、LIVE/FORWARD/C2/C3、放空/槓桿或券商操作。不走Slack。GitHub發布不代表宿主啟動，接手看STATE實際回執。
