發現 3 項應修正的程式邊界問題；未讀實際來源、快取或輸出，因此不判定已收集資料受到影響。

1. **P1：307 仍可能被自動跟隨，安全拒絕頁未必會進入拒絕處理。**
   [rights_primary_sources_20261027.py:111](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/tools/rights_primary_sources_20261027.py:111) 使用預設 `urllib.request.urlopen`，其 redirect handler 可自動跟隨帶 `Location` 的 307。現有測試直接 mock 成 `HTTPError`，只覆蓋「307 已拋錯」的分支，沒有覆蓋真正的 redirect 行為。這也可能將已審閱的 HTTPS URL 轉到未核准來源，而 receipt 仍保留原 primary authority。應停用自動 redirect，保存 3xx、Location 與拒絕內容；是否另行允許正常轉址須明確決定，不能由預設 handler 執行。

2. **P1：正文雜湊沒有綁定實際用於正規化的衍生檔。**
   [rights_cohort_20261027.py:37](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/tools/rights_cohort_20261027.py:37) 僅驗證 `.body`；[第 63 行](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/tools/rights_cohort_20261027.py:63)直接讀 `.parsed.json`，第 115、183、192 行亦直接採用 `.text`、`.reparse.json`、`.pdf_tables.json`。這些檔案若過期或改變，正文雜湊仍通過，產生的 claim 卻標上未改變的正文 SHA，無法證明欄位真的取自該正文。應從已驗證正文重建，或驗證衍生檔 SHA、parent-body SHA 與解析器版本；多數固定欄位 adapter 也應核對完整欄名／單位，不能只靠列寬與年份。

3. **P2：沒有驗證查詢 URL 的日期與附加 claim 的日期一致。**
   [rights_cohort_20261027.py:80](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/tools/rights_cohort_20261027.py:80) 以 request URL 找 receipt，卻以 request 的另一個 `model_effective_date` 欄呼叫 parser、附加 claim。[rights_terms_20261027.py:66](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/tools/rights_terms_20261027.py:66)只檢查日期格式；response 又明示不回傳除權息日。因此 URL 與 metadata 日期若不一致，同代碼的有效回應可被標成錯誤日期的 `KNOWN` 金額，現有 exact-key join 不會攔住。應檢查 URL 的股票／日期參數、request metadata 及 receipt 一致，保留目前「query-bound、response 未回顯日期」限制。

其他實讀結論：

- `attach_claim` 使用精確 `(code, date)`；未匹配列只作診斷，沒有按年份或最近日期補配。
- 明確零與缺值分開；每千股配股／認購比例除以 1000，股票股利貨幣與 split 倍數分欄；多個不同值保留 `CONFLICT`。
- 2059／8374 的語言或日期衝突保留為隔離候選；沒有自動選值。
- `first_vintage` 未被推定，銀行入帳固定為 false；本次程式未見寫回既有帳戶。
- 未看到現金組成項合計的專門驗證。固定欄位是否確為「總現金」而非單一來源組成，需由 root 用已保存來源確認；本次不能認證。
- readiness 條件未涵蓋認購繳款期間或修正鏈完整性。不過目前 `first_vintage`／`fraction_rule` 沒有取得值的路徑，不能據此宣稱現有輸出已錯誤標為 ready；這是日後補欄位前應補強的條件。

實際證據：讀完指定六檔；沒有網路、程式／測試執行、資料計算、共享來源或輸出讀取、寫檔。合成測試只閱讀，未宣稱 PASS。

Native runtime：requested＝ASTRA_MEDIUM／gpt-6-astra／medium；observed model、observed effort、runtime certification＝**UNKNOWN**。
