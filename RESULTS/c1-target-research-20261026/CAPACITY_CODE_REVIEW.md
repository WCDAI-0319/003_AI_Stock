**發現兩項可修正問題；單位與當期資本換算方向正確。** 未讀取任何實際帳本或來源資料，以下不代表已觀測到數值失配。

1. **零成交量的正需求漏計超出全日成交量。**
   [診斷程式:60](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/tools/capacity160_saved_diagnostics_20261027.py:60)對`volume=0、quantity>0`回傳`ratio=None`，但`:221–222`以`ratio>1`統計超量；`:232–235`的方向統計也排除零量。結果會有正shortfall，卻不計入`above_full_tape`。應直接用「volume已知且scaled_quantity > volume」判斷超量；比例仍可留空，避免輸出Infinity。現有零量測試未覆蓋彙總計數。

2. **日期／代碼連接的唯一性與orders索引缺少守衛。**
   [診斷程式:112](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/003_AI_Stock/tools/capacity160_saved_diagnostics_20261027.py:112)直接建立date/code字典；`:188`、`:208`也直接覆蓋同鍵holdings／事件。`:120`只驗證fills的code/index，SUBMITTED orders卻也參與容量計算。應在連接前拒絕重複日期／代碼、重複持倉鍵及事件鍵，並對orders執行相同索引一致性檢查；否則重複或錯位來源可能被靜默覆蓋。**目前僅是防漏缺口，未確認實際輸入存在這些問題。**

另有兩個報告界線：

- `outer_shortfall_quantity_sum`使用預設忽略缺值的sum；全為UNKNOWN時會顯示0。應標為「已知成交量部分的shortfall合計」，或全未知時留空，避免被解讀為沒有缺口。
- panel雜湊與MI_INDEX原始欄位一致性有檢查，但panel manifest並未明確比對帳本fingerprint所引用的原輸入身份。需由既有證據補足這條連接，不能只因兩邊各自有雜湊就宣稱同一來源。

**可支持的部分**

- 不除以累積action factor；以`notional/nominal price`檢查價格等價股數需求。
- BUY＋SELL、BOARD＋odd lot按同code/date加總，共用一份全日成交量。
- 固定資本使用`quantity × current capital / prior completed-day NAV`，不是初始資本回測。
- 保留代碼字串讀取，避免0050前導零遺失。
- action exposure從前一日保存持倉計算並對照每日事件計數；未將參考價格比率冒充真實股權。
- 輸出明確限制為條件比例診斷，沒有宣稱1m／5m／10m可實際成交。

僅讀指定三檔及行號；未讀raw/cache/ledger、計算、執行測試、寫入、Git、Slack或建立agent。

`native_work_started=true`；`observed_model=UNKNOWN`、`observed_effort=UNKNOWN`、`runtime_configuration_certification=UNKNOWN`。
