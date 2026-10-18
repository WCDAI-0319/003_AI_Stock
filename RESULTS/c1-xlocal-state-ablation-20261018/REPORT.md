# C1 X_local：固定市場／個股額外條件消融

六個新增2017–2025帳戶已完成，沒有消融版按事前年度勝數→複利同時優於自己的完整X_local與F0；三候選都維持完整X_local，最高risk_quota6為168.739595倍、9/9嚴格勝同成本0050。這輪支持在既有安全可觀測集合保留M與I；不代表各因子的普遍因果價值或全域最適解。六個消融仍都超過70倍，70倍達標、9/9偏好與限定研究完成分別判讀。

## 差異與不可變範圍

完整X_local=S∧M∧I。without_M=S∧共同已知∧I；without_I=S∧共同已知∧M。M沿原0050≥ma60且r20≥0連兩觀察；I沿原股票≥ma20且相對20日≥0、覆蓋有效。共同已知包括當前及前一次市場確認觀察與個股狀態；移除的因子已知false可通過，UNKNOWN不能。完整M=true已含兩次已知，因此沒有額外排除原完整X允許事件。此消融不估缺資料時解除濾網的效果。

S不變：該股blocked=false／restore=1且已知、繼承risk已知false、core與240D原pre-ranking硬guard均過。無袖套標籤，保留兩袖套保守AND；移除額外I仍不能移除ma60/覆蓋/動能等原硬保護。原Controller單次decide及target×restore一致性保留，不偽造market/stock labels。非0050、實際持股目標0、僅首次連續缺席延後一次SELL資格；第二次照原退出、不保證成交。入場價、權重、風險恢復、parking、配票與資金政策均不變。

DECLARE先於六個結果；3probe×2固定消融，共用一次歷史輸入/特徵，六帳戶各自逐日決策。沒有同時移除兩條件、掃參、年份/贏家白名單、第七帳戶或新raw。原M/I/MI為BUY定價，本輪是SELL退出條件，身份不重複。F0/X_global/完整X_local/0050共10參考按receipt/hash復用。

## 公平歷史比較

共同NT$1m、2017–2025連續2194觀察、Preopen、單邊35bps含稅費總摩擦/來回70bps，不疊稅。每日所有實際BUY/SELL含未成、ETF、整零拆票≤15，不是持倉最多15檔；原內部意圖/quota不改。限價只用盤前已知資訊；gross T+2與confirmed預留不預支當日未成交賣款。

| 候選 | F0 倍數/勝年 | X_global | 完整X_local | 移除M | 移除I |
|---|---|---|---|---|---|
| RISK_probe | 140.660595 (8/9) | 140.660595 (8/9) | 159.875662 (9/9) | 146.100180 (8/9) | 157.025222 (9/9) |
| risk_quota6 | 151.591241 (8/9) | 151.591241 (8/9) | 168.739595 (9/9) | 155.619102 (9/9) | 167.878333 (9/9) |
| risk_quota6_original | 141.551414 (8/9) | 141.551414 (8/9) | 164.861510 (9/9) | 157.606186 (9/9) | 161.739633 (9/9) |

0050同成本4.856906倍；先年度嚴格勝數、再複利，平手留完整X；MDD只報不篩選。

