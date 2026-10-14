# TW Stock 台股投資策略優化：最終研究交付

## 交付結論

2017-01-03–2025-12-31，三候選與0050使用同一100萬元本金、2,194交易日、無追加本金/槓桿、共用前日決策、帳務及成本。下表是公司行動日期對齊修正後的研究模擬；主成本為每邊10bps。所有數字均不是實盤績效。沒有70倍門檻。

| candidate | asset_multiple | cagr | max_drawdown | volatility | sharpe | calmar |
| --- | --- | --- | --- | --- | --- | --- |
| Candidate1 | 9.48 | 28.43% | -37.39% | 27.26% | 1.09 | 0.76 |
| Candidate2 | 2.02 | 8.12% | -10.99% | 7.58% | 1.10 | 0.74 |
| Candidate3 | 8.94 | 27.58% | -34.07% | 25.79% | 1.11 | 0.81 |
| 0050 | 4.84 | 19.17% | -33.85% | 19.15% | 1.04 | 0.57 |

Candidate1追求複利最大化；Candidate2追求最低回撤且平均實際股票曝險71.48%；Candidate3選擇報酬/回撤平衡。相對Candidate1，Candidate3的CAGR差-0.84百分點，最大回撤幅度改善3.31百分點，平均股票曝險差-5.93百分點。這是可量化的取捨，不把低曝險當免費收益。

## 策略凍結、資料修正與2026使用紀錄

原三候選在2026-10-12T19:53:36.592837+00:00 UTC凍結後才取得與查看2026行情/結果。之後發現HTTP轉址、中文民國日期解析、10bps接續錯用5bps持倉，以及歷史77筆/2026八筆事件日期缺市場交易日的對齊問題。原始結果保留於history、forward及forward_provisional_incomplete_115days；這些是前版，最終主結果以history_corrected與forward_corrected為準。

修正只使用原有歷史來源與同一官方2026來源；core engine與signal規則、候選網格、目標、成本及每日15单限制沒有新增年份條件。歷史期間重新以相同方法驗算並選擇；最終參數相對最初是否改变：True。精確差異見FINAL_VERSION.json。2026重算是已接觸期間的驗證，不宣稱第二次全新/未看過的樣本外，也沒有用2026績效決定新參數。

## 三套可延續規則

Candidate1：120日動能百分位排名，動能觀察120個交易日、低波動觀察20日，取前20檔等額目標，單股目標不超過1/20。市場0050合成報酬指數高於120日均線時股票目標曝險95.00%，否則65.00%。參數ID：`momentum_120_N20_F0.65_E0.95`。

Candidate2：動能20%＋低波動80%百分位排名，動能觀察60個交易日、低波動觀察20日，取前20檔等額目標，單股目標不超過1/20。市場0050合成報酬指數高於120日均線時股票目標曝險95.00%，否則40.00%。參數ID：`lowvol_60_N20_F0.4_E0.95`。

Candidate3：120日動能百分位排名，動能觀察120個交易日、低波動觀察20日，取前20檔等額目標，單股目標不超過1/20。市場0050合成報酬指數高於120日均線時股票目標曝險95.00%，否則40.00%。參數ID：`momentum_120_N20_F0.4_E0.95`。

共用資格：按決策日已可得MOPS available_at向後asof，國內公司class0、TWSE sii、四碼代號；有效收盤>=10元；20日平均成交額>=2,000萬元並取合資格成交額前300；正動能且合成價格指數>=60日均線；近60日無調整後單日abs(return)>30%斷點。動能窗口至少95%有效報價，20日波動至少18個相鄰有效報價收益；長停牌不當低波動。財報/營收數值與未來label都不進入排名。MOPS分類時鐘不是首發版本/完整lifecycle認證。

36組有限網格：3種動能/低波動混合、60/120日、20/30檔、弱市/強市曝險40%/95%、65%/95%、60%/60%。全部保留。資格要求平均曝險>=50%、單股NAV峰值<=15%、正獲利Top1<=25%/Top3<=50%、>=30正獲利股票。C1最大CAGR、C2最低MDD且不同C1、C3不同前兩者且CAGR>=最佳60%，最大化Calmar−0.25×逐年報酬標準差。這是有限研究比較，不是所有可能策略的全域最優證明。

## 開盤前一次設定與研究成交

交易日t開盤前只讀t−1收盤已完成資料、持倉與現金，以前日NAV/收盤固定股數。買限價=前收×1.10；賣限價=前收×0.90。賣單優先，再按最大資金偏差排序；小於NAV 0.5%偏差忽略；每日買賣合計最多15筆。買单獨立按限價及費用預留現有現金，不依賴同日賣款，不借款。15筆是委託限制，不是持股限制。

