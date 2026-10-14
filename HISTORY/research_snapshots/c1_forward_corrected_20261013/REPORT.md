# 兩版 C1：2026 單年截至10月12日

兩版沿用2017–2025定案的同一選股核心，不依2026結果改參數。各在2026年初以100萬元、零持倉、零既有交割義務開始；本表不是2017–2026累積結果，也不是承接2025持倉的延續報酬。資料期間2026-01-02至2026-10-12，共186個觀測交易日；不是2026全年。主成本每邊10bps，實際每日委託上限15筆。

199版、80版是2017–2025研究倍數的簡稱，不是2026的資產倍數。

| 版本 | 固定價格路徑 | 2026期間報酬 | 期末資產倍數 | 100萬元期末約值 | 最大回撤 | Sharpe |
| --- | --- | --- | --- | --- | --- | --- |
| 199版：盤前已知資源 | O-H-L-C主參考 | +75.31% | 1.7531 | 175.31萬元 | -42.00% | 1.72 |
| 199版：盤前已知資源 | O-L-H-C敏感度 | +74.69% | 1.7469 | 174.69萬元 | -41.78% | 1.72 |
| 80版：僅已交割資金 | O-H-L-C主參考 | +41.29% | 1.4129 | 141.29萬元 | -37.07% | 1.27 |
| 80版：僅已交割資金 | O-L-H-C敏感度 | +42.20% | 1.4220 | 142.20萬元 | -36.76% | 1.30 |
| 0050共同成本與帳務 | O-H-L-C | +76.73% | 1.7673 | 176.73萬元 | -15.36% | 2.64 |

兩條價格路徑是整個期間固定的研究假設，不能逐日挑選有利路徑；以上區間不是統計信賴區間。199版在這段期間比80版多賺約32.5至34.0個百分點，也承受較深回撤。兩版皆未超過0050的本次研究報酬，且回撤明顯更大；歷史高倍數不代表2026一定勝出。

| 指標 | 199版OHLC | 199版OLHC | 80版OHLC | 80版OLHC |
| --- | --- | --- | --- | --- |
| 模擬成交筆數 | 854 | 854 | 779 | 781 |
| 淨現金部位均值 | 19.41% | 19.41% | 31.75% | 31.73% |
| 最大單股權重 | 49.34% | 49.33% | 40.20% | 40.20% |
| 最長水下期間，截至期末 | 112曆日 | 112曆日 | 112曆日 | 112曆日 |
| 期末仍未修復回撤 | 是 | 是 | 是 | 是 |

淨現金部位包含已交割帳務餘額與未交割應收應付的淨額，不能全部視為銀行可動用的閒置現金。CAGR、波動率、Calmar、換手、费用、集中度、年度報酬等精確值見[kpi_comparison_2026.csv](kpi_comparison_2026.csv)。CAGR是此未滿一年期間的年化換算，不是已实现全年投報。

## 沿用資料與限制

- 使用既有combined.npz，不重抓行情。共用選股target只計算一次；其SHA256吻合舊版2026 target，2017–2025前段也吻合凍結target。兩版只改資金政策，未改選股。
- 既有營收asof最後可用公告為2025-12-11。沒有2026當時公告版本，沿用已凍結120天有效期限与中性fallback；截至本次資料截止日，仍有效的營收公司數為0。不把10月取得的營收快照倒填過去。
- 2026已被先前版本看過。本次是修正成交／交割模型後，對固定策略的一次評估與完全相同規則的再現檢查，不稱全新、未接觸的樣本外驗證；結果沒有用來調參或挑選贏家。
- 199版納入盤前已確認、付款日前可交割的應收款，扣除待付款，不依賴當天未成交賣單。券商預約單受理額度及客戶淨額交割尚未對特定帳戶確認；每日帳務邊界不認證10:00扣款／收款的日內次序。
- 80版只用已交割帳務餘額並預留待付款，保留為較保守資金對照；也不代表所有實盤風險已被驗證。
- 保留synthetic return units公司權益簡化，以及普通交易OHLC代理零股價格；整數委託不代表公司權益已精確映射為實際可交易股數。缺價、2025凍結資格、新上市排除、公告原始版本與容量限制沿用來源說明。沒有藉此中斷研究或新增資料門檻。
- 成本維持研究10bps/邊，不宣稱涵蓋實際證交稅、最低手續費與次月退折讓的精確銀行資金流。
- 交割日補入2026-02-12、02-13，尾端10-13、10-14只供已成交義務到期日期，不載入其價格。參考[證交所2026開休市表](https://wwwc.twse.com.tw/zh/trading/holiday.html)。截止後的應收應付仍保留，期末不強制賣出、不注資。

## 紀錄與再現

- [SCENARIOS.json](SCENARIOS.json)：看結果前固定五個wallet、期間、成本、路徑与初始本金。
- [PRE_FORWARD_IDENTITY.json](PRE_FORWARD_IDENTITY.json)、[TARGET_IDENTITY.json](TARGET_IDENTITY.json)：來源、凍結規則与計算程式身份。
- [WALLET_TARGET_BINDINGS.json](WALLET_TARGET_BINDINGS.json)：分開共用source target及每個wallet實際target；0050的實際target與策略不同。COMPLETE中的target_sha256指共用來源matrix。
- [VERIFIED.json](VERIFIED.json)：五套逐日帳務、T+2日期、限價成交、15筆上限、持倉、现金、貢獻与2026-only KPI獨立重播核對。
- history/各case：orders.csv.gz、fills.csv.gz、holdings.csv.gz、settlements.csv、daily_account_2026.csv、metrics_2026.json、stock_attribution.csv、stock_weight_distribution.csv、pending_obligations.json、state.npz。
- daily_account.csv与原metrics.json保留2025-12-31零持倉anchor作為完整重播證據；发布用daily_account_2026.csv、metrics_2026.json及總表已排除此anchor。annual_returns.json中2025=0只代表anchor，2026列才是本次期間報酬。
- tests_red.log、metadata_red.log、tests_green.log記錄測試；run_metadata_error.log保留首次只在文字日期metadata出錯、尚未回測的證據。修復後直接復用已驗SHA的target，不重建訊號。verifier在模擬後完成，最終hash獨立綁在VERIFIED.json，沒有冒稱模擬前已完成。
- reproduce.log記錄同一五wallet的完全相同規則再現，沒有重做研究或挑參數。

再現入口先完整核對已完成wallet身份再使用結果。以下指令只在研究輸出內寫Python快取；再現不覆寫既有回測紀錄。

```powershell
$env:PYTHONPYCACHEPREFIX=Join-Path (Get-Location) 'research_output/cache/pycache'
python research_output/c1_forward_corrected_20261013/reproduce_forward.py --recalculate
```

本次僅交付兩版2026單年評估；兩版繼續保留，未加入G風險控制，未重新最佳化action15/20/25/30。