| 候選 | 版本 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 35.01% | 14.40% | 67.21% | 344.32% | 220.90% | 5.63% | 70.83% | 55.08% | 36.51% |
| RISK_probe | X_global | 35.01% | 14.40% | 67.21% | 344.32% | 220.90% | 5.63% | 70.83% | 55.08% | 36.51% |
| RISK_probe | X_local | 35.01% | 17.52% | 66.64% | 393.56% | 180.82% | 6.73% | 70.59% | 73.31% | 38.26% |
| RISK_probe | X_local_without_M | 35.01% | 28.48% | 73.57% | 352.32% | 184.01% | -2.15% | 60.52% | 75.88% | 36.75% |
| RISK_probe | X_local_without_I | 35.01% | 18.39% | 70.28% | 393.38% | 174.19% | 5.44% | 71.18% | 71.04% | 38.16% |
| risk_quota6 | F0 | 36.17% | 15.36% | 69.70% | 356.80% | 224.45% | 6.71% | 69.45% | 55.37% | 36.57% |
| risk_quota6 | X_global | 36.17% | 15.36% | 69.70% | 356.80% | 224.45% | 6.71% | 69.45% | 55.37% | 36.57% |
| risk_quota6 | X_local | 36.17% | 19.12% | 67.58% | 399.19% | 188.39% | 7.74% | 69.98% | 69.73% | 38.72% |
| risk_quota6 | X_local_without_M | 36.17% | 28.97% | 74.12% | 365.20% | 193.86% | -3.11% | 61.53% | 73.09% | 37.43% |
| risk_quota6 | X_local_without_I | 36.17% | 20.28% | 69.57% | 404.78% | 181.18% | 6.43% | 70.67% | 68.80% | 38.89% |
| risk_quota6_original | F0 | 35.01% | 13.43% | 67.69% | 344.64% | 221.49% | 5.61% | 70.92% | 56.62% | 36.41% |
| risk_quota6_original | X_global | 35.01% | 13.43% | 67.69% | 344.64% | 221.49% | 5.61% | 70.92% | 56.62% | 36.41% |
| risk_quota6_original | X_local | 35.01% | 17.24% | 66.90% | 394.20% | 189.22% | 6.74% | 70.60% | 73.66% | 38.07% |
| risk_quota6_original | X_local_without_M | 35.01% | 28.11% | 74.89% | 371.36% | 192.48% | -2.13% | 60.27% | 75.83% | 37.03% |
| risk_quota6_original | X_local_without_I | 35.01% | 18.74% | 70.08% | 393.40% | 182.36% | 5.46% | 71.21% | 70.83% | 38.06% |

| 0050 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| 逐年報酬 | 17.40% | -4.94% | 33.50% | 31.12% | 21.91% | -21.37% | 27.50% | 48.63% | 36.85% |

| 候選 | 版本 | CAGR | MDD | 最長已修復日曆日 | 最長水下日 | 仍未修復 | 波動 | Sharpe | Calmar |
|---|---|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 73.35% | -47.65% | 680 | 680 | True | 38.52% | 1.669 | 1.539 |
| RISK_probe | X_global | 73.35% | -47.65% | 680 | 680 | True | 38.52% | 1.669 | 1.539 |
| RISK_probe | X_local | 75.84% | -46.12% | 671 | 671 | True | 38.57% | 1.706 | 1.644 |
| RISK_probe | X_local_without_M | 74.08% | -46.12% | 503 | 503 | True | 38.69% | 1.675 | 1.606 |
| RISK_probe | X_local_without_I | 75.48% | -45.53% | 504 | 504 | True | 38.64% | 1.698 | 1.658 |
| risk_quota6 | F0 | 74.80% | -46.56% | 511 | 511 | True | 38.59% | 1.689 | 1.607 |
| risk_quota6 | X_global | 74.80% | -46.56% | 511 | 511 | True | 38.59% | 1.689 | 1.607 |
| risk_quota6 | X_local | 76.89% | -45.45% | 504 | 504 | True | 38.63% | 1.720 | 1.692 |
| risk_quota6 | X_local_without_M | 75.31% | -46.47% | 504 | 504 | True | 38.70% | 1.693 | 1.621 |
| risk_quota6 | X_local_without_I | 76.79% | -44.67% | 489 | 489 | True | 38.69% | 1.716 | 1.719 |
| risk_quota6_original | F0 | 73.47% | -47.94% | 680 | 680 | True | 38.53% | 1.671 | 1.532 |
| risk_quota6_original | X_global | 73.47% | -47.94% | 680 | 680 | True | 38.53% | 1.671 | 1.532 |
| risk_quota6_original | X_local | 76.44% | -46.20% | 671 | 671 | True | 38.59% | 1.714 | 1.654 |
| risk_quota6_original | X_local_without_M | 75.56% | -46.31% | 489 | 489 | True | 38.68% | 1.698 | 1.632 |
| risk_quota6_original | X_local_without_I | 76.06% | -45.33% | 504 | 504 | True | 38.65% | 1.707 | 1.678 |

水下/修復沿既有peak-to-recovery定義；仍水下不是已修復，逐episode保留在ledger。波動/Sharpe為252年化、rf=0。完整0050同欄KPI在kpi_comparison.csv。

