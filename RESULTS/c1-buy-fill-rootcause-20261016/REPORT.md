# C1買單未成交：根因、限價影子觸價與機會成本

**結論：原模型裡主要是限價未觸，但不能把所有未成買單都當成值得追價的獲利。** 歷史35bps未成名目約92.34%～93.10%屬A限價、6.49%～7.24%屬C事件/資料，B時段約0.41%～0.46%。2026 A約86.07%～87.20%、C約12.80%～13.93%。D資金/資格及E無法解釋在已提交BUY的模型帳單中為0；未獲配買力而根本沒提交的需求另外列，不能混為同一問題。

只診斷五套固定preopen。20份35/10bps原BUY資料，81,215票；35bps共有22,224個日parent、88,896條四係數影子parent、252,258條episode報酬紀錄。五套兩期間共11,900日的原Controller/Planner批次**全部精確重建，0 mismatch**。沒有重跑策略、改選股/風險/價格/帳務、選winner或更新Champion/FREEZE；新策略帳戶=0。

## 名目、票、parent、episode與資金口徑

未成名目＝原BUY失敗child quantity×原limit，分母為所有BUY quantity×原limit；不含35bps。已成實價金額＝fills.quantity×fills.price，買得比限價便宜的差額不是未成交。預留＝quantity×limit×1.0035。ticket包括整張/零股拆票及未成；parent按candidate/period/date/parent_intent合併。同parent兩子票一成一失敗是PARTIAL，不冒充完全未成。

未觸價/後續報酬會跨日重複：原目標保持正、首次BUY失敗開始episode，直到任何原BUY成交或目標消失；只以首次attempt計一次機會。另逐股/候選/horizon按時間先後保留非重疊樣本（next t>last t+h），**先選樣本再看未來收益/缺價**；反覆掛單名目流量不當成獨立本金、獲利或可相加績效。不同候選大量共用同股票日期，五套一致不是五次獨立統計驗證。

| 候選/歷史 | BUY日parent | 有未成child的parent | 未成episode首次 | 重複parent attempts |
|---|---|---|---|---|
| P3 | 4117 | 1793 | 1186 | 1239 |
| CAPITAL_quota6 | 3923 | 1735 | 1116 | 1261 |
| RISK_probe | 4195 | 1831 | 1228 | 1261 |
| risk_quota6 | 3979 | 1744 | 1141 | 1261 |
| risk_quota6_original | 4205 | 1833 | 1228 | 1268 |

## 原因分解：精確到研究模型，不是券商成交認證

A＝有效ordinary OHLC低價仍高於原limit。B＝日內低價可觸，但指定venue時段最小代理價高於limit；本樣本B均為2020-10-26前的ODD_AFTERHOURS只看收盤代理，不能用全天低價證明可成交。C＝原engine LOCKED_LIMIT/INVALID_BAR/STALE_ACTION/STALE_MARK；這些情形即使提高限價也不當成合格成交。D檢合法tick/預留資格/路徑，E保留仍無法解釋者。原UNFILLED只是狀態，先核價格/時段才分原因。

| 2017–2025 | BUY票 | 未成票 | 35bps未成名目/BUY | 10bps參照 | A占未成名目 | B占未成名目 | C占未成名目 |
|---|---|---|---|---|---|---|---|
| P3 | 7625 | 2938 | 30.1465% | 30.2350% | 92.34% | 0.42% | 7.24% |
| CAPITAL_quota6 | 7312 | 2850 | 29.8015% | 29.7968% | 92.37% | 0.42% | 7.21% |
| RISK_probe | 7773 | 2987 | 29.4072% | 29.5190% | 92.45% | 0.46% | 7.09% |
| risk_quota6 | 7432 | 2854 | 29.1115% | 29.2667% | 93.10% | 0.41% | 6.49% |
| risk_quota6_original | 7815 | 3004 | 29.3632% | 29.3386% | 92.46% | 0.45% | 7.09% |

| 2026至10/12 | BUY票 | 未成票 | 35bps未成名目/BUY | 10bps參照 | A占未成名目 | B占未成名目 | C占未成名目 |
|---|---|---|---|---|---|---|---|
| P3 | 487 | 185 | 42.6374% | 42.5429% | 86.07% | 0.00% | 13.93% |
| CAPITAL_quota6 | 479 | 181 | 42.7431% | 42.6957% | 86.12% | 0.00% | 13.88% |
| RISK_probe | 495 | 188 | 42.4818% | 42.4530% | 87.05% | 0.00% | 12.95% |
| risk_quota6 | 487 | 189 | 42.9113% | 42.8679% | 87.20% | 0.00% | 12.80% |
| risk_quota6_original | 500 | 190 | 42.5164% | 42.3786% | 87.05% | 0.00% | 12.95% |

