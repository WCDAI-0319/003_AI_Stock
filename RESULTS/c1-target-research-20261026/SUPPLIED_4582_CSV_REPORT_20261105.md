# 使用者提供4582／2026年8月CSV：已接入一個月份

**這份CSV有效，已補入4582的2026年8月暖機來源。** 原CSV保持不變，2342bytes／SHA256 `4172142ffe768f604af9cbfaa7b97882b3f6b5fc84bd438f79e6f53d40ff84b3`；原始檔與正規化價格資料均留003 ignored DATA/local。來源明列`USER_PROVIDED_OFFICIAL_EXPORT_FORMAT`／`USER_ATTACHMENT`，並非本機HTTP下載成功證明；原伺服器下載時間UNKNOWN，正式本機留存時間另記。

| 核對項目 | 結果 |
|---|---|
| 標題 | 民國115年08月、4582、聚恆-創 |
| 編碼／欄位 | CP950；官方日成交資訊10欄及頁尾說明，尾端空欄正確處理 |
| 日期／完整性 | 2026-08-03至08-31，21筆；唯一遞增，與既有官方3051八月實際日期及官方年度日曆逐日一致 |
| 價量 | 未還原OHLC匯出欄位、正價格及高低界限通過；成交量為股，合計4,556,163股，未乘1000 |
| 8/26 X0.00 | 原樣保留；與已存官方除息事件對上。8/25收盤23.35等於官方除息前收盤，官方參考價22.55，沿原式A=23.35/22.55；不從X或當日收盤反推 |
| 4582最近61序號的有效收盤 | 16 → 34筆；21筆新增資料中有18筆位於這個窗口 |
| 全體已核月份 | 46 → 47／390，待核344 → 343對 |
| 尚未完整核驗的標的 | 仍28檔；單檔尚有其他月份或首次交易／市場移轉歷史待核 |
| 最新資料／營收 | 行情11/5、本國上市997檔、993對本前期YoY／4未知保持；財務first-seen ledger完全未改 |

本次驗證能確認檔案內容／格式、日期覆蓋及已知事件的交叉一致性，不能獨立認證使用者端原HTTP連線或下載時間。正常網頁下載至少已提供這一份有效檔案，**不據此宣稱程式查詢限制解除**。原4582八月HTTP307回執及拒絕body保持；沒有重送查詢、換IP／cookie、補價、縮名單或擴用其他月份。

新增CSV parser檢查代碼／月份、股數單位、有限OHLC、排序／重複／缺交易日、頁尾位置；另驗原CSV與正規化body雜湊、別名綁定、假HTTP200及正規化內容不一致。12項CSV測試與4項受影響保存成果測試通過；原23項來源／36項parity證據未受影響部分復用。有限程式審閱未發現此4582八月接線的重要錯誤；日曆完整性由root另以既有官方來源核對，非助手自行查數據。

導入用新`user_export_4582_202608_4172142ffe76`別名保存原CSV、正規化JSON及人工來源回執。`prepare_official.py --user-exports`明確指定准入，不取代原失敗回執，也不允許靜默取代HTTP200機器來源。每次重驗會比對原CSV、正規化body與重新解析結果。

實際新snapshot及重驗均回**exit2／BLOCKED_OFFICIAL_WARMUP_ACCESS**，符合剩餘缺口；未產生委託、帳戶輸入或v2狀態，D0仍未正式指派。原19計算碼／settings／FREEZE、舊403日帳、0050、費用35bps及15票規則不動。沒有重跑策略帳戶、CI、60日、LIVE或對外聯絡。

一條離線重驗命令（003根目錄；不連網，exit2代表整體仍受阻）：

```powershell
& './DATA/local/portable160/.venv/Scripts/python.exe' -B CODE/portable160/prepare_official.py --cache DATA/local/portable160/current_official_20261105 --output DATA/local/portable160/current_official_20261105/supplied_csv_readiness --verify-existing
```

目前4582仍待核的月份為：2025-11、12；2026-01至07、09至11。若有實際首次交易或市場移轉證明，可按原規則釐清較早月份是否確實無交易；不能直接以上市日切掉可能存在的上櫃歷史。其他27檔的既有缺口未變，完整[最新逐檔月份清單](SUPPLIED_4582_CSV_EVIDENCE_20261105/missing_warmup.csv)已保存。這次只補一個已提供的月份，不要求使用者重抓整批或重選策略；其他資料仍需正常可取得的官方原檔／歷史證明，原拒絕入口未自行恢復抓取。

[本次來源准入](SUPPLIED_4582_CSV_EVIDENCE_20261105/CSV_ADMISSION.json)／[前後核驗差異](SUPPLIED_4582_CSV_EVIDENCE_20261105/ADMISSION_DELTA.json)／[測試](SUPPLIED_4582_CSV_EVIDENCE_20261105/csv_tests.txt)／[程式審閱回收](SUPPLIED_4582_CSV_EVIDENCE_20261105/review_integration.json)。