| 候選 | 版本 | 委託 | 成交 | 票成交率 | 年化雙邊換手 | 累積成本NT$ | 平均曝險 |
|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 17211 | 11996 | 69.70% | 56.30 | 65,538,963 | 77.66% |
| RISK_probe | X_global | 17211 | 11996 | 69.70% | 56.30 | 65,538,963 | 77.66% |
| RISK_probe | X_local | 17039 | 11843 | 69.51% | 55.32 | 69,116,776 | 78.12% |
| RISK_probe | X_local_without_M | 16855 | 11656 | 69.15% | 54.39 | 64,234,619 | 78.51% |
| RISK_probe | X_local_without_I | 17013 | 11782 | 69.25% | 55.04 | 67,815,673 | 78.22% |
| risk_quota6 | F0 | 16525 | 11528 | 69.76% | 55.34 | 69,118,855 | 77.53% |
| risk_quota6 | X_global | 16525 | 11528 | 69.76% | 55.34 | 69,118,855 | 77.53% |
| risk_quota6 | X_local | 16397 | 11405 | 69.56% | 54.56 | 72,022,805 | 77.95% |
| risk_quota6 | X_local_without_M | 16297 | 11279 | 69.21% | 53.78 | 67,534,591 | 78.34% |
| risk_quota6 | X_local_without_I | 16356 | 11335 | 69.30% | 54.24 | 71,304,561 | 78.01% |
| risk_quota6_original | F0 | 17270 | 12027 | 69.64% | 56.33 | 65,590,212 | 77.75% |
| risk_quota6_original | X_global | 17270 | 12027 | 69.64% | 56.33 | 65,590,212 | 77.75% |
| risk_quota6_original | X_local | 17065 | 11851 | 69.45% | 55.34 | 71,132,681 | 78.18% |
| risk_quota6_original | X_local_without_M | 16872 | 11677 | 69.21% | 54.46 | 69,177,016 | 78.58% |
| risk_quota6_original | X_local_without_I | 17018 | 11772 | 69.17% | 55.00 | 69,765,835 | 78.29% |

## 條件分母、實際延後及重疊

| 候選 | 消融 | 持股目標0觀察 | S首次 | 全部延後 | 新增許可延後 | 新增達原量門檻 | UNKNOWN延後 | 硬保護繞過 | 第二次仍延後 |
|---|---|---|---|---|---|---|---|---|---|
| RISK_probe | X_local_without_M | 73870 | 856 | 553 | 253 | 252 | 0 | 0 | 0 |
| RISK_probe | X_local_without_I | 72502 | 865 | 412 | 111 | 109 | 0 | 0 | 0 |
| risk_quota6 | X_local_without_M | 71910 | 857 | 554 | 253 | 251 | 0 | 0 | 0 |
| risk_quota6 | X_local_without_I | 73695 | 867 | 414 | 112 | 110 | 0 | 0 | 0 |
| risk_quota6_original | X_local_without_M | 72078 | 857 | 554 | 253 | 251 | 0 | 0 | 0 |
| risk_quota6_original | X_local_without_I | 75070 | 865 | 412 | 111 | 109 | 0 | 0 | 0 |

新增許可延後=該消融帳戶內實際deferred且完整M∧I不允許；是同帳戶規則反事實資格，不是從原完整X抽出的相同持倉交易差。量門檻=至少1股且市值≥前NAV的0.2%；未通過者不當成少送一張真票，通過也仍需原當日順位/額度。事件是持股×日觀察，微小殘值和連日觀察可能重複。

