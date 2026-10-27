**發現 1 項會破壞股份守恆的阻塞問題。** 其餘所列限制屬基礎模組的明示責任邊界，未據此判成完整引擎缺陷。

- **P1：公司行動 ID 與買入 claim 共用字串鍵，可能互相覆寫。**
  [_stock_claim 第 147–153 行](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/real_share_book_20261027.py:147)直接寫入 `self._stock[key]`，沒有檢查既存鍵。公司配股使用原始 `event_id`（159），買入使用 `'trade:' + trade_id`（249），但防重集合 `_processed` 與 `_trade_ids` 相互獨立。
  因此，尚待交付的公司行動若名為 `trade:b1`，合法買入 `b1` 就會覆寫其股份；反向操作也成立。現金應付仍保留，卻遺失股份資產，且沒有拋錯。若舊 claim 有零碎股，還可能留下與新 claim 不一致的 `_fraction`。
  **修正：**用不同型別的鍵，例如 `('action', event_id)`／`('trade', trade_id)`，並在任何資產變動之前檢查 claim 鍵唯一性。新增兩種先後順序的合成測試，確認拒絕時所有狀態不變，或命名空間分離後兩筆均保存。

其他實讀判斷：

- 現金股利應收與交易結算分開；未付款股利不進 buying power，付款是應收轉現金，不另增 NAV（129–137、197–213、256–264）。
- 配股增額與分割替換使用不同操作；待交付及零碎股未自動成為可賣庫存。分割遇到既存 pending／fraction 會先拒絕，屬合理的未支援情境（155–175）。
- T+2 按綁定日曆檢查，後續已成交應付保留於買力計算；未成交委託預留由 caller 負責，文件已明說，不能將其缺席判為本 primitive 的漏洞（197–229）。
- 時鐘不可倒退、公司行動須在精確 effective clock 套用，資格資料須早於該時點；**資格數量真實性仍是 caller 輸入責任**，本次不要求來源引擎驗證。
- `price_basis` 能拒絕明確標為 adjusted 的輸入，但不能查證傳入數值確實未還原。這是介面約定，不是原始價格認證。
- 付款、交付、可交易釋放由 `advance()` 觸發；即使指定時點等於當前時點，也需要 caller 呼叫它。應在接入契約保留這個順序。
- 在已讀一般輸入驗證路徑中，未發現另一項明確的失敗後部分變動問題；這不涵蓋外部直接修改內部字典或任意物件型別。

實際證據：只讀指定程式與合成測試；未執行測試、計算、網路或共享資料讀取，未寫檔。現有測試未涵蓋上述跨命名空間碰撞；本次不聲明 PASS。

Native runtime：requested＝ASTRA_MEDIUM／gpt-6-astra／medium；observed model、observed effort、runtime certification＝**UNKNOWN**。
