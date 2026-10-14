---
name: execution-planner
description: Use for multi-step implementation, shared-result coordination or resuming an interrupted task from its existing progress.
---

# Execution Planner

1. 讀原 TASK，列已完成成果與剩餘新差異；同一 TASK 保存計畫、進度、檢查與交接。
2. 拆成有實際交付的步驟，標共用資料／回測唯一負責人與同範圍主要修改者。
3. 可獨立且有並行價值時按 DISPATCH_CONTRACT 使用既有適任 Agent；程序／模型由 routing 文件選。
4. 執行完階段先保存成果、檢查與下一步。接續跳過已完成步驟，換人先停原修改者。

完成：任務交付與必要檢查已核實，或真實卡點有可直接接續紀錄。沒有 RUNNING 鎖／ACK 或第二份 ledger。
