# 月營收官方來源抽查

本次在 2017–2025 年間抽查公開資訊觀測站的單公司月營收、歷史彙總表及重大訊息。上市與上櫃各找到帶日期、時間及更正前後金額的真實公告，三筆抽查的歷史月表都已顯示更正值。現行月表只能證明本次讀到的金額，原表首發與改版時刻仍需獨立證據。

## 官方入口

| 來源 | 取回欄位與資料界線 |
|---|---|
| [證交所上市彙總 OpenAPI](https://openapi.twse.com.tw/v1/swagger.json) · [上市開放資料](https://data.gov.tw/dataset/18420) | 只讀 OAS `/opendata/t187ap05_L`。資料欄有出表日期、資料年月、公司代號、產業別、當月／上月／去年同期／累計、增減率及備註。規格沒有歷史年月或版本查詢參數，亦無公司首發或更正時間欄。 |
| [櫃買中心上櫃彙總 OpenAPI](https://www.tpex.org.tw/openapi/) · [上櫃開放資料](https://data.gov.tw/dataset/56510) | 只讀 OAS `/mopsfin_t187ap05_O`。欄位和版本缺口相同。兩份指定彙總資料集皆標免費，依政府資料開放授權條款第一版顯名使用。本次未請求可能回傳當期觀測值的資料端點。 |
| [櫃買中心 2017 官方年表](https://www.tpex.org.tw/www/zh-tw/statistics/salesRevenue?date=2017) · [2021](https://www.tpex.org.tw/www/zh-tw/statistics/salesRevenue?date=2021) · [2025](https://www.tpex.org.tw/www/zh-tw/statistics/salesRevenue?date=2025) | `date` 為西元年。上櫃與興櫃分表，欄位是資料日期及 XLS／ODS 連結。2017 年 5 月 [XLS 原檔](https://www.tpex.org.tw/storage/statistic/sales_revenue/O_201705.xls) 可讀取，伺服器 Last-Modified 為 2017-06-14 06:23:50 UTC，僅記為檔案 HTTP 中繼資料。ODS 轉檔未取得可驗內容。年表日期和檔案維護時間都不提供公司別首發或歷史改版軌跡。 |
| [MOPS 單公司月營收](https://mopsov.twse.com.tw/mops/web/t05st10_ifrs) · [歷史重大訊息](https://mopsov.twse.com.tw/mops/web/t05st01) | 歷史月營收表可查選定民國年月，回傳本月、去年同期、累計及備註，單位新台幣千元。重大訊息清單另列發言日期、發言時間和主旨，詳細頁有序號、事實發生日及說明。僅在內容明載金額時才綁定該事件。 |

使用官方公開表單做限量抽查，保留查詢參數、HTTP 狀態、讀取時間、回應雜湊及必要欄位。舊版 MOPS `mopsov.twse.com.tw` 公開表單可用，新版入口的直接 HTTP 測試遇到防護頁。授權資料集認列限於已列明的資料及範圍。互動頁與附件的公開可查性沒有驗證大量下載或再散布權限。[政府資料開放授權](https://data.gov.tw/license) · [櫃買中心網站使用條款](https://www.tpex.org.tw/zh-tw/gtsm_disclaimer.html)

## 有時計的實例

金額單位為新台幣千元。發言時間採觀測站顯示的台北時間。

| 市場／公司 | 營收年月 | 可證的公開事件 | 舊值 → 公告更正值 | 本次回查 |
|---|---|---|---:|---:|
| 上市 2340 光磊，現名台亞 | 2020-05 | [2021-01-21 17:27:50，序號 2](https://mopsov.twse.com.tw/mops/web/ajax_t05st01?step=2&firstin=true&off=1&co_id=2340&TYPEK=sii&seq_no=2&spoke_date=20210121&spoke_time=172750) | 349,163 → 401,936 | [401,936](https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_109_5_0.html) |
| 上櫃 3390 旭軟 | 2020-01 | [2020-03-13 16:49:21，序號 1](https://mopsov.twse.com.tw/mops/web/ajax_t05st01?step=2&firstin=true&off=1&co_id=3390&TYPEK=otc&seq_no=1&spoke_date=20200313&spoke_time=164921) | 39,009 → 51,969 | [51,969](https://mopsov.twse.com.tw/nas/t21/otc/t21sc03_109_1_0.html) |
| 上市 2371 大同 | 2024-06 | [2024-08-12 17:32:51，序號 2](https://mopsov.twse.com.tw/mops/web/ajax_t05st01?step=2&firstin=true&off=1&co_id=2371&TYPEK=sii&seq_no=2&spoke_date=20240812&spoke_time=173251) | 4,931,114 → 4,764,670 | [4,764,670](https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_113_6_0.html) |

三則公告各自證明新值在該發言時點已公開。公告引用的更正前數值是已辨識的前值，三筆初版實際公開時間及月表寫入更正時間仍是 `UNKNOWN`。若歷史決策早於這些公告，本次月表的更正值不可回填。

上市 2330 的 2017 年 5 月與 2025 年 5 月有公開發表事件，分別為 **2017-06-09 16:34:51** 和 **2025-06-10 13:47:55**。兩篇內文金額為約數 **72,796,000／320,516,000**，單公司月表目前精確值為 **72,795,974／320,515,951**。在兩個時點可證公開的是公告精度。原精確申報版與是否更早公開仍是 `UNKNOWN`。[2017 公告](https://mopsov.twse.com.tw/mops/web/ajax_t05st01?step=2&firstin=true&off=1&co_id=2330&TYPEK=sii&seq_no=3&spoke_date=20170609&spoke_time=163451) · [2025 公告](https://mopsov.twse.com.tw/mops/web/ajax_t05st01?step=2&firstin=true&off=1&co_id=2330&TYPEK=sii&seq_no=1&spoke_date=20250610&spoke_time=134755)

同一月表也可回查 2330 的 2021 年 5 月精確值 112,359,668。該探針只取月表，首發與版本時計維持 `UNKNOWN`。[單公司月營收](https://mopsov.twse.com.tw/mops/web/t05st10_ifrs)

上櫃 8299 於 2025 年 5 月有現行歷史金額 5,689,559。其 2025-06-01 至 06-12 的歷史重大訊息有 5 筆，主旨沒有月營收，故首發時計保留 `UNKNOWN`。沒有查到重訊，仍可能以例行月營收表或其他管道公布。只收有重訊的發行人可能偏向特定公司或更正事件。這批非隨機抽查可驗證來源能力與陷阱，無法推估原 eligible universe 的年或產業覆蓋。[上櫃 2025-05 月表](https://mopsov.twse.com.tw/nas/t21/otc/t21sc03_114_5_0.html) · [MOPS 歷史重大訊息](https://mopsov.twse.com.tw/mops/web/t05st01)

## 再驗與資料採用界線

在專案根目錄執行 `python -B DATA/local/tw-stable-revenue-availability-20261120/official_probes/probe_sources.py`。回執在同目錄的 `source_receipts.json`，包含限日期和單公司的 POST 探針、詳細頁 GET、指定歷史年月的報表與經濟單位。回讀時間與 HTTP 欄只反映當次取證。股票代號與發言時市場別優先於目前公司名稱。

可用 `application/x-www-form-urlencoded` 將 `step=1&firstin=1&off=1&TYPEK=all&queryName=co_id&inpuType=co_id&co_id=2340&year=110&month=01&b_date=21&e_date=21` 送到歷史重大訊息的公開查詢端。詳細頁以上一列所附 `seq_no`、`spoke_date`、`spoke_time` 與 `TYPEK` 綁定。單公司月表使用 `ajax_t05st10_ifrs`、`isnew=false` 及兩位月份，並省略日區間。[MOPS 查詢端](https://mopsov.twse.com.tw/mops/web/ajax_t05st01)

保留 `revenue_month`、`version_value`、`published_at`、來源及精度。只有公開時點已與金額或報表版本配對的觀測，才可在其後適用的決策時點納入。有證據能證明公開日期但缺日內時間時，從下一個可交易決策時點開始。報表年月、常見法定申報期限、檔案修改日期和下載時間各自保留，不代入公司首發時點。[證交所申報時限文件](https://twse-regulation.twse.com.tw/TW/GetFile.ashx?FILEID=0000366147)