P3 2026精確42.6373794%、original42.5164186%，與既有42.64%／42.52%發現吻合。這是累計委託名目流量比例，**不是42%的本金永遠閒置，也不是可追回42%投報**。原因parent多標籤可能重複；reason_shares另列最大未成名目原因作dominant parent的互斥計數，票數/金額各自不重複。

| 期間 | 候選 | C原engine狀態 | 票 | 名目NT$ |
|---|---|---|---|---|
| 2017-2025 | P3 | INVALID_BAR | 7 | 7,588,464 |
| 2017-2025 | P3 | LOCKED_LIMIT | 80 | 214,033,217 |
| 2017-2025 | P3 | STALE_ACTION | 31 | 56,815,494 |
| 2017-2025 | P3 | STALE_MARK | 2 | 2,204,564 |
| 2017-2025 | risk_quota6_original | INVALID_BAR | 9 | 16,462,290 |
| 2017-2025 | risk_quota6_original | LOCKED_LIMIT | 79 | 184,454,995 |
| 2017-2025 | risk_quota6_original | STALE_ACTION | 35 | 64,002,973 |
| 2017-2025 | risk_quota6_original | STALE_MARK | 8 | 10,830,019 |
| 2026 | P3 | INVALID_BAR | 1 | 110,625 |
| 2026 | P3 | LOCKED_LIMIT | 18 | 3,456,769 |
| 2026 | P3 | STALE_ACTION | 2 | 312,694 |
| 2026 | risk_quota6_original | INVALID_BAR | 1 | 106,200 |
| 2026 | risk_quota6_original | LOCKED_LIMIT | 18 | 2,986,791 |
| 2026 | risk_quota6_original | STALE_ACTION | 3 | 348,611 |

資料庫沒有真實逐筆/排隊/普通與零股委託簿。所有A/B/C/D/E都是**模型內/ordinary OHLC PROXY**；實盤原因及排隊容量UNKNOWN。模型D=0不代表富邦/玉山已接受相同盤前買力。原始委託本身也是研究模擬，沒有被說成真券商回報。OHLC與OLHC都是假設路徑，不能當真實時鐘。

## 四個限價：固定原parent預留與15票的shadow

只對原已提交BUY parents測0.99/1/1.005/1.01×原盤前參考價；合法tick BUY向下取整。每parent預留上限和原提交股數上限固定，較高limit重新算可買股數、整零拆票，再連同原SELL意圖按原順序映射同一15票。**不使用當天未成SELL，不重分配其他parent或未預留款**。所有重排預留≤原確認額、單parent≤原預留、實際≤15；本樣本沒有因此截掉原SELL量。原股票限價通常0.99，停泊0050原是1.00，因此全BUY的0.99情境不是原停泊設定完全不變的重播。

價格可觸欄固定原票/venue而只改limit，標為**僅價格可觸/資金未驗**。保守預留欄已重新算股數與拆票，只表示單批原帳戶預留算術與代理時段可行，**不是FILLED**。新增量按max(影子可觸股數−原實際已成股數,0)，也記錄max(原已成−影子可觸,0)的損失，避免只看新增好處。提高到1.00/1.005/1.01平均保留原提交股數約98.9%/98.5%/98.0%；原已成交的買單也可能變貴或縮量。

