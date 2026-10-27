**發現 1 項應補強的衝突拒絕問題；未確認實際資料有觸發。**

- **P2：adapter 信任 `fields` 的 KNOWN 摘要，卻跳過 evidence 中不同值的 claim。**
  [_source_refs 第 31–33 行](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_event_adapter_20261027.py:31) 遇到與摘要值不同的 evidence 就 `continue`。因此某欄摘要仍為 `KNOWN=A`，但其 evidence 已同時含 A、B 時，只要 A 有允許來源，仍會編譯成功。這適用於選用金額、付款日及除息日，不只是 generic cash／TOTAL 的語義區分。
  **修正：**編譯前核對所選欄位全部有效 evidence 的值集合與摘要一致；存在不同值時拒絕，要求上游重新彙總或明確保存排除理由。新增「摘要 KNOWN、同欄 evidence 衝突」測試。這不要求把 generic component conflict 與已明確分類的 TOTAL 強行混合。

其餘實讀結論：

- Yuanta parser 核正文 SHA、指定 HTTPS endpoint、查詢類型、完整表頭及單位；按實際除權息日期精確接 seed，未見 nearest-date／year-only 配對。
- 空值不變成零；重複不同值的列保留為獨立 claims。股票比例另標 contextual interpretation，沒有當成 literal 每千股表頭。
- adapter 明確 TOTAL 優先；TOTAL 已標 `CONFLICT` 時拒絕，不退回 generic amount。它不改寫原 event。
- ex 必須等於 seed 日期且不晚於 cutoff；付款可晚於 cutoff。資格採 caller 日曆中的前一 session CLOSE，付款採明示 CLOSE 假設，不要求首次 vintage 或個人銀行紀錄。
- `allowed_sources` **實際綁定的是 `(URL, SHA)`**；locator／source_id 只檢查存在，並保存於 refs，沒有逐 locator 的 allowlist 比對。若派工所稱「locator matched allowlist」意指逐列核准，現介面尚未提供；若只要求來源白名單加可追溯定位，則屬已實現的較窄契約。

不判定的事項：

- 34 次查詢、23 claims、16 精確事件，以及股票縮寫單位的獨立佐證：未讀來源或輸出，均未認證。
- caller 日曆是否完整、來源資格、TOTAL 與舊欄位的實際語義分類，仍由上游凍結／核對。
- 本次沒有完整事件准入、實股績效、付款實際入帳或來源覆蓋認證。

實際證據：只讀指定 parser、adapter、測試與相關 helper 程式；沒有網路、共享資料、帳戶、計算、測試執行或寫檔。Root 所述 10＋9 項 PASS 未由本次重跑。

Native runtime：requested＝ASTRA_MEDIUM／gpt-6-astra／medium；observed model、observed effort、runtime certification＝**UNKNOWN**。