當日開盤僅用於模擬成交，不重新決策/sizing。在限價內以開盤成交，否則OHLC觸價才以固定限價成交；缺完整報價、零量或漲跌停單價bar不成交。事件日先前固定單不重新改價/股數，列STALE_ACTION拒絕。CONTINUOUS_FRACTIONAL_EQUIVALENT為研究股數；不以tick、整股/零股、逐筆/排隊/容量作研究門檻。通用±10%、觸價全額成交不等於交易所逐檔可成交認證。

5/10/25bps為每邊對稱總摩擦敏感度，未拆交易稅、最低佣金、T+2或滑價。研究股數/權益是fractional/synthetic，尚不能直接送券商。

## 歷史逐年報酬、修復時間與交易負擔

| year | Candidate1 | Candidate2 | Candidate3 | 0050 |
| --- | --- | --- | --- | --- |
| 2017 | 28.88% | 8.92% | 28.22% | 17.57% |
| 2018 | -9.15% | -5.74% | -9.54% | -4.90% |
| 2019 | 15.34% | 8.59% | 13.20% | 33.28% |
| 2020 | 95.87% | 19.13% | 85.60% | 30.97% |
| 2021 | 57.24% | 19.93% | 59.12% | 21.83% |
| 2022 | -12.76% | -2.33% | -12.54% | -21.30% |
| 2023 | 39.22% | 11.09% | 32.12% | 27.40% |
| 2024 | 44.58% | 15.54% | 48.12% | 48.48% |
| 2025 | 29.84% | 1.05% | 34.66% | 36.77% |

| candidate | recovery_days | unrecovered | longest_underwater_days | trade_count | order_count | max_daily_orders | turnover_annual | max_holdings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Candidate1 | 755 | False | 755 | 11386 | 11470 | 15 | 39.39 | 32 |
| Candidate2 | 506 | True | 537 | 15121 | 15243 | 15 | 60.21 | 29 |
| Candidate3 | 757 | False | 757 | 11273 | 11354 | 15 | 37.63 | 37 |
| 0050 | 759 | False | 759 | 2 | 2 | 1 | 0.11 | 1 |

逐年報酬依連續資產計，不是年度重設。CAGR按完整3284日/365.25；波動/Sharpe以252日年化、無風險利率0；Calmar=CAGR/abs(MDD)。初始本金包含在回撤。recovery_days是最長已完成前高到修復日曆天；longest_underwater_days包括未修復，unrecovered為期末低於前高。逐段回撤見drawdown_episodes.json。gross換手=買+賣成交額/前日NAV加總，再按日曆年長度年化，不除以2。

## 成本敏感度

| candidate | cost_bps | asset_multiple | cagr | max_drawdown |
| --- | --- | --- | --- | --- |
| Candidate1 | 5 | 11.45 | 31.14% | -34.79% |
| Candidate1 | 10 | 9.48 | 28.43% | -37.39% |
| Candidate1 | 25 | 5.59 | 21.10% | -44.32% |
| Candidate2 | 5 | 2.75 | 11.89% | -10.39% |
| Candidate2 | 10 | 2.02 | 8.12% | -10.99% |
| Candidate2 | 25 | 0.91 | -1.06% | -25.36% |
| Candidate3 | 5 | 10.54 | 29.94% | -33.90% |
| Candidate3 | 10 | 8.94 | 27.58% | -34.07% |
| Candidate3 | 25 | 5.17 | 20.04% | -40.05% |
| 0050 | 5 | 4.84 | 19.18% | -33.85% |
| 0050 | 10 | 4.84 | 19.17% | -33.85% |
| 0050 | 25 | 4.83 | 19.15% | -33.85% |

## 持倉集中度與獲利貢獻

| candidate | mean_exposure | max_single_weight | max_top3_weight | mean_hhi | top1_positive_profit_share | top3_positive_profit_share | positive_contributors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Candidate1 | 79.31% | 6.20% | 17.13% | 0.03 | 3.26% | 9.26% | 275 |
| Candidate2 | 71.48% | 6.03% | 15.84% | 0.03 | 2.34% | 6.66% | 262 |
| Candidate3 | 73.38% | 6.20% | 17.11% | 0.03 | 3.32% | 9.40% | 271 |
| 0050 | 99.48% | 99.83% | 99.83% | 0.99 | 100.00% | 100.00% | 1 |

