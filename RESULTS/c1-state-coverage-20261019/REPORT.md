# 原歷史面板：代碼×盤前日狀態覆蓋與相鄰轉移

本輪只補原面板覆蓋／轉移：2,040代碼×2,194日期＝4,475,760觀察，已知個股價格條件3,560,984（79.56%），其餘UNKNOWN。這不是全市場、可交易母體、預測準確率或新增策略績效。零帳戶、零策略模擬、零帳戶重播、零新2026。

## 原身分與分母

原面板2017-01-03～2025-12-31，保留全部2,040代碼，無候選/持倉/委託/成交/收益篩選；0050同時是原市場代理，也是個股分類矩陣中的一欄，完整分母包含它。另提供0050與其他2,039代碼分層，不能將三個重疊scope相加。其他代碼的證券種類未另認證，面板固定codes也不等於每個日期全上市櫃、仍掛牌或可交易宇宙。

歷史原SEAM offset=0；本次runner限該固定軸，不宣稱可直接處理非零offset的其他期間。j=t-1+offset；首日t0沒有前收，2,040筆全UNKNOWN並保留。一般observe函式的非零offset另有合成案例，不表示本輪使用前史或2026。原2193市場觀察是策略從t1開始的保存統計，與本輪2194面板日期不同，不能要求兩分母相等。

最後觀察日2025-12-31只用signal_date=2025-12-30，未提前用當日收盤。原六欄特徵直接讀既有historical cache（SHA3ffda7e…），不重建特徵或呼叫Controller/Planner/策略。面板、dates/codes、日曆、原分類Gitblob、alpha來源、cache及原inputs身份都在DECLARATION／receipt綁定。

## 原分類覆蓋

市場原UP/DOWN/MIXED/UNKNOWN與個股原STRONG/WEAK/MIXED/UNKNOWN完全沿原碼，確認仍是連續兩個UP。MIXED只表示原兩條價格條件未同向，不稱已驗證震盪市；沒有新轉折狀態。市場使用coverage60，個股使用coverage20與0050 coverage20，因此市場UNKNOWN與個股已知可以同時成立，不能額外強制全部UNKNOWN。

| 個股原狀態 | 代碼×日觀察 | 完整分母比例 |
|---|---|---|
| UNKNOWN | 914,776 | 20.44% |
| STRONG | 1,108,217 | 24.76% |
| WEAK | 1,417,826 | 31.68% |
| MIXED | 1,034,941 | 23.12% |

| 市場原狀態 | UNKNOWN | STRONG | WEAK | MIXED |
|---|---|---|---|---|
| UNKNOWN | 115,046 | 46,873 | 49,454 | 33,427 |
| UP | 459,486 | 579,593 | 810,729 | 592,072 |
| DOWN | 213,468 | 260,146 | 346,872 | 279,074 |
| MIXED | 126,776 | 221,605 | 210,771 | 130,368 |

joint_coverage是同一盤前時點的市場×個股代碼日，不是新市場日樣本數；stock_coverage含三種scope，daily/code/annual_coverage保留全部日期、代碼與固定2017～2025分層，沒有按結果挑年份。0050自身相對r20為0，因此依原個股定義不會是WEAK；不能把其結果當另一獨立市場驗證。

| 互斥診斷原因 | 觀察數 |
|---|---|
| KNOWN | 3,560,984 |
| INITIAL_NO_SIGNAL | 2,040 |
| STOCK_COVERAGE20 | 871,416 |
| PROXY_COVERAGE20 | 40,920 |
| NONFINITE_INDEX | 0 |
| NONFINITE_MA20 | 0 |
| NONFINITE_RELATIVE20 | 400 |

UNKNOWN原因只是可重現的診斷優先序：首日無signal→個股coverage→代理coverage→價格/ma/相對報酬非有限值；沒有更改分類。flag_failures另列原始條件失敗，可重疊，不可加總為獨立UNKNOWN樣本。coverage是原歷史報價覆蓋條件，調整座標有原forward-fill；已知分類不等於當時行情新鮮、標的可交易或原PIT/vintage已被全面認證。

## 同股、相鄰盤前轉移

| 配對狀態／未有效配對原因 | 代碼×日觀察 |
|---|---|
| INITIAL_NO_PREVIOUS | 2,040 |
| CALENDAR_GAP | 18,360 |
| UNKNOWN_BOTH | 900,858 |
| UNKNOWN_PREVIOUS | 8,536 |
| UNKNOWN_CURRENT | 6,737 |
| KNOWN_ADJACENT | 3,539,229 |

全部4,475,760當前觀察分解為2,040首筆無前值與4,473,720潛在區間；原保存日曆位置差不為1共有9段。只有原日曆位置差1才形成本輪相鄰配對。UNKNOWN_BOTH/PREVIOUS/CURRENT保留為缺訊相關配對；KNOWN_ADJACENT才有兩端都已知。不能越過UNKNOWN找最後已知狀態，也不能跨原日曆位置缺口拼接，不按自然日差判缺口。

重要日曆口徑：此既有日曆是observed market sessions加官方settlement-only日，並非純開市日曆。九段間隔全部僅含原檔已明列的兩個settlement-only日期，因此18,360筆CALENDAR_GAP是依本輪事前固定「原日曆位置差1」保守排除的區間，不代表18,360筆遺失行情或股票缺訊。calendar_gaps列中間日期及原metadata對應；沒有補造非交易日股票觀察、改原日曆或改轉移門檻。原2UP仍沿特徵列順序，此轉移診斷標記不增加原分類/確認/交易規則的日曆門檻。

