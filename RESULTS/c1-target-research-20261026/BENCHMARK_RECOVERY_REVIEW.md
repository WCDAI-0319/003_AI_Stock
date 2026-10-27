發現 **1 項 P2 重複復原防護缺口**；其餘已讀新增路徑未見確定的前綴重算或股利重複入帳問題。

**P2：復原排他標記綁定整份 certificate digest，沒有鎖住同一帳戶／前綴。**
[real_share_benchmark_20261027.py:313](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_benchmark_20261027.py:313) 使用 `RECOVERY_STARTED_<digest(recovery)>.json`。驗證沒有禁止 certificate 額外欄位，因此同一有效證明加上不同備註，就會得到另一個標記。若第一次復原已執行部分工作、但在下一筆 daily/state 寫入前失敗，原前綴雜湊仍相同，第二份證明可通過檢查並再次執行該尾段；兩份證明並行也不互斥。

建議改為同帳戶固定的排他標記，或以原 STARTED＋prefix/state 雜湊建立固定復原識別，並在任何復原副作用前排他建立。後續再次復原應有另外明示的處理流程。**本次未觀察到實際重跑。**

已確認的程式行為：

- `capture_date()` 使用價格 session 日期；T+2 calendar 保留獨立用途。
- 85–95 行只允許未處理事件的 `capture_date` 改動，其餘事件欄位必須相同。
- 98–117 行重綁事件身分及允許的本模組來源雜湊，保留 packed book／decision state。
- 300–312 行核對前綴日期、行數、來源與 snapshot；321 行從 `start` 開始呼叫引擎。
- 補抓資格要求 restored book 正處於該 CLOSE；不以歷史 ledger 數量直接替代當前 own book。

**限制：** 只讀指定程式及測試，未讀 certificate、daily/state 或實際來源，未執行測試／計算。1481 行、唯一 capture 差異、實際 dry-rebind 及 12 案 PASS 均是 root 提供的資訊，本次未獨立認證。現有檢查也沒有把 restored book 的全部經濟狀態逐項與 ledger 尾端重建值比對；其一致性仍依賴 root 已核實並凍結的 snapshot。

**Native runtime：** requested ASTRA_MEDIUM／gpt-6-astra／medium；observed model、effort、runtime certification 均為 **UNKNOWN**。
