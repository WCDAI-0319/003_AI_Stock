# C1 H2：原F0恢復回補買價1.00

固定H2三組累積資產均低於各自F0，沒有改善最大複利目標；保留三組原F0，本輪不選新策略，不混入X或H1、不擴搜尋。原H2診斷的標記收益不等於連續帳戶增益。

## 固定差異與來源

原RISK_probe、risk_quota6、risk_quota6_original，NT$1m、2017–2025連續2194日、Preopen、OHLC、單邊35bps總摩擦，實際BUY/SELL含未成/ETF/整零拆票≤15。只把原已知部分或增加恢復的BUY限價係數改1.00，先改價再沿原股數、資金預留、ranked_cash與拆票；全數恢復BUY均適用，包括原已成與原持倉零/正數。

原診斷場景優先序parking_ETF→risk_recovery→first_entry/add_existing；probe stage=rint(restore×4)，risk且stage>0且(stage<4或stage>previous_stage)且target>0。restore沿原Controller決策後的quarter-step狀態；有限partial是已知保留記憶，不另加市場/個股強度條件，未知不能推定恢復。full需前值已知才能判增加；parking最先排除。SceneController只快照並呼叫原Controller一次。其他BUY、SELL、Controller/目標/曝險/恢復/配票/parking/T+2/PIT均不變；不預支當日未成賣款。

INPUT內嵌F0_INDEX及source/adoption身份保存FIXED_INPUT_EVIDENCE；原三F0 receipt與診斷parents Gitblob/SHA256逐一核對。既有恢復parent349/358/352、episode-first256/258/257，含原已成204/206/205；這些只作診斷復用，非新策略名單。clean/nonoverlap23～24及matched16～17的舊小樣本不作盤前條件。未重跑analyze/影子網格/episode或標記收益。

| 候選 | 原F0倍數 | H2倍數 | 嚴格勝0050年數 | H2對F0財富變化 |
|---|---|---|---|---|
| RISK_probe | 140.660595 | 131.055710 | 8/9 → 8/9 | -6.83% |
| risk_quota6 | 151.591241 | 141.215690 | 8/9 → 8/9 | -6.84% |
| risk_quota6_original | 141.551414 | 136.247534 | 8/9 → 8/9 | -3.75% |

同成本0050 4.856906倍、CAGR 19.22%、MDD -33.95%；按年度嚴格勝數優先，再複利，MDD只報不篩選。完整7身份43標量及63年度列另存，原4份KPI精確引用cached報告、不重算。

| 候選 | 策略 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 35.01% | 14.40% | 67.21% | 344.32% | 220.90% | 5.63% | 70.83% | 55.08% | 36.51% |
| RISK_probe | H2 | 34.56% | 13.51% | 64.10% | 343.70% | 215.07% | 4.08% | 75.07% | 55.41% | 32.07% |
| risk_quota6 | F0 | 36.17% | 15.36% | 69.70% | 356.80% | 224.45% | 6.71% | 69.45% | 55.37% | 36.57% |
| risk_quota6 | H2 | 36.07% | 14.60% | 68.23% | 346.71% | 218.68% | 5.47% | 74.59% | 55.77% | 31.84% |
| risk_quota6_original | F0 | 35.01% | 13.43% | 67.69% | 344.64% | 221.49% | 5.61% | 70.92% | 56.62% | 36.41% |
| risk_quota6_original | H2 | 34.56% | 12.93% | 66.14% | 350.57% | 217.63% | 4.11% | 75.41% | 56.43% | 31.99% |

| 0050 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| 35bps | 17.40% | -4.94% | 33.50% | 31.12% | 21.91% | -21.37% | 27.50% | 48.63% | 36.85% |

| 候選 | 策略 | CAGR | MDD | 最長已修復日曆日 | 最長水下日 | 仍水下 | 波動 | Sharpe | Calmar |
|---|---|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 73.35% | -47.65% | 680 | 680 | True | 38.52% | 1.669 | 1.539 |
| RISK_probe | H2 | 71.99% | -47.58% | 680 | 680 | True | 38.52% | 1.648 | 1.513 |
| risk_quota6 | F0 | 74.80% | -46.56% | 511 | 511 | True | 38.59% | 1.689 | 1.607 |
| risk_quota6 | H2 | 73.43% | -46.73% | 674 | 674 | True | 38.57% | 1.669 | 1.571 |
| risk_quota6_original | F0 | 73.47% | -47.94% | 680 | 680 | True | 38.53% | 1.671 | 1.532 |
| risk_quota6_original | H2 | 72.74% | -47.76% | 680 | 680 | True | 38.53% | 1.659 | 1.523 |

