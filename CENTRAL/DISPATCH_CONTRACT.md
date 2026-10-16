# 精簡派工規範

## 準備

先讀 README → CURRENT_STATUS → 固定 CODEX_INPUT／CODEX_JOB_STATE → 該 task_id 的唯一 TASK。外部 GPT 僅發布 CENTRAL/CODEX_INPUT.md 正文與 CODEX_JOB_STATE.md 初始指標；Codex 接手後維護實際回執及正式成果。INPUT 的發布狀態是當時紀錄，目前是否接手看 JOB_STATE 的實際證據。

Codex 主 Agent 在 RESULTS/<task-id>/TASK.md 記下：目的與完成標準、讀寫範圍、可复用輸入／成果、主要執行者、模型／推理及 Skills、可並行範圍、交付與必要檢查、進度與接續位置。已發布或正在執行的 task_id 直接沿用，不另用工具重建或重新派工。

tools/dispatch.py 由 Codex 選路並可為尚無 TASK 的新工作準備記錄；外部 GPT 不用它修改 RESULTS。工具不啟動 Agent、不發外部訊息、不代表宿主受理。只有需要新派工時才由主 Agent 使用宿主工具；本對話直接 GO 是同一執行者接續的證據，無需重送。完成需核實交付物，JOB_STATE 只保存摘要／指標，詳細進度與驗證留同一 TASK。

## 執行

1. 先讀研究索引及任務指定證據，沿用已完成結論；只計算新差異。
2. 模型 routing 設研究／程式的最低等級。既有policy啟用且有多個合法選項時，材料介面／帳務變更（metadata或修改＋領域摘要）或明示選路不確定會按需自動呼叫Jev一次；普通read/status或task kind本身不觸發。明示profile、單一選項跳過；--jev仍為明示需求。可用--material-interface-change／--uncertain-runtime-choice傳結構化情境。Jev只建議eligible、不決定Agent數或權限，失敗不重試並保留確定性設定；更高受限模型等待使用者決策。
3. 同一修改範圍一位主要修改者；確有價值的獨立唯讀審查可並行，但不是每張任務必備。共用數據／回測指定唯一計算者。
4. 如工作可自行完成，不為分工新增 Agent。已有適任 Agent 優先復用；跨層轉述與重复執行沒有交付價值。
5. 階段成果與接續更新同一 TASK。需要換人時停止舊修改者，再確認新工作受理。
6. 交付以實際程式／報告／檢查為準；工具列出的模型是「請求設定」，實際執行模型須記宿主可觀測證據，未知就記未知。

## 接線與界線

AI_RUNTIME_LEVELS.json 管模型；SKILL_ROUTING_POLICY.json 管 Skills 與 Jev；WORKSPACE_POLICY 管寫入／保護範圍。派工不產生額外 Job 授權、gpt-dispatch、RUNNING 鎖、ACK 或 supervisor。

CODEX_INPUT／JOB_STATE 是固定入口與最少回執，沒有排程 watcher、自動喚醒或宿主權限授予功能。宿主返回 TASK_AUTHORITY_REQUIRED、not_sent 或未觀測 native turn 時，記真實邊界，不以補 Repo 檔案宣稱宿主已修復；不要因未知結果重送。INPUT 修改不得冒充實際執行回執。

```powershell
python tools/dispatch.py --kind research
python tools/dispatch.py --kind validate --deep --reason '交割帳務與盤前時序需深入核對'
python tools/dispatch.py --kind research --jev
```

建立任務時另給 --task-id、--objective、--deliverable、--agent、--write-scope，必要時用 --input 指向既有成果。工具拒絕覆寫既有 TASK；接續直接更新原 TASK，避免重新派工。

Jev 呼叫依 [官方 API](https://docs.typesafe.ai/api)、[Choice](https://docs.typesafe.ai/primitives/choice) 與 [Models](https://docs.typesafe.ai/models)。環境任一 TYPESAFE_API_KEY／JEV_API_KEY 優先；否則由 gitignored DATA/local/jev.json 的 credentials_file 指定已授權 .env，僅在實際 Choice 呼叫時唯讀載入兩個允許名稱到 Adapter 私有記憶體。不寫 key、不修改全域環境；普通 dispatch、固定 profile 或唯一選項不讀該檔。

單次 timeout 15 秒、不自動重試。所有已載入 key 在 HTTP body、route 輸出與 TASK 持久化前排除。缺設定／key、缺檔、無權限與格式無效分別回報 CREDENTIALS_UNAVAILABLE、CREDENTIALS_FILE_MISSING、CREDENTIALS_PERMISSION_DENIED、CREDENTIALS_CONFIG_INVALID／CREDENTIALS_FILE_INVALID，保留原因並照原 routing 繼續。CI 沒有本機設定時維持 fallback，不要求 CI secrets。實測 SUCCESS 才能報 live PASS。
