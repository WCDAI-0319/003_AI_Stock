**發現 2 項具體問題；建議修正後再發布此 frame／snapshot 介面。** 未執行測試，以下為程式閱讀結論。

1. **P2：同時點可交易的買入股份，未在該 frame 釋放。**
   [real_share_runtime_20261027.py:140](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_runtime_20261027.py:140) 的最後一次 `advance(at)` 位於成交迴圈之前。買入在 [real_share_book_20261027.py:252](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_book_20261027.py:252) 建立 pending claim，即使明確指定 `tradable_at == at`，frame 結束仍不可賣。
   因而，同一 frame 的 BUY→SELL 會因庫存不足失敗，但拆成兩次相同時鐘的 frame，第二次起始的 `advance` 卻會釋放股份並允許 SELL。**成交有效性取決於 frame 如何分組。**
   應明確選定同時鐘成交語義：若支援 caller 所給順序，就在每筆成交後處理當時已到期的股份釋放；若不支援同時鐘轉售，應一致拒絕，不能靠第二個同時鐘 frame 繞過。新增合併／拆分 frame 的一致性測試。

2. **P2：component 映射掩蓋空白原始事件 ID。**
   [real_share_runtime_20261027.py:130](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_runtime_20261027.py:130) 在驗證原始 ID 前將其轉為非空 JSON 字串。例如 `event_id=''` 且 Eligibility 同樣為空，會變成非空 component ID，通過 base 原本的 event-ID 必填檢查。`None` 等非字串也可能被映射後接受。
   應在 component 映射前要求原始 `event_id` 為非空字串，並對原始 code 作一致型別檢查；測試失敗時 snapshot 完全不變。

本次其餘確認與保留界線：

- **原子性：**frame 在 deepcopy 上完成 advance、actions、trades，最後才替換 book；一般驗證失敗不會提交前面已做的變動。
- **ID 隔離：**CASH／BONUS component 分離，base 的 ACTION／TRADE 股份鍵也已分離；先前跨命名空間覆寫問題已在所讀版本中修正。防重集合包含在快照中。
- **快照：**Decimal、tuple key、set 可被明確編碼還原；digest、identity、calendar、code hash 有比對。但 restore 只核頂層欄名／日曆，**不是完整的內部帳務狀態驗證器**。例如不核每項 claim 的型別、時序及其與防重集合的關係。若限定還原本 runtime 自產且未修改的 capsule，可作明示限制；不要稱作任意狀態的驗證通過。
- **依賴與截止：**有固定費率、不可修改 identity、frame 不超過所綁 cutoff 的檢查。SHA 欄位與來源內容是否相符、原始價格是否真的未還原，仍由上游負責；這裡不能認證。
- **暫不要求：**策略 controller／委託預留、來源資格驗證、認購與零碎權益處理均明列在此次範圍之外。
- B049 TASK 計畫正文及 Git base 未在允許讀取範圍內；本次依派工描述與三份工作檔審查，未宣稱完成 base diff 或完整計畫比對。

實際證據：只讀指定三檔；沒有網路、共享資料、帳戶、計算、測試執行或寫檔。

Native runtime：requested＝ASTRA_MEDIUM／gpt-6-astra／medium；observed model、observed effort、runtime certification＝**UNKNOWN**。
