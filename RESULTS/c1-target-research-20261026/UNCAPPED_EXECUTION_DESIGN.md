# B：全額複利執行研究設計（數值計算前）

使用者已選B：同一160倍選股／配置規則，100萬元起始、獲利全數再投入，不加本金上限、不提款。原抽象帳戶保留，新執行假設另身份，不替換FREEZE／Champion。

先驗最多兩個獨立執行情境，各配對同成本同執行0050，不組合或掃門檻：

1. **FULL_RECORDED_TAPE_ENVELOPE**：同股票同日所有BUY/SELL、整零票共用一份原記錄volume。依原模擬事件時間及原票次序分配；整股票保留1000股倍數，零股取整股數。首次價格／資金合格時可部分成交，餘量當日終止，不重送、不自動補票、不結轉。全天量在事後用作極寬鬆成交一致性包絡；不是開盤已知量、實際可用時段量、真實參與率或報酬上下界。沒有任填1%/5%/10%參與率。
2. **UNSUPPORTED_ODDLOT_NO_FILL**：原普通OHLC不能認證獨立零股市場成交，因此另測全部零股票不成交的明示敏感度。原整零拆票及15票預算保持，未成零股票仍占原票數與預留，不把省下額度再分配。這不是斷言實際零股必定不成，也不是報酬下界。

保持原35bps、盤前一次決策、原固定目標／控制器／planner、T+2、無槓桿／放空。執行情境只影響首次合格成交之實際quantity與後續狀態，當日盤前原requested quantity、limit、reserved cash不變；不讀當日volume來選股、改掛價或改原票數。部分成交需要同時保存requested/filled/remainder/status，實際現金、交割及歸因只用filled quantity。

公司行動仍保留原合成return-unit，明示不能認證實股；先找既存真實權益／支付日資料，不能由pre/reference唯一推回現金、股份或支付日。兩個執行敏感度只回答原抽象績效對成交假設的依賴，不冒充公司行動已修正或實盤績效。若要修正權益，使用另版帳本、具體來源／日期，不猜付款或強制即時再投資。

原始2017–2026資料／10/12截止及已曝光分類保持。新假設固定後，先做歷史新執行帳戶及核帳，凍結實作後至多一次處理相同情境的2026連續尾段；不能根據曝光2026的輸贏改場景、優先序、費用或選股規則。新身份允許因執行不同而從2017建立新帳戶；禁止任何已完成舊身份重播。

實作：新工作模組只在原frozen engine的獨立namespace替換execute_batch，原simulate與plan/ticket/settlement函式保持原bytes／code binding。clone/patched executor每個插入位置須exact-count及可逆比對。PARTIAL等終態需在原兩層事件循環都跳過；部分成交量只在成功入帳後消耗共用量，不因資金未成消耗量。原拍賣資金快照不放寬，預留不重複花。不同假設各新完整指紋／STARTED guard／耐久payload／完整ledgers與獨立核帳。

測試先RED/GREEN：部分賣出＋T+2、BOARD/ODD共量／BUY/SELL共量、lot rounding、零量／未知量、資金失敗不耗量、PARTIAL不在同日再次成、未成零股票仍計票／留預留、盤前目標與當日量獨立、原namespace不污染、原無量約束情境在合成fixture精確等價。核帳另版支援requested與filled不同，不改原validator。

原兩個helper僅讀code／設計與檢查，不讀共享raw/cache/wallet，不雙寫或跑經濟計算。root原L3為唯一寫入／計算者；無新行情、付費、憑證、CI、未來持續取數、券商或LIVE。

## 方法審閱後、真實計算前固定

BUY先以完整已送出requested quantity判原拍賣資格及book.can_buy，再裁filled quantity；資金不合格不耗量、不終止，不能因縮量升格可成交。requested以map_tickets後實際票為準。零股禁止成交的票仍參與原拍賣預算資格計算（未成的預算效果），僅成交迴圈跳過；PARTIAL／VOLUME_EXHAUSTED在拍賣及成交兩迴圈均終止。保留原INVALID_BAR／STALE_ACTION／STALE_MARK／LOCKED_LIMIT，不覆蓋原原因。未使用預留不跨日永久凍結。

每個新情境自身歷史先計算及核帳、保存來源／數值／真實控制器端點，再以同一情境的端點續接186個2026日；禁止使用原基準庫存／現金初始化新情境。最多4個新全期科學身份（兩情境×策略／0050），各內含自己的歷史段及尾段，不將中間歷史checkpoint重複算成另一個帳戶。真實數值尚未開始。
