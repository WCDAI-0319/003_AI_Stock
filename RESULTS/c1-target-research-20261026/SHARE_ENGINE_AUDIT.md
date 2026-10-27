**判定：現有引擎明確是合成報酬單位模型，不能直接改名為實股模型；本次未找到足以推翻其已聲明模型語義的公司行動錯誤。** 下列是接入實股帳本時必須處理的具體差異，不是對舊績效的重新認證。

| 程式證據 | 判定與必要處理 |
|---|---|
| [engine_activation.py:322](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/c1_execution_activation_20261014/engine_activation.py:322) 至 329：`qty*=factor; marks/=factor`，並取消事件日訂單 | 這是明示的合成中和機制，沒有辨識現金配息、配股、分割或認購。**新實股分支必須取代這段，不能保留它再加股利／配股，否則重複計入權益。** 整數委託不會把這種庫存變成真實股數；持倉輸出亦明示 `research_return_units`、未認證權益（365–368）。 |
| [engine_activation.py:275](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/c1_execution_activation_20261014/engine_activation.py:275)、337–341 | 成交使用 `panel` 的 OHLC，估值使用其 close；本檔沒有自行調整這些價格。**原始／還原價格是否正確分流無法由指定檔案證明**：panel 由上游 `Experiment.data()` 提供。新介面需明確綁定未還原成交／估值價格、量的單位，以及獨立的訊號價格來源，不能只相信欄名。 |
| [engine_activation.py:46](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/c1_execution_activation_20261014/engine_activation.py:46)、84–96 | `economic_cash` 包括未交割交易應收減應付；`net` 買力採未來結算餘額。這是已聲明的客戶日淨額研究假設，並非到款證明。**不能把股利應收直接塞入同一 pending pool**，否則可能提前支持新買單。股利 NAV 資產與可動用現金必須分開。 |
| [engine_activation.py:285](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/c1_execution_activation_20261014/engine_activation.py:285) 至 312 | 訊號用 `targets[t-1]`；controller 接收帳戶 prior NAV；planner 接收 qty、marks、economic cash，另有 confirmed buying power。實股 adapter 必須分開傳遞「估值資產、可賣庫存、可承諾資金」，不能將應收排除 NAV，也不能為了讓 planner 看見 NAV 而把應收偽裝成 cash。 |
| [continuation_engine_20261027.py:45](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/continuation_engine_20261027.py:45) 至 51、85–95 | 延續只還原舊模型 qty／marks／bank／交易 pending，沒有公司行動資格、應收、待交付或可交易狀態。**舊合成終點不能當實股起始快照**；新模型須保存完整自有狀態與事件處理進度。 |
| [uncapped_execution_20261027.py:116](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/uncapped_execution_20261027.py:116) 至 123 | 成交敏感度保留原 simulate 與 SettlementBook。因此成交量限制／零股不成交分支仍是合成庫存模型，不能認為它們已修正公司行動。 |

最小新 adapter 應具有以下界面與狀態：

1. **權益事件簿**：以明確事件 ID、代碼、資格／交易日期及原文版本綁定；以資格時點的自有實際持股建立權益，保存已處理 ID，防止重複入帳。衝突與缺少必要條款時停止該事件轉換，不猜日期或比例。
2. **分開的資產狀態**：真實持股、可賣數量、待交付股份、已交付但不可交易股份、現金股利應收、交易結算應收應付、銀行模型現金。分割與增額配股使用不同型別；零碎股及認購另有明示規則。
3. **明示的時間順序**：資格判定、權益建立、付款、交付、可交易釋放各有時點；付款日不自動代表當日盤前可用。可採公開時程與保守研究假設，**不必新增個人銀行紀錄作研究前提**，但不得宣稱實際入帳已驗證。
4. **NAV 與交易能力分離**：NAV 包含按明示政策估值的應收及待交付權益；付款／交付只作資產類別轉移，不再創造一次收益。買力只由明示可用資金規則決定，賣量只由可交易庫存決定。
5. **原訊號、自有回饋**：保留原先 t−1 訊號及選股輸入，controller／planner 使用新帳戶自己的 NAV、庫存與資金狀態。現有 controller 確實接收 prior NAV，故不能承諾更換帳務後訂單仍與舊帳相同。[runner 交接](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/target_research_20261026.py:162)
6. **新身份與完整快照**：加入單位／價格來源、權益資料版本、估值與資金時鐘、完整狀態的身份綁定；另存結果，不能沿用舊 case／payload 身份。既有 case 欄位未包含這些新假設。[case 定義](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/CODE/target_research_20261026.py:23)

目前阻塞是必要條款、日期角色、衝突修正鏈及股份可交易時序不足。[指定報告](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/RESULTS/c1-target-research-20261026/RIGHTS_COLLECTION_REPORT.md)也明確稱資料未齊、尚未重算實股績效。報告中的覆蓋數、測試 PASS、來源雜湊及未修改帳戶等聲明，**本次沒有獨立驗證**。固定種子也不能保證覆蓋新帳戶改變持倉後遇到的全部事件。

實際證據：只讀指定五檔；未執行程式、測試或計算，未讀 raw／cache／帳戶／其他輸出，未連網或寫檔。

Native runtime：requested＝ASTRA_MEDIUM／gpt-6-astra／medium；observed model、observed effort、runtime certification＝**UNKNOWN**。