| 前觀察 | 後觀察 | 原日曆位置差 | 中間全為原列settlement-only |
|---|---|---|---|
| 2017-01-24 | 2017-02-02 | 3 | True |
| 2018-02-12 | 2018-02-21 | 3 | True |
| 2019-01-30 | 2019-02-11 | 3 | True |
| 2020-01-20 | 2020-01-30 | 3 | True |
| 2021-02-05 | 2021-02-17 | 3 | True |
| 2022-01-26 | 2022-02-07 | 3 | True |
| 2023-01-17 | 2023-01-30 | 3 | True |
| 2024-02-05 | 2024-02-15 | 3 | True |
| 2025-01-22 | 2025-02-03 | 3 | True |

| 前狀態→後狀態 | UNKNOWN | STRONG | WEAK | MIXED |
|---|---|---|---|---|
| UNKNOWN | 900,858 | 2,711 | 3,242 | 2,583 |
| STRONG | 1,496 | 932,578 | 24,285 | 146,790 |
| WEAK | 3,096 | 26,170 | 1,209,152 | 171,155 |
| MIXED | 2,145 | 144,211 | 174,048 | 710,840 |

transition_matrix含所有相鄰配對（包括UNKNOWN）的矩陣與各前狀態分母；另列兩端已知條件機率，沒有分母用空值而非0。它們是描述性轉移，不是對未來收益的預測，也沒有新牛熊／轉折真值標籤。同股跨日及不同股票同日高度相關，這些觀察不能當獨立試驗。原完整from/to日期、同code欄位及狀態/reason保存在transitions.npz，可由索引追溯每筆，首筆不冒造前日期。

## 已完成統計直接復用

舊市場2193觀察：UP1197、DOWN539、MIXED338、UNKNOWN119，UP確認1102/待確認95、轉換284/5交易日內反轉140，完全引用[state_diagnostics](../state-entry-exit-research-20261017/state_diagnostics.csv)。本輪未重算該市場彙總或把它當新成果；TRANSITION_DIAGNOSTIC只是舊彙總列，不是第五個盤前類別。

舊[scene_matrix](../state-entry-exit-research-20261017/scene_matrix.csv)3462列是五候選/情境的實際提交BUY/SELL子票統計，不是股票×日，候選間同股同日亦重複。舊分段、前綴、KPI與研究報告按原hash引用，沒有重算委託統計、帳戶或重開已完成的M/I/MI、X/消融、H1/H2。REUSED_STATISTICS保存精確引用；原價格四態子集與本輪面板覆蓋COMPLETE不代表整個事前狀態辨識Roadmap完成。

## 重現、驗證與限制

panel_data含classifications.npz、transitions.npz、SCHEMA及原receipt。分類矩陣date-major/code-minor，附原codes、觀察/前收日期與index、原條件bits；不發布價格、目標或帳戶raw。bit欄用於保存產物的獨立分類核對，原數值來源由既有feature-cache hash綁定；這不是重算原特徵或獨立重新認證原始行情。

驗證器只讀保存陣列與身份資料，以獨立布林邏輯核原分類、coverage/UNKNOWN、2UP、日期/offset與全部彙總；逐同code欄核相鄰與缺訊原因，所有CSV分母分解對應保存矩陣。來源hash核對不載入新的2026或重跑原委託統計。合成案例核邊界、非有限、初始、前收/future mutation、非零offset函式與UNKNOWN/gap/恢復配對。tests/package、VERIFIED/LOCAL_VALIDATION和exact-source-SHA CI分列同TASK。

`python CODE/run_state_coverage.py`讀固定既有歷史cache、輸出一份新診斷，同fingerprint則精確REUSE；cache缺失/身份不符就回報，不自建或改資料。`python tools/state_coverage_research.py publish|report|verify`發布/彙總/核對保存產物，不呼叫交易引擎。DECLARATION於結果前固定，沒有參數/價格/確認期網格或候選/年度選優。

沒有收益、預測正確率或辨識延遲認證；缺原G即時總經資料不能補GREEN，未新增總經G或完整牛熊分類器。既有2026已曝光，本輪新增/載入/選擇0；Champion/FREEZE不換，FORWARD真未見WAITING、LIVE/C2/C3 DEFERRED。面板範圍、缺值/ffill、PIT/vintage及當時可交易性仍是來源限制。

既有readonly reviewer讀5來源/測試，root確認固定historical offset0並補UNKNOWN→known相鄰案例後採納。請求L3/SolHigh，observed model/effort/token/cache/成本UNKNOWN、Jev0。原生followup空回傳，helper final證明執行，strict response.target仍BLOCKED_NATIVE_RECEIPT，不偽造/重送/改SDK或治理。Codex Workboard無可辨識入口/未同步；宿主mirror/job-stage實際回執本harness不可得、狀態UNKNOWN，兩層分開，不稱對方未同步或已完成。最小後續為既有操作者/Jarvis補原job/stage真回執，不改網站/接線、不另發訊息。

本固定面板診斷完成後原Writer停止，原Agent驗收PENDING；不自行新增交易研究、狀態規則或下一任務。