正獲利貢獻分母是所有股票正淨損益合計；netprofit share分母是扣虧損後總淨利，兩者都列出。各股票包括費用的P&L和總NAV淨利對帳。各候選前10名：

### Candidate1

| code | net_pnl | share_positive_profit | share_net_profit |
| --- | --- | --- | --- |
| 1519 | 591,875 | 3.26% | 6.98% |
| 8021 | 573,466 | 3.16% | 6.76% |
| 2543 | 516,369 | 2.84% | 6.09% |
| 6442 | 469,968 | 2.59% | 5.54% |
| 8210 | 367,621 | 2.03% | 4.33% |
| 2609 | 357,945 | 1.97% | 4.22% |
| 2368 | 357,002 | 1.97% | 4.21% |
| 2615 | 339,977 | 1.87% | 4.01% |
| 8374 | 334,589 | 1.84% | 3.94% |
| 2344 | 301,918 | 1.66% | 3.56% |

### Candidate2

| code | net_pnl | share_positive_profit | share_net_profit |
| --- | --- | --- | --- |
| 2889 | 44,655 | 2.34% | 4.39% |
| 2812 | 44,238 | 2.32% | 4.35% |
| 2887 | 38,010 | 2.00% | 3.73% |
| 6005 | 35,997 | 1.89% | 3.54% |
| 2834 | 32,314 | 1.70% | 3.17% |
| 2885 | 31,121 | 1.63% | 3.06% |
| 1229 | 30,440 | 1.60% | 2.99% |
| 3706 | 29,823 | 1.57% | 2.93% |
| 2404 | 29,354 | 1.54% | 2.88% |
| 2891 | 27,619 | 1.45% | 2.71% |

### Candidate3

| code | net_pnl | share_positive_profit | share_net_profit |
| --- | --- | --- | --- |
| 1519 | 533,281 | 3.32% | 6.72% |
| 8021 | 526,356 | 3.27% | 6.63% |
| 2543 | 452,103 | 2.81% | 5.70% |
| 6442 | 445,484 | 2.77% | 5.61% |
| 8210 | 353,913 | 2.20% | 4.46% |
| 8374 | 314,483 | 1.96% | 3.96% |
| 2368 | 314,377 | 1.96% | 3.96% |
| 2609 | 312,501 | 1.94% | 3.94% |
| 2344 | 285,014 | 1.77% | 3.59% |
| 6949 | 273,347 | 1.70% | 3.44% |

## 依賴度及公司行動壓力

| candidate | test | excluded | asset_multiple | cagr | max_drawdown |
| --- | --- | --- | --- | --- | --- |
| Candidate1 | remove_top1_ex_post_diagnostic | 1519 | 9.38 | 28.27% | -37.39% |
| Candidate1 | remove_top3_ex_post_diagnostic | 1519,8021,2543 | 7.66 | 25.41% | -37.39% |
| Candidate1 | no_general_stock_synthetic_entitlements | nan | 8.65 | 27.12% | -37.61% |
| Candidate2 | remove_top1_ex_post_diagnostic | 2889 | 2.01 | 8.06% | -11.22% |
| Candidate2 | remove_top3_ex_post_diagnostic | 2889,2812,2887 | 1.91 | 7.44% | -11.40% |
| Candidate2 | no_general_stock_synthetic_entitlements | nan | 0.98 | -0.27% | -28.48% |
| Candidate3 | remove_top1_ex_post_diagnostic | 1519 | 8.22 | 26.40% | -34.34% |
| Candidate3 | remove_top3_ex_post_diagnostic | 1519,8021,2543 | 6.89 | 23.95% | -35.01% |
| Candidate3 | no_general_stock_synthetic_entitlements | nan | 8.56 | 26.98% | -35.26% |

移除Top1/Top3由完整歷史淨損益事後辨認，再重算排名、交易與帳務；它是依賴度診斷，不是新樣本外或事後挑股規則。

公司行動主帳務使用官方pre_event_close/reference_price作參考價中性的合成股數。不存在於觀測市場交易日的宣告事件，在其後第一個觀測交易日才處理，從不提前到前日；原日期、有效日期與規則逐筆存檔。0050另處理官方4:1分割。比例法不是現金股利或真實配股/認購/減資權益，也不是9/29 fractional成交授權的經濟權益認證。

no_general_stock_synthetic_entitlements保留0050已知事件、一般股票不加合成權益；訊號與帳務均重算。此保守壓力並非真實收益下界證明。低回撤策略对股息/權益及成本尤其敏感，应按壓力表評估，而非只看主情境。0050另附官方配息/分割總報酬參考（除息日收盤再投資、無成本），與主表同帳務proxy分開。

