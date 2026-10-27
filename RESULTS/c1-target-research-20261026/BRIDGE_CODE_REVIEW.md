**發現 3 項應在接入研究帳戶前處理的問題。** 本次只作指定四檔的靜態審查，沒有執行或數值驗證。

1. **P1：分割後缺少有效收盤價，仍沿用分割前原始 mark，會錯估 NAV。**
   [real_share_bridge_20261027.py:223](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:223) 複製舊 marks，只在當日 close 有效時更新；第 227 行隨即估值。若當日有分割／合股而 close 缺失，book 已轉換股份數，卻仍用舊股單位的價格估值並提交。這不是一般的 stale-price 延用，而是價格與股份單位不一致。
   **修正：**股份單位改變後，要求對應新單位的有效估值依據；缺少時整個 step 拒絕提交。若採明示事件換算的暫時估值，須另標來源與假設，不能靜默沿用。補分割／合股且 close 缺失的原子回復測試。

2. **P2：所謂 kernel／exact book reconciliation 只有股份，沒有現金與費用。**
   [real_share_bridge_20261027.py:206](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:206) 將 Decimal 現金與交易義務轉成 float 交給 kernel；第 213–219 行再從 fill 的 quantity／price 重建 exact book，並重新計算費用。第 220–222 行只比對庫存，沒有核對 kernel 的 fee／notional、結算應收應付或經濟現金。因而 returned fills 與 exact book 的現金帳可以不同而仍成功返回。
   **修正：**明確指定 Decimal 帳為權威，保存並核對每筆 gross／fee／net 及按到期日彙總的交易現金差異；為 float kernel 訂明容差與超限拒絕條件。股利付款應獨立核對，不能混入交易現金比較。

3. **P2：session snapshot 未綁定 decision 實作，不能保證還原的是同一策略交接。**
   [real_share_bridge_20261027.py:104](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:104) 只綁 bridge／kernel 檔案；[restore 第 256 行](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_bridge_20261027.py:256) 比對 cfg、codec 名稱及這份 code identity，沒有 planner／controller／codec 實作身份。兩個實作不同但使用相同 codec 字串與設定的 session，可以接受同一快照，下一步決策卻不同。`strategy_id` 字串不能取代這個綁定。
   **修正：**快照及 restore 加入明確 decision-chain／codec 版本或來源雜湊契約；不同實作拒絕還原。這不要求本次驗證策略演算法本身。

其餘實讀結論與保留限制：

- own NAV 包含應收與待交付股份；planner 的 economic projection 與 confirmed buying power 分開，賣單另按 tradable 數量限制。
- 委託先經 child-ticket mapping，再合計實際買單預留並檢查買力；上限為 15 張。未見 `qty *= synthetic factor` 路徑。
- 現金／配股要求使用本 bridge 保存的 own eligibility；資格日期是否合法仍由上游來源核定，本次不要求重做。
- `step` 的主要工作位於 candidate runtime，例外時呼叫 decision codec 回復；但完整回復能力依賴 codec。指定範圍未包含預設 selected codec 實作，**不能認證它完整保存所有經濟狀態**。
- `signal_date == last_date` 可證明與上一個已處理 session 綁定，不能獨立證明傳入 weights 確實由該日資料產生，亦不驗證是否跳過交易日；這是上游 session admission 契約。
- OHLC 成交、零股與成交量比率仍是明示研究假設；沒有要求本次改造它們。來源資格、認購、零碎處理及新績效也不在本次審查範圍。
- 未讀 Git base 或 B050 計畫正文，因此不宣稱完成 base diff 或完整計畫符合性認證。

實際證據：只讀指定四檔；未讀共享資料／帳戶，未連網、計算、執行測試或寫檔。測試內容已閱讀，不聲明 PASS。

Native runtime：requested＝ASTRA_MEDIUM／gpt-6-astra／medium；observed model、observed effort、runtime certification＝**UNKNOWN**。
