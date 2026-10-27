本次有 **2 項 P2 入場／身分綁定缺口**，建議首次 STARTED 前修正；未發現已讀路徑中的確定現金股利雙計或拆股重複乘數。

1. **P2：`run()` 未驗證實際 bundle 與宣告指紋一致。**
   [real_share_benchmark_20261027.py:176](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_benchmark_20261027.py:176) 只比較 `bundle['fingerprint']` 與宣告；實際執行卻另外使用可修改的 `events/cfg/calendar/dates/arrays`（182–197 行）。例如 prepare 後修改事件 rate 與 terms，保持 fingerprint 不變，執行及獨立 verifier 都會使用修改後事件，仍可帶著原 event hash 發布。213–214 行檢查磁碟來源不會發現這種記憶體變更。
   **修正：** STARTED 前重新核對事件 digest、cfg、calendar、case/id 與實際日期／價格陣列的內容綁定；凍結或複製通過驗證的執行 payload。這是可達的防錯缺口，**不是已觀察到 bundle 被修改**。

2. **P2：producer_sources 未涵蓋會影響實際 planner 的直接依賴。**
   [real_share_benchmark_20261027.py:153](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_benchmark_20261027.py:153) 列入 `contingent_cash.py`，但該檔 [第 4–5 行](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/c1_independent_cash/contingent_cash.py:4) 還載入 `engine_contingent` 與 `execution_cash`，其 `plan_orders()` 在 12–13 行實際呼叫兩者。兩個依賴變更可改變規則驗證／NAV 計算，現有指紋和最後來源重驗不會改變或報錯。
   **修正：** 納入實際 planner 依賴來源綁定，並在 STARTED 前與完成前核對。我未讀取這兩個範圍外檔案，不判斷其內部正確性。

其他已讀觀察：

- 未付股利與 confirmed buying power 分離；整股拆分、股利請求、付款及 T+2 交易現金各自處理。
- 驗帳器獨立於 ShareBook，會重建數量、費用、到期現金及 NAV；它使用同一份傳入事件，不能代替來源或 bundle 入場驗證。
- STARTED 排他建立、未完成帳戶禁止盲目重跑及每日 snapshot 的設計符合保留部分失敗的要求。
- adapter 現行 `_source_refs()` 已拒絕同一已准入來源集合內的值衝突，先前指出的衝突跳過問題已不見於本次讀到的版本。

**證據與限制：** 僅讀指定九檔的相關程式／測試；未執行測試、計算或讀資料、來源本文、帳戶與輸出。7 案 PASS 是 root 提供的陳述，非本次驗證。來源完整性、原始價格資格、實際帳戶結果及交易可執行性均未認證。

**Native runtime：** requested ASTRA_MEDIUM／gpt-6-astra／medium；observed model、effort、runtime certification 均為 **UNKNOWN**。