| 期間 | 候選 | 係數 | 僅價格可觸新增票 | 預留可行新增日parent | 新增量×原限價流量NT$ | 保留原股數 |
|---|---|---|---|---|---|---|
| 2017-2025 | P3 | 1.0 | 988 | 664 | 1,413,780,970 | 98.90% |
| 2017-2025 | P3 | 1.005 | 1383 | 910 | 1,865,938,198 | 98.50% |
| 2017-2025 | P3 | 1.01 | 1703 | 1105 | 2,282,773,225 | 98.01% |
| 2017-2025 | CAPITAL_quota6 | 1.0 | 997 | 669 | 1,483,205,937 | 98.89% |
| 2017-2025 | CAPITAL_quota6 | 1.005 | 1335 | 878 | 1,915,844,159 | 98.49% |
| 2017-2025 | CAPITAL_quota6 | 1.01 | 1627 | 1055 | 2,309,660,747 | 98.01% |
| 2017-2025 | RISK_probe | 1.0 | 989 | 667 | 1,415,961,591 | 98.90% |
| 2017-2025 | RISK_probe | 1.005 | 1373 | 909 | 1,873,261,483 | 98.51% |
| 2017-2025 | RISK_probe | 1.01 | 1713 | 1114 | 2,288,471,067 | 98.02% |
| 2017-2025 | risk_quota6 | 1.0 | 1003 | 675 | 1,547,019,861 | 98.89% |
| 2017-2025 | risk_quota6 | 1.005 | 1328 | 877 | 1,979,691,945 | 98.50% |
| 2017-2025 | risk_quota6 | 1.01 | 1625 | 1055 | 2,379,621,269 | 98.01% |
| 2017-2025 | risk_quota6_original | 1.0 | 1001 | 672 | 1,421,212,451 | 98.91% |
| 2017-2025 | risk_quota6_original | 1.005 | 1383 | 910 | 1,875,937,379 | 98.51% |
| 2017-2025 | risk_quota6_original | 1.01 | 1728 | 1120 | 2,286,583,767 | 98.02% |
| 2026 | P3 | 1.0 | 44 | 33 | 5,901,516 | 98.88% |
| 2026 | P3 | 1.005 | 58 | 44 | 7,920,926 | 98.50% |
| 2026 | P3 | 1.01 | 75 | 57 | 10,355,937 | 98.00% |
| 2026 | CAPITAL_quota6 | 1.0 | 44 | 33 | 5,854,113 | 98.87% |
| 2026 | CAPITAL_quota6 | 1.005 | 58 | 44 | 7,862,077 | 98.49% |
| 2026 | CAPITAL_quota6 | 1.01 | 74 | 56 | 10,231,395 | 98.00% |
| 2026 | RISK_probe | 1.0 | 46 | 34 | 5,842,804 | 98.88% |
| 2026 | RISK_probe | 1.005 | 61 | 46 | 7,773,665 | 98.49% |
| 2026 | RISK_probe | 1.01 | 79 | 59 | 10,114,642 | 98.00% |
| 2026 | risk_quota6 | 1.0 | 47 | 34 | 5,980,026 | 98.87% |
| 2026 | risk_quota6 | 1.005 | 62 | 46 | 7,912,274 | 98.48% |
| 2026 | risk_quota6 | 1.01 | 79 | 58 | 10,308,185 | 97.99% |
| 2026 | risk_quota6_original | 1.0 | 47 | 34 | 5,837,574 | 98.88% |
| 2026 | risk_quota6_original | 1.005 | 62 | 46 | 7,768,054 | 98.49% |
| 2026 | risk_quota6_original | 1.01 | 80 | 59 | 10,111,910 | 97.99% |

四檔含0.99及2025完整值見historical_shadow_limits／2026_shadow_limits；按首次建倉/加碼/風險恢復/0050停泊另列shadow_scene_limits。數額為重複日parent流量，未去重成獨立資本；不能換算NAV pp。真實新增成交下界為0，表列只是本代理路徑與固定分配方案的可能量；原票純價格上限與資金可行parent是不同單位，不直接相減。OLHC只比較觸價股數，本輪收益報價仍按OHLC，不能因兩路徑股數相同就聲稱價格/收益已獲完整路徑認證。

## 5/10/20交易日標記收益與已成交匹配

候選入價為有時段可觸影子票的假設VWAP，並非實際fill。未能觸價者仍在SHADOW_TOUCH的NO_TOUCH分母，另有LIMIT_REFERENCE_ONLY參考收益，後者不是可成交獲利。未來報酬＝future close×自入價後的actions連乘/入價−1；單次買入35bps後＝(1+gross)/1.0035−1，**未包含賣出成本、未假設策略會在第5/10/20日賣出**，不重複加稅。實際退出時間/價/流動性與連續帳戶收益均NOT_ESTIMATED。

所有原未成parent都映射到episode；對尾端不足h日記CENSORED，終點缺價記MISSING_ENDPOINT，原STALEx/INVALID/LOCKED不假設可成交；中間缺價/零量(停牌代理)/公司行動另標，不先剔除股票再算成功率。主統計含這些未知分母；clean sensitivity只篩無action/缺價/零量的既有觀察，並不認證真實公司權利。完整正/負、均數/中位/P10/P90、名目權重、有效/尾端/缺價數見future_returns與scene_return_evidence。

以下是**1.00、首次建倉、新增可觸、episode首次＋逐股非重疊、clean敏感度**的標記收益；不是策略年報酬或可追回績效。括號n為有效觀察，不能跨候選相加。