修復為原peak-to-recovery，未修復另列；Sharpe252日/rf0。年度已參與研究，非全新樣本外。

## 成交、資金與集中

| 候選 | 策略 | 委託 | 成交 | 票成交率 | 年化雙邊換手 | 費用NT$ | 平均曝險 |
|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 17211 | 11996 | 69.70% | 56.30 | 65,538,963 | 77.66% |
| RISK_probe | H2 | 17154 | 12033 | 70.15% | 56.28 | 62,456,471 | 77.88% |
| risk_quota6 | F0 | 16525 | 11528 | 69.76% | 55.34 | 69,118,855 | 77.53% |
| risk_quota6 | H2 | 16489 | 11611 | 70.42% | 55.50 | 65,987,263 | 77.71% |
| risk_quota6_original | F0 | 17270 | 12027 | 69.64% | 56.33 | 65,590,212 | 77.75% |
| risk_quota6_original | H2 | 17152 | 12054 | 70.28% | 56.29 | 64,585,622 | 77.97% |

| 候選 | 策略 | 經濟現金 | 銀行現金 | 應收 | 應付 | 盤前confirmed | 預留 | 未預留 |
|---|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 22.34% | 22.35% | 22.98% | 22.99% | 22.33% | 17.46% | 4.87% |
| RISK_probe | H2 | 22.12% | 22.13% | 22.97% | 22.98% | 22.11% | 17.29% | 4.82% |
| risk_quota6 | F0 | 22.47% | 22.48% | 22.58% | 22.59% | 22.46% | 17.11% | 5.34% |
| risk_quota6 | H2 | 22.29% | 22.30% | 22.64% | 22.66% | 22.28% | 16.98% | 5.30% |
| risk_quota6_original | F0 | 22.25% | 22.26% | 22.99% | 23.00% | 22.24% | 17.46% | 4.78% |
| risk_quota6_original | H2 | 22.03% | 22.05% | 22.97% | 22.98% | 22.02% | 17.26% | 4.76% |

現金為每日金額/當日NAV平均，各概念分開。新帳戶現金表另列未成預留/NAV；原4份沿既有現金摘要，空白新欄不是0。提價後每個新帳戶以自己持倉與現金生成後續委託，未複製原未來清單，也未將影子額外觸價或標記收益加回NAV。account_differences列首次NAV差、期末/累積費用/委託/平均曝險差，stock_pnl_differences列後續逐股差；這些是整個路徑差，不能拆成可加回的因果收益。

三組平均曝險僅增加約0.18～0.22百分點，期末財富卻減少約3.75%～6.84%，沒有達成以資金活化提高複利的目標。累積費用下降約NT$100萬～313萬，不能解讀為單筆費率更便宜：費率固定35bps，帳戶規模與後續交易路徑已不同。MDD有升有降，沒有一致保護效果，也不拿微幅MDD改善覆蓋本輪複利退步。

| 候選 | 策略 | 最大單股 | 最大前三持倉 | 第一獲利股/正利 | 前三獲利股/正利 | 正貢獻股數 |
|---|---|---|---|---|---|---|
| RISK_probe | F0 | 62.68% | 85.65% | 11.13% | 20.84% | 242 |
| RISK_probe | H2 | 62.70% | 85.53% | 11.22% | 20.89% | 242 |
| risk_quota6 | F0 | 62.68% | 85.49% | 11.14% | 20.82% | 246 |
| risk_quota6 | H2 | 62.68% | 85.75% | 11.26% | 20.90% | 244 |
| risk_quota6_original | F0 | 62.70% | 85.76% | 11.08% | 20.85% | 244 |
| risk_quota6_original | H2 | 62.70% | 85.64% | 11.20% | 20.92% | 243 |

| 新H2候選 | 前三獲利股代碼 | 淨P&L NT$ |
|---|---|---|
| RISK_probe | 1519 | 34,226,647 |
| RISK_probe | 2344 | 16,474,575 |
| RISK_probe | 2408 | 13,022,685 |
| risk_quota6 | 1519 | 36,806,205 |
| risk_quota6 | 2344 | 17,527,577 |
| risk_quota6 | 2408 | 14,000,841 |
| risk_quota6_original | 1519 | 35,369,565 |
| risk_quota6_original | 2344 | 17,130,449 |
| risk_quota6_original | 2408 | 13,532,152 |

前十在top_profit_stocks，全集在ledger/stock_attribution；高單股/獲利集中仍保留，不能以參與股票多掩蓋。exit_reentry為賣股code-day找下一不同日BUY及5/20session，重複SELL可共用下一BUY；期末右設限另列完整20session分母。

## H2覆蓋與未觸發分母

