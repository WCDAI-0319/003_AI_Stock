# 官方歷史產業分類核對

可確認 **155 筆有明載生效日的公司變更，涵蓋 152 個代號**。前案 63 份月營收歷史頁全部核對內容雜湊及標籤數，兩個市場均發現產業欄把後來分類套入舊年月。單靠報表的歷史資料年月，不能證明當時的分類、名單或發布日。

## 可採用的變更事件

| 市場 | 來源所載發布日 | 生效日 | 公司數 | 來源 |
|---|---|---|---:|---|
| 上櫃 | 2018-05-16 | 2018-07-01 | 6 | [櫃買中心公告](https://www.tpex.org.tw/storage/eb_data/10705/10702005461.htm) |
| 上市 | 2021-05-04 | 2021-06-01 | 11 | [證交所原新聞稿](https://investoredu.twse.com.tw/FileSystem/FileUpload/36bf48da-85e4-4383-ae7f-6a42ea3f1365.pdf) |
| 上櫃 | 2021-05-11 | 2021-06-01 | 10 | [櫃買中心公告](https://www.tpex.org.tw/storage/eb_data/11005/11002006321.html) |
| 上市 | 2022-05-05 | 2022-06-01 | 3 | [證交所原新聞稿](https://investoredu.twse.com.tw/FileSystem/FileUpload/9f7f9b1d-dfaa-446b-bc42-da29856e9a1a.pdf) |
| 上櫃 | 2022-05-10 | 2022-06-01 | 4 | [櫃買中心公告](https://www.tpex.org.tw/storage/eb_data/11105/11102010201.html) |
| 上市 | 2023-05-22 | 2023-07-03 | 47 | [證交所公告](https://twse-regulation.twse.com.tw/TW/int/DAT01_print.aspx?FLCODE=FE369062) · [原分類附件](https://www.twse.com.tw/staticFiles/announcement/announcement/1121802250-1.pdf) |
| 上櫃 | 2023-05-23 | 2023-07-03 | 56 | [櫃買中心公告](https://www.tpex.org.tw/storage/eb_data/11205/11202011201.html) |
| 上櫃 | 2024-05-15 | 2024-06-03 | 7 | [櫃買中心公告](https://www.tpex.org.tw/storage/eb_data/11305/11302010341.html) |
| 上櫃 | 2025-05-21 | 2025-06-02 | 11 | [櫃買中心公告](https://www.tpex.org.tw/storage/eb_data/11405/11402010541.html) |

[PIT_EVENTS.csv](PIT_EVENTS.csv) 每列記載一檔股票的生效事件。2018、2021–2025 有上述可驗事件，2017、2019、2020 在本樣本未取得足以辨認個別發行人的變更明細。2023 上櫃公告同頁的 30 檔興櫃另列，事件表只取上櫃 56 檔，這 56 檔的前分類保留 UNKNOWN。2023 年 3 月的制度公告提供新增與更名日期，個別公司名單以 5 月公告為準。[證交所制度公告](https://www.twse.com.tw/staticFiles/news/news/tsecnews/ff80808186cea0de018727a90a0600e2.pdf) · [櫃買中心制度公告](https://www.tpex.org.tw/storage/eb_data/11203/11200554281.html)

發布日欄採官方發文或新聞稿所載日期，日內時間未知。生效日與報表回查日各自保留。有明載舊分類時，自公告後可交易的決策起至生效前可依該公告使用舊分類。新分類從生效當日適用，遇非交易日則進到下一交易時點。樣本確立 155 次轉換，個別公司後續何時改類、轉板、下市或重新使用代號，需要相應記錄才能確立完整使用區間。未經核實的延續、無官方記錄的股票和歷史缺口保留 UNKNOWN。

## 歷史日期的反例

- 上市 3130 的 2017 年 3 月月表已列「數位雲端」。證交所到 2023-07-03 才新增該類，並將 3130 由資訊服務業改列。上櫃 5432 的 2017 年 2 月月表同樣出現「綠能環保」，而該類自 2023-07-03 新增，5432 本身更到 2024-06-03 才由光電業改列。[上市 2017-03 月表](https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_106_3_0.html) · [上櫃 2017-02 月表](https://mopsov.twse.com.tw/nas/t21/otc/t21sc03_106_2_0.html) · [證交所變更公告](https://twse-regulation.twse.com.tw/TW/int/DAT01_print.aspx?FLCODE=FE369062) · [櫃買中心 5432 公告](https://www.tpex.org.tw/storage/eb_data/11305/11302010341.html)
- 證交所歷史收盤行情的日期參數也只能證明行情日期。2022-05-31 查半導體與光電兩組，2340 已被歸在半導體且光電組沒有它，與 2022-06-01 的回傳一致。原公告載明 2340 從 2022-06-01 起才由光電業改列。證交所此查詢的歷史價格可循原規則核對，分組不宜當作當時的成分股。[2022-05-31 半導體](https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date=20220531&type=24&response=json) · [同日光電](https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date=20220531&type=26&response=json) · [生效公告](https://investoredu.twse.com.tw/FileSystem/FileUpload/9f7f9b1d-dfaa-446b-bc42-da29856e9a1a.pdf)

用已知前、後分類的公告與 63 份原報表交叉，發現 1,806 個「報表月早於所證生效月、卻已顯示新分類」的公司×月×事件對照，涉及 81 個市場／代號。這個數字是篩查警訊，重複月份與曾反覆改類的公司可能多次出現，不能當作全市場錯置率。後才創立的類別與 2340 生效前後的逐日反例，已足以否證這些來源的分類時點。63 份快照仍可供事後分層或對照資料偏差。

## 重現

在專案根目錄執行 `python -B DATA/local/tw-stable-sector-pullback-20261120/official_sector/build_evidence.py`。輸出回執 `source_receipts.json` 記錄官方來源回查時間、HTTP 狀態與雜湊，另附前案快照反例及四次日期明確的收盤行情查核。事件 CSV 的 SHA256 為 `a98332abc1a24d264421304f8a283db2c8ec294c1bc087ded4d76658b3fa70f0`。這批公告足供有限樣本核查。若需全市場無前視的產業比較，還需要具當時日期與公開憑據的完整市場名冊，以及涵蓋期間的產業變更與上市櫃轉進出紀錄。
