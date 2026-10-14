# 精簡派工規範

## 準備

主 Agent 在 RESULTS/<task-id>/TASK.md 記下：目的與完成標準、讀寫範圍、可复用輸入／成果、主要執行者、模型／推理及 Skills、可並行範圍、交付與必要檢查、進度與接續位置。一次研究可有多位不同責任者，無需為每位 Agent 複製計畫。

tools/dispatch.py 選路並可建立這份 TASK；它不啟動 Agent、不發外部訊息、不代表宿主受理。主 Agent 使用當前宿主提供的 Agent 派工工具，收到受理後更新執行者與狀態；完成需檢查實際交付物。

## 執行

1. 先讀研究索引及任務指定證據，沿用已完成結論；只計算新差異。
2. 模型 routing 設研究／程式的最低等級，明示 profile 保持固定，單一選項跳過 Jev。其他情況 Jev 只能建議允许選項；更高的受限模型等待使用者決策。
3. 同一修改範圍一位主要修改者；獨立唯讀審查可並行，共用數據／回測計算指定唯一負責人。
4. 如工作可自行完成，不為分工新增 Agent。已有適任 Agent 優先復用；跨層轉述與重复執行沒有交付價值。
5. 階段成果與接續更新同一 TASK。需要換人時停止舊修改者，再確認新工作受理。
6. 交付以實際程式／報告／檢查為準；工具列出的模型是「請求設定」，實際執行模型須記宿主可觀測證據，未知就記未知。

## 接線與界線

AI_RUNTIME_LEVELS.json 管模型；SKILL_ROUTING_POLICY.json 管 Skills 與 Jev；WORKSPACE_POLICY 管寫入／保護範圍。派工不產生額外 Job 授權、gpt-dispatch、RUNNING 鎖、ACK 或 supervisor。

```powershell
python tools/dispatch.py --kind research
python tools/dispatch.py --kind validate --deep --reason '交割帳務與盤前時序需深入核對'
python tools/dispatch.py --kind research --jev
```

建立任務時另給 --task-id、--objective、--deliverable、--agent、--write-scope，必要時用 --input 指向既有成果。工具拒絕覆寫既有 TASK；接續直接更新原 TASK，避免重新派工。

Jev 呼叫依 [官方 API](https://docs.typesafe.ai/api)、[Choice](https://docs.typesafe.ai/primitives/choice) 與 [Models](https://docs.typesafe.ai/models)；僅讀 TYPESAFE_API_KEY／JEV_API_KEY 程序環境，單次最長 15 秒、不自動重試。所有配置的這兩種 key 值都在 HTTP body、route 輸出與 TASK 持久化前排除。未配置或服務失敗照原 routing 繼續，TASK 保留简短原因，不能聲稱已通過真實服務驗證。
