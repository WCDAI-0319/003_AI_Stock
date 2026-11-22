# 模型架構與目前版本

## 2026-11-22 003 ADD／011 定版與凍結

使用者選定 **ADD／011** 為 003 的定版策略。以現有原 ADD 的選股、加碼優先順序、最多 15 檔有效持倉、盤前買力、成交與費稅規則為凍結基準。後續工作專注同版紙上接續、日結與驗收。

程式來源固定為 `581fb8c12a64a4908fd59e0cad72055407d052d8`，逐檔核對 [程式指紋](../RESULTS/tw-add-paper-cutover-and-comparison-20261122/ADD_PROGRAM_IDENTITY.json)。沿 [接續操作](../RESULTS/tw-add-paper-cutover-and-comparison-20261122/HANDOFF.md) 讀回原 21:00 排程及最新有效帳本，先完成已封存的 193 計畫，再用同一帳戶產生下一交易日的 ADD 計畫。正式紙上生效及首次日結以 [原工單狀態](../RESULTS/tw-add-paper-cutover-and-comparison-20261122/STATE.md) 和原排程回執為準。

以下是較早的版本與研究紀錄。ADD 的近期同期回放見 [比較報告](../RESULTS/tw-add-paper-cutover-and-comparison-20261122/REPORT.md)。

## 2026-11-12 使用者選定新研究基準與持倉變化風險研究

使用者已選193原訊號＋取消每日15票上限＋最多15個至少1股持倉為後續研究基準；不足1股合成餘額不占位，但數量與估值仍留帳，不代表清倉或已解決真實權益／成交。配置與來源指標見[研究基準決策](../MODEL/research_baselines/193_holdings15_20261112.json)，前案plain_15完整模型為220.566153倍／年化82.2430%／MDD -52.4960%。這是研究採用，尚未部署紙上runtime，不倒改舊Freeze／帳本。

下一單[tw-193-holdings15-deterioration-overlay-20261112](../RESULTS/tw-193-holdings15-deterioration-overlay-20261112/TASK.md)已發布待原C2受理：以新基準比較自身持倉集體變化／加速度與市場快速惡化警報，少量交叉與恢復，候選各自完整連續重算。2026封存，不再重選持股上限。原紙上中央INPUT／STATE保留原身份，發布不等於啟動。


本檔合併架構、介面與版本選擇，不另維護 ARCHITECTURE.md。策略數值與參數由版本 JSON 管；績效與限制由 [主報告](../RESULTS/c1_execution_activation_20261014/REPORT.md) 管。

## 使用者選定的台股紙上策略

2026-11-10 使用者選定 **193 倍版** `original_A_strong_recycle`。以歷史帳戶 `c7c57a57e07f1034009d8d13` 綁定原規則。核心權重採完整自然漂移，名單相同且資料有效即按相對漲跌更新。弱勢股的新買及加碼均擋，0050 豁免；大盤連續兩日符合 UP 的條件仍用於強勢再配置。其餘依[原帳戶規則與指紋](../RESULTS/c1-target-research-20261026/HISTORICAL_RESULT_original_A_strong_recycle.json)。