| 候選 | 消融 | 分母域 | 因子 | 已知允許 | 已知不允許 | UNKNOWN |
|---|---|---|---|---|---|---|
| RISK_probe | X_local_without_M | all_held_target0 | M | 36949 | 33320 | 3601 |
| RISK_probe | X_local_without_M | all_held_target0 | I | 23607 | 48666 | 1597 |
| RISK_probe | X_local_without_M | S_first_absence | M | 412 | 422 | 22 |
| RISK_probe | X_local_without_M | S_first_absence | I | 567 | 283 | 6 |
| RISK_probe | X_local_without_I | all_held_target0 | M | 36407 | 32509 | 3586 |
| RISK_probe | X_local_without_I | all_held_target0 | I | 22996 | 47898 | 1608 |
| RISK_probe | X_local_without_I | S_first_absence | M | 412 | 431 | 22 |
| RISK_probe | X_local_without_I | S_first_absence | I | 573 | 286 | 6 |
| risk_quota6 | X_local_without_M | all_held_target0 | M | 35914 | 32483 | 3513 |
| risk_quota6 | X_local_without_M | all_held_target0 | I | 22348 | 47933 | 1629 |
| risk_quota6 | X_local_without_M | S_first_absence | M | 413 | 422 | 22 |
| risk_quota6 | X_local_without_M | S_first_absence | I | 568 | 283 | 6 |
| risk_quota6 | X_local_without_I | all_held_target0 | M | 36924 | 33155 | 3616 |
| risk_quota6 | X_local_without_I | all_held_target0 | I | 22545 | 49485 | 1665 |
| risk_quota6 | X_local_without_I | S_first_absence | M | 414 | 431 | 22 |
| risk_quota6 | X_local_without_I | S_first_absence | I | 574 | 287 | 6 |
| risk_quota6_original | X_local_without_M | all_held_target0 | M | 36114 | 32384 | 3580 |
| risk_quota6_original | X_local_without_M | all_held_target0 | I | 22444 | 48052 | 1582 |
| risk_quota6_original | X_local_without_M | S_first_absence | M | 413 | 422 | 22 |
| risk_quota6_original | X_local_without_M | S_first_absence | I | 568 | 283 | 6 |
| risk_quota6_original | X_local_without_I | all_held_target0 | M | 37612 | 33631 | 3827 |
| risk_quota6_original | X_local_without_I | all_held_target0 | I | 23773 | 49596 | 1701 |
| risk_quota6_original | X_local_without_I | S_first_absence | M | 412 | 431 | 22 |
| risk_quota6_original | X_local_without_I | S_first_absence | I | 573 | 286 | 6 |

分母域all_held_target0為全體原持股目標0；S_first_absence先限制原安全與首次。known_false與UNKNOWN互斥；M未知包括前一次確認觀察未知。gate_denominators保留精確數字；exit_event_denominators另按原hard guard/恢復/UNKNOWN/第二次與保留因子失敗分列bypass。

| 候選 | 消融 | 新增觀察 | 股票數 | 前三股占比 | 前三股/次 |
|---|---|---|---|---|---|
| RISK_probe | X_local_without_M | 253 | 211 | 3.56% | 1524:3, 2540:3, 6446:3 |
| RISK_probe | X_local_without_I | 111 | 95 | 8.11% | 2497:3, 3149:3, 6117:3 |
| risk_quota6 | X_local_without_M | 253 | 211 | 3.56% | 1524:3, 2540:3, 6446:3 |
| risk_quota6 | X_local_without_I | 112 | 96 | 8.04% | 2497:3, 3149:3, 6117:3 |
| risk_quota6_original | X_local_without_M | 253 | 211 | 3.56% | 1524:3, 2540:3, 6446:3 |
| risk_quota6_original | X_local_without_I | 111 | 95 | 8.11% | 2497:3, 3149:3, 6117:3 |

event_overlap.csv列六組新增事件date×code交集/聯集/Jaccard，包括不同候選與兩消融。三候選共用資料、規則近似，不能當三次獨立重現；日期/股票重疊、少數股票集中和門檻殘值均限制推論。沒有按稀疏子群另選規則。

## SELL、再進場與資金

| 候選 | 版本 | SELL票 | 未成 | 成交賣股日 | 5session回補 | 20session回補 | 完整20session追蹤分母 |
|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 9438 | 2228 | 4144 | 905 | 1441 | 4101 |
| RISK_probe | X_global | 9438 | 2228 | 4144 | 905 | 1441 | 4101 |
| RISK_probe | X_local | 9363 | 2245 | 4088 | 890 | 1418 | 4047 |
| RISK_probe | X_local_without_M | 9241 | 2236 | 4032 | 829 | 1346 | 3991 |
| RISK_probe | X_local_without_I | 9347 | 2270 | 4069 | 872 | 1404 | 4029 |
| risk_quota6 | F0 | 9093 | 2143 | 3987 | 846 | 1324 | 3945 |
| risk_quota6 | X_global | 9093 | 2143 | 3987 | 846 | 1324 | 3945 |
| risk_quota6 | X_local | 9036 | 2143 | 3961 | 840 | 1311 | 3921 |
| risk_quota6 | X_local_without_M | 8990 | 2156 | 3927 | 805 | 1277 | 3888 |
| risk_quota6 | X_local_without_I | 9013 | 2155 | 3940 | 831 | 1306 | 3900 |
| risk_quota6_original | F0 | 9455 | 2239 | 4154 | 911 | 1445 | 4111 |
| risk_quota6_original | X_global | 9455 | 2239 | 4154 | 911 | 1445 | 4111 |
| risk_quota6_original | X_local | 9349 | 2242 | 4088 | 892 | 1418 | 4047 |
| risk_quota6_original | X_local_without_M | 9241 | 2230 | 4037 | 837 | 1362 | 3996 |
| risk_quota6_original | X_local_without_I | 9323 | 2264 | 4064 | 874 | 1399 | 4024 |

