# CODEX_INPUT — C1 Preopen 35bps 五候選成本壓力驗證

task_id: c1-preopen-35bps-candidates-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 0798ded94f3e7c9b429dbcb3b1d03c24a2235321
executor: 原 C_AIStock_1 Codex，唯一正式 Writer
authorization: 使用者「保守抓35bps 確認一下影響」及「派工確認 並列待選candidate」
delivery: GitHub固定CODEX_INPUT／CODEX_JOB_STATE；不走Slack；原Codex對話直接Do job

## 目標與固定候選
只針對**Preopen盤前買力**，將單邊固定成本由10bps提高至**35bps（買35、賣35；完整一買一賣70bps）**，在**完全相同**2017–2025 PIT、帳務、OHLC、T+2、15實際票、既有已凍結策略參數下精確重播，確認歷史複利衰減、逐年勝0050及排名是否改變。35bps是保守對稱成本代理，包含手續費/證交稅/滑價的總摩擦假設，**不可再額外疊加證交稅或手續費**；不代表富邦真實非對稱費率。10bps原報告不改，作共同對照；25bps現有結果直接復用。

固定五候選（按原精確MODEL/receipt引用，不以文字重建）：
1. P3 preopen，10bps 464.457499×，2026 +70.0926%；
2. CAPITAL_quota6，10bps 480.836293×，2026 +70.2566%；
3. RISK_probe漸進恢復，10bps 492.827168×，2026 +64.3563%；
4. risk_quota6（整合，非原parking gate），10bps 504.371052×，2026 +66.7232%；
5. risk_quota6_original（保留原parking gate），10bps 514.436168×，2026 +64.5827%。

原10bps五候選均2017–2025 9/9勝0050；35bps尚未實測，**不可用149×外推或推測勝率冒充實算**。0050需公平對照：保留原10bps基準並儘可能用同一35bps口徑重播0050，報告清楚分列「策略35bps vs 0050 35bps」和「策略35bps vs 原0050 10bps」，不能混成單一勝率。若既有benchmark無法安全用35bps重播，至少以原0050作保守比較並明示未同成本，不能偽報公平對照。

## 一次連續執行
先incremental read README→CURRENT_STATUS→ROADMAP→CODEX_INPUT/STATE→既有P3、FRCS、INTEGRATE的REPORT/TASK、MODEL與精確receipt。先在唯一新TASK宣告固定五候選與成本比較口徑，再計算；原10bps/25bps及已完成帳戶按來源hash REUSE，**僅新35bps案例做模擬**，不要重跑原696格、44例或INTEGRATE舊7例；不新增參數搜尋、不修改選股/風險/資金規則。共用PIT與特徵cache、單一Writer/計算者。

兩項驗證：
A. 2017–2025連續1m帳戶，精確35bps下五候選與0050，逐年報酬／超額、9年勝數、倍數、CAGR、MDD（僅報）、費用、現金、換手、成交、15票、預留/交割、來源與可重現receipt；與10/25bps表對照並檢查候選排名/全勝是否變動。若成本改變訂單/成交路徑，不可按舊績效比例推算。
B. **先凍結35bps歷史排名與候選**，再將已曝光2026-01-02～10/12、186日以35bps做同五候選診斷，與0050相同截止比較；不得按2026重挑參數或稱真OOS。若2026完整重播受來源限制，報精確缺口而非估值。

在35bps情境依近期C1選優「2017–2025每年嚴格勝0050，合格者最終倍數最大」列出**35bps待選名單與排序**，但只作研究推薦，**不改現有Champion/FREEZE、不啟動FORWARD.2～.5/LIVE/C2/C3、不下單**。若35bps全無9/9，明示全不合格與最佳失敗案例，不能偷偷降低門檻。對照2026與歷史差異、PIT vintage、缺價carry及券商盤前買力未認證風險保留。

## 治理／交付
現有Jev auto-routing已完成實測，**本任務固定單一驗證流程，無模型選路歧義時應跳過Jev**，不得為展示而額外呼叫API。依既有AI/Skill routing，預設單線Sol High／單一正式Writer，無必要不分派代理；模型宿主不可觀測記UNKNOWN。正常錯誤原TASK修復，不新增治理Job；精確復用、最小測試/帳務驗證、package、exact-SHA CI。成果放單一RESULTS/c1-preopen-35bps-candidates-20261016/TASK.md及最小必要表格/receipt，增量更新CENTRAL/CURRENT_STATUS.md／ROADMAP.md／RESEARCH_INDEX（若需），保留原研究與負例。報告只列五候選10/25/35bps倍數、35bps CAGR/9年勝率、2026診斷、最佳研究候選、成本衰減、SHA/CI。完成後停止，不自動派下一Job。

GitHub發布不等於原Codex已啟動；等待使用者在原C_AIStock_1對話直接Do job，不走Slack。
