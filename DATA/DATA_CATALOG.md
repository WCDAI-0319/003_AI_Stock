# 資料目錄與邊界

| 類別 | 原本位置/索引 | Git策略 |
|---|---|---|
| 2017–2025原始年檔 | Initial_Files/yearly_2017..2025.zip | 唯讀本機；ORIGINAL_SOURCE_MANIFEST保存SHA |
| 002專案資料 | TW_Stock/DATA及所有子目錄 | 唯讀，不複製整樹，不對002push |
| 歷史CA對齊行情 | cache/history_ca_aligned.npz | 本機、SOURCE_MANIFEST的historical_panel |
| 既有C1 point-in-time targets | c1_independent_cash/targets/9fdd…npz | 本機、historical_targets及其values SHA |
| 已曝光2026合併行情/target | cache/combined.npz、c1_forward_corrected_20261013/shared_targets.npz | 本機、combined_panel/targets，截止2026-10-12 |
| 因果風險features | c1_risk_2341_20261014/historical_features.npz、當前forward_features.npz | 本機、features資產hash，不重算 |
| 交割日曆 | DATA/calendars/*.json | 上Git；包含交易休市但交割照常的日與T+2尾端 |
| 主線/診斷完整成果 | RESULTS/c1_execution_activation_20261014/ledgers | 上Git；state.npz只為凍結帳戶狀態 |
| 全部舊試驗/cache | HISTORY/LOCAL_EVIDENCE_INDEX.json指向原研究輸出 | 本機，按需要回查，不預設掃描 |
| 新模擬/cache/路徑 | DATA/local | 忽略Git，不覆盖旧wallet |

SOURCE_MANIFEST為外部資產path/byte/hash/target-values身分；calendars提供path/hash。來源根目錄由AI_STOCK_EXTERNAL_ROOT或忽略的local/paths.json設定。paths.example.json不含機器固定路徑。

本檔負責輸入資料期間、用途與缺口；研究結論與歷史從 [RESULTS/RESEARCH_INDEX](../RESULTS/RESEARCH_INDEX.md) 進入。來源可信度與 PIT 使用規則見 [PROJECT_DATA_TRUST_POLICY](PROJECT_DATA_TRUST_POLICY.md)，不在此重建研究報告或版本參數。

新input manifest需保留截至當時可用的財報/營收時間，不以今天快照回填；target排序/權重仍依凍結C1設定。核對日期、股號、價格與target對應，提供新資料截止與完整交割尾端日曆。新輸入算出的結果另存、標pending，不冒稱曾經由22帳戶驗證或全新OOS。

沒有網路自動下載、排程更新或原專案寫入。精確排隊/逐筆/容量等缺口沿用研究抽象，不作为整理或研究继续的新增门槛。