## 2017–2025分段滾動檢验

2020–2025每年只依2017到前一年選參數與集中度/歸因資格，下一年獨立100萬元驗證；訊號窗口跨年延續。歷史期間舊專案多次研究過，此檢查不稱未接觸OOS。年度reset結果不與9年連續績效混算。

| validation_year | candidate | rule | total_return | max_drawdown |
| --- | --- | --- | --- | --- |
| 2020 | Candidate1 | momentum_120_N30_F0.65_E0.95 | 64.25% | -19.95% |
| 2020 | Candidate2 | lowvol_120_N20_F0.6_E0.6 | 14.95% | -12.95% |
| 2020 | Candidate3 | momentum_120_N30_F0.6_E0.6 | 45.18% | -17.19% |
| 2021 | Candidate1 | momentum_120_N20_F0.65_E0.95 | 54.62% | -35.35% |
| 2021 | Candidate2 | lowvol_120_N30_F0.4_E0.95 | 20.46% | -6.21% |
| 2021 | Candidate3 | momentum_120_N20_F0.4_E0.95 | 55.39% | -34.06% |
| 2022 | Candidate1 | momentum_120_N20_F0.65_E0.95 | -11.89% | -19.47% |
| 2022 | Candidate2 | lowvol_120_N30_F0.4_E0.95 | -0.14% | -6.91% |
| 2022 | Candidate3 | momentum_120_N30_F0.4_E0.95 | -16.58% | -20.42% |
| 2023 | Candidate1 | momentum_120_N20_F0.65_E0.95 | 38.26% | -16.29% |
| 2023 | Candidate2 | lowvol_120_N30_F0.4_E0.95 | 11.16% | -4.95% |
| 2023 | Candidate3 | momentum_120_N20_F0.4_E0.95 | 35.16% | -18.15% |
| 2024 | Candidate1 | momentum_60_N30_F0.65_E0.95 | 7.16% | -24.29% |
| 2024 | Candidate2 | lowvol_120_N30_F0.4_E0.95 | 14.93% | -7.64% |
| 2024 | Candidate3 | momentum_60_N30_F0.4_E0.95 | 7.10% | -24.08% |
| 2025 | Candidate1 | momentum_120_N20_F0.65_E0.95 | 28.56% | -23.67% |
| 2025 | Candidate2 | lowvol_120_N30_F0.4_E0.95 | 1.58% | -6.16% |
| 2025 | Candidate3 | momentum_120_N20_F0.4_E0.95 | 31.93% | -17.98% |

## 2026：與歷史分開的已接觸重驗

來源實際截止2026-10-12，共186個有官方行情的市場交易日。官方每月FMTQIK成交日期集合與MI_INDEX有行情日期逐日相同；年度預定日曆多出的2026-07-10在兩表均無成交記錄，未取得原因公告，不冒稱已證實颱風休市。原該日八筆事件在下一個觀測交易日對齊；此為研究代理，不是實際權益交割認證。原始JSON、UTC取得時間、URL/SHA256與來源異常均保留。

### 共同100萬元獨立帳務（10bps）

| candidate | total_return | asset_multiple | cagr | max_drawdown | volatility | sharpe | calmar |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Candidate1 | 47.72% | 1.48 | 64.88% | -41.27% | 47.01% | 1.36 | 1.57 |
| Candidate2 | 21.57% | 1.22 | 28.45% | -4.47% | 10.93% | 2.48 | 6.36 |
| Candidate3 | 47.72% | 1.48 | 64.88% | -41.27% | 47.01% | 1.36 | 1.57 |
| 0050 | 76.36% | 1.76 | 106.91% | -15.31% | 30.94% | 2.64 | 6.98 |

| candidate | trade_count | order_count | max_daily_orders | turnover_annual | mean_exposure | max_single_weight | recovery_days | unrecovered |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Candidate1 | 1097 | 1108 | 15 | 44.42 | 89.61% | 6.08% | 25 | True |
| Candidate2 | 1303 | 1308 | 15 | 70.07 | 83.91% | 5.60% | 90 | True |
| Candidate3 | 1097 | 1108 | 15 | 44.42 | 89.61% | 6.08% | 25 | True |
| 0050 | 2 | 2 | 1 | 1.27 | 99.50% | 99.64% | 91 | True |

2026不完整年度CAGR只是年化數學值；total_return才是截至日累積收益。各候選此段若沒有弱市訊號，C1/C3共同本金結果可以相同，不代表把兩套规则合併。

### 接續2025持倉與現金（10bps）