每sell-code-day找下一個不同日BUY，整零拆票不重算，多次SELL可共享之後同一BUY。5/20內回補數與完整追蹤分母分列；期末未回補為右設限，不能當永久錯失。原恢復規則不改，帳戶路徑變化會影響後續回補。

| 候選 | 版本 | 經濟現金 | 銀行現金 | 應收 | 應付 | 盤前confirmed | 預留 | 未預留 | 原需求缺口 |
|---|---|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | 22.34% | 22.35% | 22.98% | 22.99% | 22.33% | 17.46% | 4.87% | 11.71% |
| RISK_probe | X_global | 22.34% | 22.35% | 22.98% | 22.99% | 22.33% | 17.46% | 4.87% | 11.71% |
| RISK_probe | X_local | 21.88% | 21.89% | 22.57% | 22.58% | 21.86% | 17.11% | 4.75% | 12.47% |
| RISK_probe | X_local_without_M | 21.49% | 21.50% | 22.18% | 22.20% | 21.47% | 16.85% | 4.62% | 13.14% |
| RISK_probe | X_local_without_I | 21.78% | 21.79% | 22.45% | 22.47% | 21.77% | 17.04% | 4.73% | 12.71% |
| risk_quota6 | F0 | 22.47% | 22.48% | 22.58% | 22.59% | 22.46% | 17.11% | 5.34% | 11.39% |
| risk_quota6 | X_global | 22.47% | 22.48% | 22.58% | 22.59% | 22.46% | 17.11% | 5.34% | 11.39% |
| risk_quota6 | X_local | 22.05% | 22.06% | 22.25% | 22.27% | 22.04% | 16.85% | 5.19% | 12.10% |
| risk_quota6 | X_local_without_M | 21.66% | 21.68% | 21.93% | 21.95% | 21.64% | 16.63% | 5.02% | 12.80% |
| risk_quota6 | X_local_without_I | 21.99% | 22.01% | 22.13% | 22.14% | 21.98% | 16.79% | 5.19% | 12.32% |
| risk_quota6_original | F0 | 22.25% | 22.26% | 22.99% | 23.00% | 22.24% | 17.46% | 4.78% | 11.74% |
| risk_quota6_original | X_global | 22.25% | 22.26% | 22.99% | 23.00% | 22.24% | 17.46% | 4.78% | 11.74% |
| risk_quota6_original | X_local | 21.82% | 21.83% | 22.57% | 22.59% | 21.80% | 17.12% | 4.68% | 12.48% |
| risk_quota6_original | X_local_without_M | 21.42% | 21.44% | 22.21% | 22.23% | 21.40% | 16.84% | 4.56% | 13.15% |
| risk_quota6_original | X_local_without_I | 21.71% | 21.72% | 22.44% | 22.45% | 21.70% | 17.03% | 4.66% | 12.71% |

以上均每日相對當日NAV平均；原需求缺口=max(desired_buy_value×1.0035−confirmed,0)/prior_NAV，含排名/最小量/配票共同作用，不是純資金排擠因果額。未成SELL不入confirmed；較低現金、少SELL或高成交率不能直接等同收益改善。execution_scenes及原逐日帳列成交原因/名目額。

## 集中、分段與限制