| 候選 | 5D加權買費後 | 10D加權買費後 | 20D加權買費後 | 10D正收益比例 | 10D毛收益中位數 |
|---|---|---|---|---|---|
| P3 | 1.46% (n=210) | 4.42% (n=203) | 4.05% (n=190) | 51.7% | 0.52% |
| CAPITAL_quota6 | 1.53% (n=209) | 4.63% (n=203) | 3.90% (n=188) | 53.7% | 0.61% |
| RISK_probe | 1.43% (n=186) | 3.67% (n=182) | 3.60% (n=170) | 53.3% | 0.57% |
| risk_quota6 | 0.79% (n=183) | 3.22% (n=177) | 2.14% (n=165) | 52.5% | 0.54% |
| risk_quota6_original | 1.19% (n=183) | 3.56% (n=180) | 3.04% (n=170) | 52.8% | 0.57% |

這組10D勝率約52%～54%、20D僅44%～47%，即使加權均數為正，仍有很多負樣本；不能一律追價。訊號/相對動能用前一觀察r20_i−r20_0050分negative/0to10pp/above10pp/UNKNOWN，未知不填0；風險恢復用每股已知restore stage/step與正目標，未用全universe blocked旗標冒充實際回補。

匹配已成對照只用同candidate、季度、盤前entry scene、原整零venue及前收相對動能bucket，不按未來贏輸挑控制股。對照入價為原實際研究fill VWAP，同35bps買費。下表是all-valid已配對子樣本，與上方clean群組不同；配不到的仍在主分母、不藏掉。這是描述性匹配，並非隨機試驗或已證明因果alpha。

| 候選 | 有效匹配/新觸episode | 新觸10D加權買費後 | 已成匹配對照 | 描述性差 |
|---|---|---|---|---|
| P3 | 195/214 | 3.86% | 1.92% | 1.94pp |
| CAPITAL_quota6 | 194/212 | 4.28% | 1.80% | 2.48pp |
| RISK_probe | 178/189 | 3.44% | 1.21% | 2.23pp |
| risk_quota6 | 178/186 | 2.76% | 1.52% | 1.23pp |
| risk_quota6_original | 177/187 | 3.16% | 1.44% | 1.72pp |

## 資金、未排委託與場景交互

| 歷史候選 | 未成票預留/前NAV | 未預留/前NAV | 主要單預留/前NAV | 停泊預留/前NAV | 原批次差異日 |
|---|---|---|---|---|---|
| P3 | 5.98% | 3.75% | 17.25% | 0.30% | 0 |
| CAPITAL_quota6 | 5.95% | 4.11% | 17.38% | 0.00% | 0 |
| RISK_probe | 5.93% | 4.87% | 17.08% | 0.41% | 0 |
| risk_quota6 | 5.78% | 5.35% | 17.14% | 0.00% | 0 |
| risk_quota6_original | 5.92% | 4.79% | 17.09% | 0.40% | 0 |

三件事分開：(1)已預留但未成，當日收盤釋放，表中約5.8%～6.0%前NAV是日流量平均；(2)原日未預留約3.75%～5.35%前NAV；(3)目標存在但未提交的需求，另按日×股去重。第三項大多是原排序預留後未分到可買1股的額度（原標籤NO_PREOPEN_FUNDING），**不代表整個銀行沒錢**；少數為內部意圖cap/順位或15票截斷。三者不相加當獨立資金或收益。unposted_demand的target gap亦是反覆需求流量，不是額外可用本金。

scenario_matrix交叉原原因×首次/加碼/risk恢復/parking×原venue×前收動能；shadow_scene_limits及matched_filled另分資金/限價/後續收益。quota6改配票、parking改資金留置，但共通的A限價機制未消失；加碼10D條件加權收益跨候選可正可負，不能直接把所有已持有股票一起提價。

## 2025與2026：只能解釋，不能宣稱補回缺口

2025原35bps risk_quota6報酬36.5664%，0050 36.8507%，差約−0.2843pp；當年五套BUY未成名目比例約30.29%～31.25%。同1.00首次建倉clean/nonoverlap10D每套僅17～21個觀察，未成流量及正標記收益不能直接抵掉0.28pp，是否改寫原年報酬須另獲授權完整帳戶重播。沒有2025專用例外。