| candidate | opening_nav | ending_nav | total_return | max_drawdown | trade_count |
| --- | --- | --- | --- | --- | --- |
| Candidate1 | 9,481,740 | 14,345,448 | 51.30% | -41.26% | 1072 |
| Candidate2 | 2,017,849 | 2,429,291 | 20.39% | -4.43% | 1283 |
| Candidate3 | 8,937,761 | 14,056,133 | 57.27% | -40.29% | 1070 |
| 0050 | 4,840,845 | 8,636,925 | 78.42% | -15.35% | 0 |

接續帳務每個成本使用該成本自己的2025期末state，起始NAV不同；比較報酬用各自起始NAV，不能用新增金額大小判優劣。與同本金年度reset分開保存。

### 2026共同本金成本敏感度

| candidate | cost_bps | total_return | max_drawdown | asset_multiple |
| --- | --- | --- | --- | --- |
| Candidate1 | 5 | 51.77% | -41.36% | 1.52 |
| Candidate1 | 10 | 47.72% | -41.27% | 1.48 |
| Candidate1 | 25 | 36.73% | -41.74% | 1.37 |
| Candidate2 | 5 | 24.42% | -4.39% | 1.24 |
| Candidate2 | 10 | 21.57% | -4.47% | 1.22 |
| Candidate2 | 25 | 12.00% | -6.05% | 1.12 |
| Candidate3 | 5 | 51.77% | -41.36% | 1.52 |
| Candidate3 | 10 | 47.72% | -41.27% | 1.48 |
| Candidate3 | 25 | 36.73% | -41.74% | 1.37 |
| 0050 | 5 | 76.45% | -15.31% | 1.76 |
| 0050 | 10 | 76.36% | -15.31% | 1.76 |
| 0050 | 25 | 76.10% | -15.31% | 1.76 |

2026仍採2025末已知國內上市分類，新上市/轉板未加入，此為凍結proxy universe。2026結果不再用來挑新規則；此修正版已接觸期間不得當下一輪全新樣本外。

## 尚存缺口、假設與實盤確認

- 舊年度行情原始發布版本/供應商修訂、完整普通股身份/上市下市轉板lifecycle未認證。不是期末存活名單篩選，但消失股票末次mark延續可能掩蓋下市損失，不主張排除所有存活者偏誤。

- 每檔缺報價日不能成交，帳務攜帶末次mark；歷史訊號不將長停牌當低波動。已對齊事件仍非真實股息、配股/认购/支付日台帳；比例法可能高估或低估。

- tick/限價例外、實際股數/零股、排隊/容量、交易稅佣金/最低費、滑價、T+2與券商可用額度待確認；不為此補raw或中斷研究。

- 完整PIT/歷史vintage仍為代理，不冒稱認證；價量排名沒有財報/營收數值。未來加入基本面必須依當時available_at與首發版本，不得提前使用。

- 2026-07-10預定日曆與官方實際成交記錄差異的原因未確認；映射與相關權益假設明列，沒有以未來收益改規則或特定年硬加條件。

## 檔案、重現與驗證

最終程式/命令見README.md與FINAL_VERSION.json。最終KPI/逐年/成本/rolling/依賴度在history_corrected；2026在forward_corrected/fresh_1000000與continuation。每套各成本有orders.csv.gz（含未成交與事件拒絕）、fills.csv.gz、holdings.csv.gz、daily_account.csv（現金/NAV/曝險/報酬/回撤等）、stock_attribution.csv、metrics.json、annual_returns.json、drawdown_episodes.json、state.npz。

共同模組engine.py、signals.py沿用凍結hash；重算只改來源對齊。所有外部源與Initial_Files保持唯讀，新增內容全部research_output內；未修改/push舊repository。VERIFIED_DELIVERY_FINAL.json逐筆確認委託、成交、現金、NAV、費用與歸因；FINAL_AUDIT_HISTORY.json為原版獨立稽核，最終稽核以上述FINAL為準。

來源：初始年度zip與TW_Stock/DATA既有盤點/SHA清單；[TWSE每日收盤行情](https://www.twse.com.tw/zh/trading/historical/mi-index.html)、[TWSE除權息參考價](https://www.twse.com.tw/exchangeReport/TWT49U?response=html)、[TWSE市場成交資訊](https://www.twse.com.tw/rwd/zh/afterTrading/FMTQIK?date=20260701&response=json)、[TWSE預定開休市](https://www.twse.com.tw/holidaySchedule/holidaySchedule?response=html)。精確逐日URL與取得UTC/SHA見raw_2026/source_manifest.json、observed_session_calendar.json。