| 候選 | 版本 | 最大單股 | 最大前三持倉 | 第一獲利股/正利 | 前三獲利股/正利 | 正貢獻股數 |
|---|---|---|---|---|---|---|
| RISK_probe | F0 | 62.68% | 85.65% | 11.13% | 20.84% | 242 |
| RISK_probe | X_global | 62.68% | 85.65% | 11.13% | 20.84% | 242 |
| RISK_probe | X_local | 62.67% | 87.95% | 10.74% | 20.78% | 246 |
| RISK_probe | X_local_without_M | 62.76% | 87.79% | 10.42% | 20.27% | 242 |
| RISK_probe | X_local_without_I | 62.75% | 87.83% | 10.67% | 20.64% | 237 |
| risk_quota6 | F0 | 62.68% | 85.49% | 11.14% | 20.82% | 246 |
| risk_quota6 | X_global | 62.68% | 85.49% | 11.14% | 20.82% | 246 |
| risk_quota6 | X_local | 62.66% | 87.88% | 10.77% | 20.67% | 243 |
| risk_quota6 | X_local_without_M | 62.70% | 87.84% | 10.50% | 20.26% | 242 |
| risk_quota6 | X_local_without_I | 62.75% | 87.90% | 10.72% | 20.62% | 238 |
| risk_quota6_original | F0 | 62.70% | 85.76% | 11.08% | 20.85% | 244 |
| risk_quota6_original | X_global | 62.70% | 85.76% | 11.08% | 20.85% | 244 |
| risk_quota6_original | X_local | 62.68% | 87.96% | 10.74% | 20.78% | 245 |
| risk_quota6_original | X_local_without_M | 62.76% | 87.86% | 10.42% | 20.28% | 241 |
| risk_quota6_original | X_local_without_I | 62.67% | 87.80% | 10.69% | 20.66% | 237 |

top_profit_stocks.csv列每身份前十股與正利/淨利占比；所有股票在各ledger。持倉單股集中仍高，並未達成低集中保證，不能以股票多排除少數極端股風險。stock_attribution_delta.csv把消融與完整X各股票淨P&L差完整加總核對期末NAV差，不能把它當單一機制可加回原NAV的獨立收益。

new_account_segments.csv只用已存六個新帳戶年度收益列2017–19/2020–22/2023–25，不另模擬或拼接。原完整X的segments.csv與prefix_selection.csv按DECLARATION固定hash引用於上一輪資料夾，沒有重算。原歷史已參與研究、分段不冒稱全新樣本外。只測固定35bps；既有其他成本身份保持原結果，不補掃、不插值。

2026本輪新增模擬=0、選擇使用=0。前案2026至10/12已曝光且完整X約+37%弱於F0/0050的限制仍存在，只引用[前案原報告](../c1-position-exit-confirmation-20261018/REPORT.md)，不把新消融宣稱已做2026驗證。FORWARD真未見觀察=0/WAITING，Champion/FREEZE不換，LIVE/C2/C3與Workboard原生同步DEFERRED。

PIT/vintage、synthetic公司行動權利、缺價carry mark、OHLC限價/整零venue、T+2銀行時點/券商額及容量沿原研究代理。缺價mark曾占很高NAV，明細各ledger stale欄；精確排隊/逐筆/實盤買力未認證。沒有補新資料，本輪獨立核帳及安全trace不等於重新認證所有原始PIT。績效是研究模擬，不能冒稱實盤。

## 重現、查核與停止

`python CODE/run_xlocal_ablation.py`只允許historical、精確同hash/設定會REUSE；固定DECLARATION不得擴充或改期。`python tools/xlocal_ablation_research.py publish`驗證固定3×2與原receipt期間後發布；`report`整理由已保存帳戶產生；`verify`獨立核公司行動/股數、gross T+2/預留、NAV/成本、完整年度與KPI、共同known/S/首次/未變hard guard，不重跑策略。原始資料與本機F0由既有DATA來源索引定位；新六帳戶已可攜發布，舊參考保留原位置/hash。

一位既有唯讀helper只查四個規則/測試來源、無資料或模擬；root獨立採納其門檻隔離/UNKNOWN/狀態單次性核對。兩項通用防錯建議（reference原period、迴圈前固定3候選）在本輪實際宣告/原receipt及六帳戶身份另行精確查證，沒有污染或超跑證據；不為未發生的可變輸入情境改動已固定計算來源或重算。通用study入口仍依固定宣告使用，不宣稱任意輸入已fail-closed。

L3請求gpt-6.1-sol/high，實際root/helper model/effort/token/cache/費用UNKNOWN，Jev0。原harness followup回傳空，host agent終態證明執行；嚴格native response.target關聯仍UNKNOWN/BLOCKED_NATIVE_RECEIPT，沒有偽造或修共用治理。只以源碼審查內容整合，不聲稱嚴格native鏈已通。

VERIFIED與LOCAL_VALIDATION分列研究/本地結果；exact-source-SHA CI及停止回執留同TASK/STATE，雲端未確認不報PASS。結果沒有要求換候選或新一輪，限定研究負例同樣結案。原Writer完成後停止，原Agent驗收PENDING；不冒充actor採納、Workboard同步或自行開下一研究。