| 2026診斷/係數1.00 | entry scene | 有效10D數 | 正收益率 | 加權買費後標記 |
|---|---|---|---|---|
| P3 | add_existing | 2 | 50.0% | -20.47% |
| P3 | first_entry | 7 | 42.9% | 12.93% |
| CAPITAL_quota6 | add_existing | 2 | 50.0% | -20.59% |
| CAPITAL_quota6 | first_entry | 7 | 42.9% | 12.56% |
| RISK_probe | add_existing | 2 | 50.0% | -18.06% |
| RISK_probe | first_entry | 6 | 50.0% | 11.98% |
| RISK_probe | risk_recovery | 1 | 0.0% | -6.97% |
| risk_quota6 | add_existing | 2 | 50.0% | -18.15% |
| risk_quota6 | first_entry | 6 | 50.0% | 11.51% |
| risk_quota6 | risk_recovery | 1 | 0.0% | -6.97% |
| risk_quota6_original | add_existing | 2 | 50.0% | -18.06% |
| risk_quota6_original | first_entry | 6 | 50.0% | 11.98% |
| risk_quota6_original | risk_recovery | 1 | 0.0% | -6.97% |

2026截至10/12已曝光，原risk_quota6與0050同35bps差約−26.08pp。新增觸價首次建倉clean/nonoverlap10D只有6～7個；加權雖正但正收益率只有42.9%～50%，風險恢復只有1個且約−6.97%，均不足證明能改善這個差距。HISTORICAL_HYPOTHESES在本輪2026新診斷前已存，不據此換候選、閾值或宣稱新OOS。

## 最多兩個後續研究假說，未執行第二階段

**H1：五候選 × 盤前首次建倉 × 參考價1.00。** 機制根據是原0.99漏掉可觸區間、單批原預留可容納重新取整；歷史新增可觸首次建倉的10D加權標記與配對描述差五者同方向，較加碼一致。若另獲授權，規則須套用所有盤前首次建倉BUY，不能事後只套今天原本會失敗的單；同時承擔原已成買單變貴/縮量及後續持倉/費用。優先驗證的是假說，不是已選出的策略winner。

**H2：三risk候選 × 已知漸進恢復回補 × 參考價1.00。** 可能減少恢復訊號與0.99掛價的雙重延遲；歷史clean/nonoverlap10D僅23～24個、匹配16～17個，名目權重前三股票約56%～59%，樣本小且集中，只列次要探索。2026一個負樣本亦如實保留，不與H1拼接年度最佳。不預設加碼、parking或1.005/1.01全面提高。

top3_symbol_weight_share欄以同scene/coefficient/horizon/sample的all-valid全集計算，作共同集中對照；quality欄只過濾收益統計，不把該集中欄誤認成clean重新計算。H1前三all-valid名目約12%～14%，仍不代表新策略實際股權集中已改善。匹配/影子機制能支撐下一階段可測問題，**不能量化整體可追回收益、超越0050或保證實盤成交**。

## 來源、重現及交付邊界

```powershell
python CODE/c1_buy_diagnostic_20261016/analyze.py --phase historical
python tools/summarize_buy_diagnostic.py --phase historical
python tools/buy_hypothesis_evidence.py --phase historical
# 保持已保存HISTORICAL_HYPOTHESES，再診斷2026
python CODE/c1_buy_diagnostic_20261016/analyze.py --phase 2026
python tools/summarize_buy_diagnostic.py --phase 2026
python tools/buy_hypothesis_evidence.py --phase 2026
python tools/publish_buy_diagnostic.py
python tools/report_buy_diagnostic.py
python tools/verify_buy_diagnostic.py
python tools/run_tests.py
python tools/verify_package.py
```

相同診斷receipt按hash REUSE；分析程式讀原manifest/PIT/price cache，不改舊資料或帳戶。rt.simulate被診斷guard禁用，僅呼叫原Planner重建盤前batch/未排意圖及合成路徑判定，無新策略simulate/execute/NAV。DIAGNOSTIC_INDEX綁20個compact診斷bundle，ANALYSIS_IDENTITY綁來源碼/原price-input hash/摘要/歷史假說；未複製完整舊wallet、raw panel、cache或另建治理流程。

PIT available_at/vintage與2026舊營收來源、合成公司行動單位/缺價carry、ordinary OHLC替零股/排隊、T+2模型日界線與券商10點可用/容量仍有限制。真實需券商支援/逐筆資料之處只列UNKNOWN，不為補齊raw中斷診斷或擅自啟動LIVE。研究報酬與機會分布都不是實盤績效。

單一原Writer／價格及帳務分析者；helper0，固定SOL_HIGH而Jev API0／無key讀取。宿主model/effort/root token UNKNOWN。必要合成/來源/資金/去重/無新回測檢查與exact-SHA CI見TASK／VERIFIED／JOB_STATE；完成只到診斷，停止等待使用者決定第二階段，不主動派工、改策略、下單或送Slack。
