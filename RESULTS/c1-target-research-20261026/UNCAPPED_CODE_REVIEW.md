發現 1 項需修正的 fail-closed 缺陷：

- **[P2] 必要續接狀態缺漏可能通過檢查。** [uncapped_execution_20261027.py:70](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/uncapped_execution_20261027.py:70) 使用 `set(saved) < required` 判斷缺欄。若 probe snapshot 缺少必要欄位 `restore`，但包含選填 `_source_exposure`，兩集合互不包含，條件為假，因此不拒絕。後續會保留新 controller 的初始 `restore`，混入已恢復的歷史狀態。應直接要求 `required <= saved_keys`，並維持禁止未知欄位；補上「缺必要欄位但含選填欄位」的測試。

其餘指定程式碼未見具體缺陷：裁切插入點保留原完整 BUY 資金檢查；部分成交及零額度有終止狀態；oddlot 不成交仍保留 auction 預算語意；帳本使用實際成交量；共用成交量按實際成交扣減；runner 建立各情境自己的歷史及續接狀態，並檢查 checkpoint fingerprint。

證據與限制：已唯讀指定四檔，未執行測試、計算或讀取任何帳本／原始資料。未讀取範圍外的 binding、原始 engine 或 verifier，故不認證其內部正確性或實際來源一致性，也不認證數值結果。

Native evidence：已實際執行來源讀取；observed model、effort、runtime configuration certification 均為 **UNKNOWN**。