新委託與模擬成交使用富邦牌告手續費雙邊各 0.1425%，整股逐票最低 NT$20，盤中零股 NT$1；普通股票賣出稅 0.30%，0050 賣出稅 0.10%。買進預留為股數乘限價再加手續費。成交後以成交額計費稅，按原 T+2 淨額交割。折讓、取整及實際分批併筆以已驗券商對帳單為準。[富邦一般費率](https://www.fbs.com.tw/DomesticStocks/DomesticStocks) · [富邦零股說明](https://www.fubon.com/securities/LT-home/index.html) · [證交所交易制度](https://www.twse.com.tw/zh/products/system/trading.html)

2026-11-11 已在同一正式 Library 帳本第 10 版生效。依使用者授權，自 11/05 空倉起點事後回算至 11/10，完整控制器與 11/11 五票已封存，標記 RETROSPECTIVE_MODEL_MIGRATION；不能當當時前瞻績效。舊歷史研究帳與原 193 倍的歷史回測仍保留單邊 35 bps，不以新費率回寫。原 21:00 排程已切換，當晚自然觸發仍待驗。[正式切換與驗收證據](../RESULTS/paper-daily-auto-refresh-20261109/REPORT.md)；[部署原碼](../CODE/portable193/README.md)。

## 160 倍研究基準的歷史執行規格

已完成[強勢資金再配置版可復刻規格](STRATEGY_160X_IMPLEMENTATION.md)，逐項對照固定來源的選股、權重、風險、票數、買力與權益處理。這是使用者選定基準的落實文件，不更換下方正式Champion；完整新實股績效仍未完成。停止以補齊全體歷史缺口作為規格交付前置。

## 架構與介面

```text
PIT 資料／固定 targets
  → 選股權重與可用風險訊號
  → 可替換 Controller：曝險與再進場
  → 可替換 Planner：盤前標的／股數／價格／買力預留／實際票數
  → 預定條件成交模擬
  → SettlementBook：現金、應收、應付與交割日曆
  → 同一連續帳戶的持倉、NAV、績效與股票貢獻
```

| 責任 | 現有介面／實作 | 邊界 |
|---|---|---|
| 輸入與結果身分 | CODE/repository_runtime.py、DATA/SOURCE_MANIFEST.json | 綁輸入、日期／股號、日曆與來源 hash，精確同設定复用結果 |
| 選股訊號 | CODE/research_70x、CODE/c1_independent_cash/signals_cash.py | 既有固定核心；新假說用新工作副本 |
| 曝險控制 | simulate 的 controller、CODE/c1_risk_2341_20261014/risk_rules.py | 使用決策前可得訊號；未知不能冒稱風險解除 |
| 盤前規劃 | simulate 的 planner、CODE/c1_execution_activation_20261014/execution_policy.py | 一次計畫；經濟意圖與整張／零股實際票數分開 |
| 成交與帳務 | CODE/c1_execution_activation_20261014/engine_activation.py 及其帳務依賴 | 既有預定價格路徑；買力預留與交割日帳不能混成實盤認證 |
| 績效與驗證 | 已完成 RESULTS 明細、CODE/c1_risk_2341_20261014/verify_ledgers.py | 共用連續帳戶、成本與基準，不能拼接各年最佳 |

保持現有 Controller／Planner 可替換介面，不預建 002 十個模組／十四條 lane。當有第二種實際實作或獨立維護需求時，再拆 CODE 模組；變更介面／帳務的理由與檢查記在該次 TASK。

## 目前版本

唯一目前版本：[c1_execution_activation_20261014/strategies.json](c1_execution_activation_20261014/strategies.json)。2017–2025 選參數；四個 profile 為 preopen、settled、preopen_risk、settled_risk。前兩個保留不同資金政策，後兩個為局部風控取捨。

這一版本實際票數上限 15，使用者允許上限 15／20／25／30 均可沿用。限制與新研究目標見 [SPEC](../CENTRAL/SPEC.md)，詳盡參數只讀版本檔。

原 FREEZE、C1_FIXED_RULE、strategies.json 均保持身分，不因文件合併重新選參數。版本的輸入／來源綁定與舊 hash 保留；新研究另建版本，不改既有數字。

2026 至 10/12 已曝光，屬診斷期間；完整研究沿革與相異口徑從 [研究索引](../RESULTS/RESEARCH_INDEX.md) 進入。

P4前綴研究候選另存[c1_p4_walkforward_20261016](c1_p4_walkforward_20261016/strategies.json)，不替換上述目前版本。新增prefix選擇器只讀完成年度分數；沿用P3 Controller、P1 Planner及共同連續帳戶，沒有預建新架構。該輪固定P3是當時歷史最高複利；P4只是明示冷啟動／族偏誤的前綴協定，2026同規則診斷不能稱新OOS。更新資料與未見區間比較方式見[PROSPECTIVE](../RESULTS/c1-p4-walkforward-20261016/PROSPECTIVE.json)。

前一輪10bps研究版本：[c1_integrate_20261016](c1_integrate_20261016/strategies.json)。preopen P3→RISK probe→quota6＋原parking gate，同一帳戶514.436168倍／9勝；2026+64.5827%仍輸P3與0050，未替換Champion。可攜重播CODE/replay_c1_integrate.py先核已發布receipt，不重跑相同帳戶；新輸入用獨立manifest。研究結果及負例只在[原報告](../RESULTS/c1-integrate-preopen-jev-20261016/REPORT.md)，不增加架構／history副本。

目前35bps研究採[修復後來源](../RESULTS/c1-data-integrity-repair-20261021/INPUT_MANIFEST.json)：三家族×F0/X_local皆8/9，2025落後0050；原X_local9/9、159.88～168.74倍僅屬舊資料身份，已撤回作為當前結論。修復後歷史最佳risk_quota6/X_local為161.430735倍，F0為144.210275倍。[本輪有限改善](../RESULTS/c1-repaired-baseline-research-20261021/REPORT.md)的F0 cash_bridge／deadband為149.656069／149.388461倍，組合148.746179；X三改法未勝原版。已曝光2026截至10/12單年：原F0+50.2106%、X+37.1533%、兩個歷史先選新F0+54.2301%／+50.8493%，皆輸0050+76.2916%，並非新OOS。六個2026基準來源更新後逐日NAV與舊結果等價；新規則／完整帳戶身份見[凍結](../RESULTS/c1-repaired-baseline-research-20261021/HISTORICAL_FREEZE.json)／[索引](../RESULTS/c1-repaired-baseline-research-20261021/LEDGER_INDEX.json)。不替換唯一目前Champion/FREEZE，與舊10bps514倍口徑分開。交付與CI狀態見當前STATE。
