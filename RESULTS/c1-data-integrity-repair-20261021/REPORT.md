# C1 歷史行情完整性修復：固定七帳戶 checkpoint

已證實兩日 **TWSE 行情批次在原始 ZIP 中缺列**；補入官方實際行情並重建價格依賴後，六套 C1 的期末資產較原帳戶低 **3.40%～4.87%**。原三套 X_local 的 **9／9 年勝0050不再成立，均為8／9**，落後2025年。這是資料修正的連續帳戶結果，不是調參或新的策略選優；Champion／FREEZE不變。

本地資料、帳務及必要測試已完成；雲端CI待補，不能稱完整release。原雙目標案仍BLOCKED，本次不重試其CI。2026沒有讀取行情、計算或更新；歷史帳戶期末T+2義務會引用2026年初交割日期，這不等於使用2026報價。

## 修復後比較

共同口徑：2017-01-03～2025-12-31連續帳戶、NT$1m、單邊35bps含總摩擦、Preopen、OHLC、盤前最多15筆實際委託。原七帳戶直接引用，未重算baseline。

| 固定候選 | 原倍數 | 修復後倍數 | 修復後CAGR | MDD | 原→新勝0050年數 |
|---|---:|---:|---:|---:|---:|
| RISK_probe / F0 | 140.6606 | 135.8617 | 72.68% | 47.65% | 8→8 |
| risk_quota6 / F0 | 151.5912 | 144.2103 | 73.83% | 46.56% | 8→8 |
| risk_quota6_original / F0 | 141.5514 | 135.5945 | 72.64% | 47.94% | 8→8 |
| RISK_probe / X_local | 159.8757 | 154.4412 | 75.16% | 46.12% | 9→8 |
| risk_quota6 / X_local | 168.7396 | 161.4307 | 76.03% | 45.45% | 9→8 |
| risk_quota6_original / X_local | 164.8615 | 158.2089 | 75.63% | 46.20% | 9→8 |
| 0050 | 4.8569 | 4.8569 | 19.22% | 33.95% | — |

七帳戶MDD均與各自原帳戶一致；這次兩日修復沒有降低原最大回撤。六C1平均經濟現金比仍約21.80%～22.41%，不能宣稱已解決閒置資金。費用、波動、Sharpe、Calmar、換手、票數、集中度、現金及新舊差異見[完整比較](comparison.csv)，全年比較見[逐年表](annual_comparison.csv)。沒有新增費率或成交路徑網格。

| 修復後報酬 | 2023 | 2024 | 2025 | 2025相對0050 |
|---|---:|---:|---:|---:|
| RISK_probe / F0 | 68.31% | 54.95% | 33.93% | −2.92pp |
| risk_quota6 / F0 | 67.56% | 55.38% | 31.38% | −5.47pp |
| risk_quota6_original / F0 | 68.37% | 56.59% | 32.66% | −4.19pp |
| RISK_probe / X_local | 69.23% | 73.34% | 34.61% | −2.24pp |
| risk_quota6 / X_local | 69.33% | 69.71% | 33.24% | −3.61pp |
| risk_quota6_original / X_local | 69.25% | 73.83% | 33.42% | −3.43pp |
| 0050 | 27.50% | 48.63% | 36.85% | — |

2017～2022及首次修復前全部NAV與原帳戶一致。2024的細小差異是2023改動後連續持倉、資金與決策傳遞的結果，沒有修改2024行情或規則。六套歷史倍數仍超過70，但逐年全勝結論失效；本次沒有驗2026目標。

## 證據與處理層