| 候選 | 恢復正目標需求觀察 | 達原量價門檻 | 原排序選中 | H2改價raw parent | 實際提交parent |
|---|---|---|---|---|---|
| RISK_probe | 739 | 415 | 393 | 393 | 313 |
| risk_quota6 | 720 | 404 | 404 | 404 | 314 |
| risk_quota6_original | 728 | 410 | 410 | 410 | 316 |

| 候選 | 配對舊已成恢復parent | 新限價較舊高 | 新提交股數較舊小 |
|---|---|---|---|
| RISK_probe | 187 | 187 | 176 |
| risk_quota6 | 189 | 189 | 180 |
| risk_quota6_original | 189 | 189 | 165 |

recovery_funnel以正target且正原需求的股票×日為分母，按scene/原未提交原因列eligible、selected、H2套用及submitted；包含INVALID_MARK、BELOW_ORIGINAL_GATE、INTENT_CAP_OR_PRIORITY、NO_PREOPEN_FUNDING_OR_LOT及UNKNOWN_RESTORE若實際存在。未出現類別不宣稱有樣本。target0/原restore0已被原風控禁止、未形成正BUY需求，不混入H2分母；本記錄未保存全部非持有/無目標股票×日的逐股禁買歸因，該分解不可得，不以0補造。

recovery_scene_summary按BUY場景及SELL列票數、未成、成交額/費用與原零/正持倉；raw parent與整零子票不能相加。matched_original_recovery只配對同股同日且原risk_recovery，保留原已成/限價/股數與新資料；沒有用這些配對來決定改價。新舊帳戶資產與持倉會分岔，股數縮小並非全由價格造成。三套實際quantity_reference=mark：相同當時需求的原始股數仍按參考價算，提價本身不先將原始股數減1%；同股數所需預留由.99提高至1.00，再由原ranked_cash/lot機制決定可付股數。測試亦涵蓋limit-reference邊界，但不是這三個實際帳戶設定，不混作實際縮量來源。

提高成交機會同時會提高已成買單的可接受價格、占用不同買力並改變後續持倉；只看新增觸價不夠。本輪以完整帳戶判定均無複利優勢，逐股/年度/場景差可查，但未識別可相加的純價格成本、純資金排擠或純持有因果效果。稀疏且集中的舊H2診斷不能推廣成保證獲利。

## 驗證、2026與停止

DECLARATION在新結果前固定，402份發布與405份本機receipt metadata去重無精確H2帳戶；只新增3完整歷史帳戶，原3F0/0050及H1/X等COMPLETE均未重跑。新orders/fills/holdings/每日現金/NAV/績效、Controller/Planner及recovery事件完整發布。Verifier讀保存結果獨立驗公司行動/股數、OHLC最早venue價/tick/status、15票、grossT+2/盤前預留及43標量/年度；另由原特徵獨立計算probe restore-quarter狀態驗每筆恢復判定，不跑策略帳戶。

2026新增/載入/選擇=0。既有2026截至2026-10-12已曝光，仍只是既有診斷，本輪不宣稱修復其落後。沒有新25bps/OLHC/1.005/1.01/H1×H2/H2×X/年份/贏家規則。Champion與既有FREEZE不換；FORWARD真未見WAITING、LIVE/C2/C3 DEFERRED。

PIT/vintage、synthetic公司行動、缺價carry mark、整零venue、T+2銀行日界/券商買力、排隊與容量沿原研究簡化；35bps含總摩擦不另疊稅，成本敏感度只引用[前案](../c1-cost25-20261019/REPORT.md)，不是新H2費率穩健性。高缺價權重/集中仍是限制，研究績效不是實盤認證，不補raw/逐筆/簿。

`python CODE/run_h2.py`僅historical，同fingerprint精確REUSE；`python tools/h2_research.py publish|report|verify`整理/核對保存結果。來源身份與INPUT綁定，舊4對照維持原位置/hash，原資料沿DATA索引/本機設定，新3ledger可攜。必要合成案例補實際parking、quota6_original及partial/previousUNKNOWN，原review無實質缺陷並由root核帳採納；不另派審查或重算。

既有readonly reviewer僅讀5來源/測試；L3請求SolHigh，observed model/effort/token/cache/費用UNKNOWN，Jev0。followup空回傳，helper final證明執行，strict response.target仍BLOCKED_NATIVE_RECEIPT；不偽造/重送/改SDK或治理。Workboard無可辨識原生入口，未同步；最小後續既有操作者/Jarvis補同job/stage實際回執，不改網站/接線、不另發訊息。

本機tests/package、研究VERIFIED、LOCAL_VALIDATION及exact-source-SHA CI分列同TASK，未核實不報PASS。固定H2無優勢即結案，原Writer交付後停止，原Agent驗收PENDING；不自行開下一研究。
