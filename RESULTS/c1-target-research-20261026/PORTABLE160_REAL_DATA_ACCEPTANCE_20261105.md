# 160基準：兩日真資料離線驗收

本次要求的checkpoint已完成：同一輸入下，repo可攜入口與原位完整計算模組的兩日目標、委託及控制器狀態完全相同。36項針對性測試、一鍵保存成果重驗證及package檢查通過。這是既有資料的決策介面驗收，沒有送單、成交、舊帳本重播或新增績效結果。

原Writer C_AIStock_2 / Codey、thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746`、INPUT blob `774d4e8da14d5b77e9cdf26c4c21a41039dc893c`保持；接續發布fa4e911的同TASK工作。最新範圍已轉為落實，本次沒有續算403日舊帳、補335事件或套用通用畸零款假設。原完整實股策略對0050比較仍未完成。

| 項目 | 第一天 | 第二天 |
|---|---|---|
| 訊號日／觀測筆數 | 2026-10-07／2378 | 2026-10-08／2379 |
| 下單交易日 | 2026-10-08 | 2026-10-12 |
| T+2交割日 | 2026-10-13 | 2026-10-14 |
| 帳戶快照 | 100萬元、空倉、未送單／無成交 | 同樣100萬元空倉；僅接續第一天控制器狀態 |
| 完整目標軸／正權重 | 2040檔／6檔 | 2040檔／6檔 |
| 委託張數 | 10票：4整張＋6零股 | 10票：4整張＋6零股 |
| 含35bps費用預留 | 991,921.51665元 | 991,681.027875元 |
| 其中費用預留 | 3,459.61665元 | 3,458.777875元 |
| 未預留買力 | 8,078.48335元 | 8,318.972125元 |
| 原函式對照 | 完全相同 | 完全相同，接續狀態相同 |

全部票單為PLANNED；這只表示產生計畫。第一天計畫未當作第二天持股，也沒有以假設成交回填現金。完整[第一天票單](PORTABLE160_EVIDENCE_20261105/day1/orders.csv)、[第二天票單](PORTABLE160_EVIDENCE_20261105/day2/orders.csv)、目標與狀態均保存於同一證據資料夾。

## 資料確定到哪裡

原始OHLCV／actions／當時資格快取實際有2380個觀測日，起2017-01-03，截至**2026-10-12**，2040代碼含0050。兩份輸入各自只取訊號日以前的完整前綴；10/12行情未進入10/7、10/8特徵。9個行情欄位與原來源逐值相同；4個財務欄位與原快取及原`extend_financial`函式逐值相同。價格未還原、量為股、營收年增率以百分數表示；actions沿原訊號中性化因子，並非權益入帳表。

營收歷史快取只到**2025-12-31**。兩訊號日各1918列有明列代理可得日、122列未知，**0列能認證為原始公告首次可得日期、0列仍在120日內**。底層CSV明列`PIT_PROXY_RESEARCH_ONLY`及`M_PLUS_1_DAY_10_AFTER_CLOSE_THEN_NEXT_TW_OPEN`；最後已知代理日期保留2025-12-11，只推進年齡，沒有加入2026新營收或從年齡倒推公告日。原策略在陳舊／未知資訊下的分支保持，因此仍可能產生目標；不能把這些票單當成當期完整營收訊號。詳見[輸入manifest](PORTABLE160_EVIDENCE_20261105/input_manifest.json)及[欄位／原始CSV身分核驗](PORTABLE160_EVIDENCE_20261105/source_field_audit.json)。

交易軸只使用實際觀測行情日期；交割軸使用已pin的歷年與2026日曆，含20個明列的只交割日期。10/13、10/14另標為未觀測行情的日曆尾端，沒有誤稱只交割或新增行情。最新10/12訊號缺已核下一交易日及完整T+2尾端，故未納入兩日驗收；最後兩個完整可用訊號是10/7、10/8。既有日曆對特殊／地區延遲未完全認證的限制保持。order當日事件隔離旗標來自既有回顧快取，並不證明公告在當時盤前已留存。

## 程式修正與驗證

`calendar`現專指交割軸；真資料另須明列`trading_calendar`，下一下單日沿交易軸判斷，T+2沿交割軸。僅舊人造輸入可明列相容模式沿用同軸。狀態升為v2並綁定兩份日曆，只可向尾端追加；舊v1及日期修訂不得靜默續接。這改變repo包裝碼身分，既有已驗收ZIP保留原版本，19份原計算碼、settings及FREEZE未修改。

原函式對照使用完整原模組import，沒有呼叫wrapper的run／prepare／account_view，也沒有simulate／歷史帳戶入口。參考端自行持有兩天的控制器記憶，沒有從實際next_state取狀態湊答案。對照涵蓋全部目標、股數、限價、整零拆票、費用預留、買力、風控／planner診斷及P3／probe／planner狀態，逐項exact equality，見[parity](PORTABLE160_EVIDENCE_20261105/parity.json)。

最終審閱兩項P2均修正：只挑真正相鄰的兩組可用日期；獨立核對狀態capsule雜湊、輸入雜湊、code／環境／日期／日曆及行情前綴。回歸已先見失敗再通過；[實際兩日綁定核驗](PORTABLE160_EVIDENCE_20261105/artifact_bindings.json)通過，原數值對照直接復用，未重播帳戶。初版manifest將日曆尾端混列只交割日期的標籤亦修正；原版留存，輸入與決策bytes未變。

- Python3.12.14／NumPy2.3.5／pandas2.2.3隔離環境：24項portable測試＋12項adapter／綁定測試通過；[測試紀錄](PORTABLE160_EVIDENCE_20261105/portable_tests.txt)、[adapter紀錄](PORTABLE160_EVIDENCE_20261105/final_adapter_tests.txt)。
- 一鍵核4份原來源、26個保存檔及兩日exact parity通過；不重新計算歷史帳戶。
- `tools/verify_package.py`通過：726複製來源身分、原17計算檔／4正式profile／22研究wallet及2benchmark／6compact sensitivity保存檢查；不simulate。
- [保存證明](PORTABLE160_EVIDENCE_20261105/preservation.json)：403日帳本與完整恢復狀態雜湊維持；0舊帳戶／0050重播，未套用2027單筆例外或通用畸零假設。
- 只復用原SOL_HIGH助手做有限程式審閱，沒有Astra請求／主模型切換。最終真FINAL一次綁定並採納，事件digest `6a0ddf5c8239a40ea742bfb71401d73df0b028e7fbbead3965eae76731587ee6`；requested為gpt-6.1-sol/high，實際模型、effort及tokens仍UNKNOWN，不能當節費證明。[回收](PORTABLE160_EVIDENCE_20261105/review_integration.json)

## 一條可執行命令

在003根目錄執行，驗證現有成果，不覆蓋或重播：

```powershell
& './DATA/local/portable160/.venv/Scripts/python.exe' -B DATA/local/portable160/accept_cached.py --output DATA/local/portable160/real_acceptance_20261105 --verify-existing
```

實際輸出：`VERIFIED_SAVED_TWO_DAY_EXACT_PARITY`，26 artifacts／4 sources，orders_sent=0。移除`--verify-existing`並指定**新的不存在目錄**，同一入口會依序建立快取輸入、跑兩日CLI及完整原函式對照；已有目錄則拒絕覆寫。新環境先依portable160 requirements建立同版本Python環境，將[adapter原碼快照](PORTABLE160_EVIDENCE_20261105/ADAPTER_SOURCE/)還原至`DATA/local/portable160`，並提供manifest指定的既有本機快取；原始行情／財務陣列和venv不入Git。原位19模組仍須在repo，不能單獨搬此資料夾冒充完整ZIP。大型JSON使用無損gzip保存，解壓後與本機原成果逐byte相同；公開檔完整性及解壓SHA見[PUBLISHED_FILES](PORTABLE160_EVIDENCE_20261105/PUBLISHED_FILES.json)。

## 下一個真正決策

建議下一階段使用**官方免費日收盤資料＋月營收，從實際留存首日建立可得時鐘**。上市行情可用[證交所個股日成交資訊](https://accessibility.twse.com.tw/zh/trading/historical/stock-day.html)；上櫃來源以[櫃買OpenAPI](https://www.tpex.org.tw/openapi/)作候選。官方[月營收資料目錄](https://data.gov.tw/dataset/18420)明列免費、出表日期／資料年月與營收欄位，但出表日期不能直接證成每家公司首次公告時間，也不提供「前期YoY已於當時可得」的完整歷史證明。本輪只查文件／目錄，未下載新行情或財務；櫃買文件抓取回403，TWSE文件入口可開但Swagger抓取未完成，不宣稱新接線已可用。

建議的最早有效起點為：使用者核定當期來源／留存時鐘後，**D0完整收盤快照成功保存並核驗，D1為日曆確認的下一交易日**；不回填今天以前的首次看見時間。起算前還須補齊10/12後行情、當期資格／actions、可核營收／前期值及交易／交割尾端，維持完整warmup與確定的代碼軸；若前期YoY缺失，保留UNKNOWN。這些前置資料未完成，因此不承諾11/6或其他固定日可開跑。

真正取捨是是否採用「官方免費來源、保守first-seen留存時鐘」進行新的當期資料接線。這是新資料取得／時鐘決策，依最新handoff留待使用者決定；本次不自動蒐集、不啟60日觀察、排程、CI、Slack、券商或LIVE。