1. 原panel：`external_root/cache/history_ca_aligned.npz`，SHA256 `fd13ecfe169ed981d644279511af6ceeaeb6e7c88f2046b505579553f9d903a1`。逐年只讀既存2017～2025九個ZIP，按原建置碼的code/date/數值清理及pivot，**五欄OHLCV全期逐格完全等於原panel**。所以這兩日缺列發生在供應ZIP／其上游，沒有清理、join或公司行動層吞掉已存在行情的證據。ZIP不含下載分頁／重試／失敗日誌，精確下載器故障機制仍UNKNOWN，不能冒稱修好了供應端下載器。見[原始來源核對](raw_trace.json)與[日期×分類×來源層](focal_exchange_stage.csv)。issuer市場別為當時可得分類代理，移轉或未知不靠股號猜；實際補入列的TWSE身分由當日官方表確認。
2. 讀取兩個[官方每日收盤行情](https://www.twse.com.tw/zh/trading/historical/mi-index.html)日期批次，以及各自前後觀察日，共六個批次。API回應日期、stat及欄位核對，官方前後四日與原panel的共同有效OHLCV **逐欄零差異**，確認名目每股價格／成交股數單位相同。[URL、取得時間、raw hash](OFFICIAL_SOURCES.json)及[座標核對](official_coordinate_checks.csv)保存；原raw回應只在ignored DATA/local。官方歷史資料是本次取得的修訂來源，不假裝當年下載vintage。
3. 2023-05-25補968筆、2025-02-06補1,022筆，共 **1,990筆／9,950欄值**，只補原始缺列、有官方正數完整bar且已在原code軸的股票。date/code軸、actions、eligible及交割日曆完全不改；原有數值、上櫃非數值報價、未知或無成交列不改。0050的2025-06-11～17五觀察分割停牌及6/18四倍單位調整保留。[逐列改動](quote_changes.csv)、[資料驗證](REPAIR_VALIDATION.json)及[當日官方證券身分](official_membership.csv)可追溯。
4. 全期形狀掃描中，兩日相鄰有價而本日缺價比例為55.49%及56.14%，第三高僅3.12%；同一批次型缺漏沒有找到其他同程度日期。[全期靜態表](daily_source_shape.csv)不等於完整市場日曆／所有自然缺價已認證。前案119持倉列＋兩個0050列全有官方實際bar覆蓋，[121列對照](prior_focal_holdings_coverage.csv)。

## 依賴、交易路徑與收益界線

新panel SHA256 `81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08`。[新manifest](INPUT_MANIFEST.json)與[依賴身分](DEPENDENCY_IDENTITY.json)獨立保存。原財務PIT cache SHA `b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a`不變，available_at均不晚於對應訊號日；原financial vintage／PIT_PROXY限制仍保留。沒有從最新財報補過去。

原核心公式／參數重建features及targets一次，再重建相同Controller價格特徵、long targets／shadow與X_local guard依賴一次；核心目標共有66個觀察日改變，首次修復日前targets逐格一致。不是只換成交價。所有七帳戶的實際配方與原receipt相等；long參數仍240日／6檔／5日cadence／power1.25。盤前使用j=t−1資訊；當日修正報價只作當日執行與收盤更新，次日才供訊號決策。

`risk_quota6/F0`的有限事件鏈：

| 日期 | 原拒單 | 修復後拒單 | 原→新成交票 |
|---|---|---|---:|
| 2023-05-25 | INVALID_BAR 8票 | 0 | 0→8 |
| 2023-05-26 | STALE_MARK 12票 | 0 | 0→4 |
| 2025-02-06 | INVALID_BAR 4票 | 0 | 0→4 |
| 2025-02-07 | STALE_MARK 15票 | 0 | 0→0 |

恢復日不再拒單也不保證一定成交；盤前目標、持倉與資金路徑已不同。六C1 carry/NAV>20%由各2日降至0；0050由7日降至5日，留下真實分割停牌。C1仍有4～5票其他日期INVALID_BAR，原因未被本次兩批來源證據覆蓋，沒有擅自補價或關閉保護。

見[七帳戶事件差異](focal_account_effect.csv)及[代表帳戶逐票](risk_quota6_focal_orders.csv)。新舊連續帳戶的總差額可量化，但沒有額外消融，**不能把總差額分成兩個日期的獨立因果收益，或分離純估值／訊號／成交各自的貢獻**。2025比較也已帶有2023之後的資金與持倉差異。0050期末倍數恰相同，只支持這個固定持有帳戶的期末結果，不能推論中途估值、其他策略或未修缺價零影響。

## 驗證、復原與重現

- 新邊界測試5項先RED再GREEN；合理全測一次 **226項PASS／84.669秒**。package PASS：726搬入來源／17凍結計算檔／4profiles／原22完整帳戶等身分保持，沒有重跑舊研究。
- 七新帳戶以既有獨立validator逐日核保存fills／orders／holdings／交割／買力預留／股數／OHLC路徑／費用／NAV／股票歸因／逐年KPI，全部PASS。[帳務receipt](ACCOUNTING_VALIDATION.json)。這是已成交帳本重算核帳，沒有第二次策略simulation。
- 第一個risk_quota6/F0的數值已完成，但serializer的舊輸出根限制擋下後續JSON。八個已存帳本原bytes保留，由保存NAV／歸因計算metrics、由保存fills核期末pending，**未重算策略**。[復原receipt](SERIALIZATION_RECOVERY.json)綁產生碼`6f97f2355d32f54d7a3084517e73d09d6025bb17`。其完整Controller／Planner／risk日級診斷trace未保存，明列缺口；逐日持倉、訂單、成交、現金、NAV、交割與績效完整。其他六帳戶正常保存，總計七次strategy simulation。
- 唯一helper復用既有Sol High做獨立純讀碼審查，沒有重讀raw、features或帳本。其[原報告](METHOD_REVIEW.md)的配方綁定問題已修；根Agent另補來源閉包與復用前凍結核對，所有實際配方／依賴已驗。[回收與採納](METHOD_INTEGRATION.json)。requested與observed分開，實際model/effort/tokens無宿主證據仍UNKNOWN，Jev未呼叫。
- [逐日檔案索引](LEDGER_INDEX.json)含七帳戶、原baseline路徑與逐檔hash；副本位於本任務ledgers，不改舊帳戶。[總驗證](VERIFIED.json)及[來源閉包](SOURCE_INDEX.json)保存新舊身分。常態重現／接續入口：

```powershell
python -B CODE/historical_integrity_study_20261021.py --phase verify
python -B CODE/historical_integrity_study_20261021.py --phase build
python -B CODE/historical_integrity_study_20261021.py --phase accounts
```

已有相同完成證據時只驗身分及復用，不重新算。首次重建需要原manifest指定來源、既存financial PIT cache及OFFICIAL_SOURCES六個保存回應放在本任務DATA/local/official；raw不入Git。來源回應若已修訂，先核日期、schema及座標，不能任意把新raw hash冒充原輸入。新面板與重型features在ignored DATA/local，公式程式與已驗normalized改動表在本任務版本；不靠複製整批raw。

仍屬研究成交與合成公司行動單位、普通OHLC代零股、客戶日帳淨額交割等既有抽象；不認證券商日內買力或實盤績效。未知自然缺價、calendar完整性、供應端下載機制與財務歷史vintage沒有被這次修復一併解決。

建議下一步先以此修復版本作研究比較基準，撤回X_local歷史9／9結論，再決定改善方向。本次到此checkpoint停止，不自開新優化。
