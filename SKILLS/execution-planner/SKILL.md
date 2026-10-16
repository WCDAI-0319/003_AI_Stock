---
name: execution-planner
description: Use for multi-step implementation, shared-result coordination or resuming an interrupted task from its existing progress.
---

# Execution Planner

1. 接手／發布／改派先讀[DISPATCH_CONTRACT](../../CENTRAL/DISPATCH_CONTRACT.md)。固定已接受INPUT身分，原Writer先同步一次RUNNING／初始TASK再實質工作；checkpoint留同TASK。完成範圍、停止點、可精確復用成果、新差異與必要來源先寫清。
2. 比較單線與可行拆法：共享資料是否重讀、寫入是否重疊、計算依賴、轉述／整合成本、預期牆鐘及token。估計與實測分列，未知記UNKNOWN。判定沒有獨立淨效益就單線；有適任既有agent先復用。共用資料／帳戶只由一位計算者產生。
3. 切成可驗收子任務，逐一指定角色、精確讀／寫範圍、依賴、交付、完成判準與責任。同範圍一位Writer；可並行與必須順序分清。在唯一TASK維持下表，不另建Plan／registry。

| 步驟／依賴 | 角色／agent | 精確輸入及讀寫範圍 | 交付／驗收 | 選路與拆工理由／估計成本 | 實際結果與採納 |
|---|---|---|---|---|---|
| 依本任務填寫 | 現有適任者或新建理由 | 指定檔／固定diff；共用輸入負責者 | 可查結果，不只是handle | 單線比較、model/effort/Skills、UNKNOWN可保留 | tool/agent_id、觀測／token、採納或拒絕理由 |

4. 用既有route／subtask packet承接模型、effort、Skills及範圍，再由主Agent真呼叫原生spawn/followup。不要先寫死所有profile又假稱Jev在選；只有真實多eligible需求才按policy建議，固定／唯一路由可略過。runtime允許不等於任務授權／已啟動。
5. 回傳後核packet身分、實際交付與問題，接受／修正／拒絕理由寫同TASK。accepted與completed、requested與observed model/effort分開；宿主未提供就UNKNOWN。根/helper token各自記未知或證據，範圍指令不是OS唯讀保證。宿主拒絕記BLOCKED_NATIVE，不拿合成程式當原生證據。
6. 每階段保存同TASK checkpoint，跳過已完成項；失敗只重做必要差異。方法可在原範圍內調整，擴目標／讀寫範圍回使用者決策；換Writer先保存／停止並確認宿主受理。成果必要檢查及source CI後發布一次真實終態，純敘事closure依現行CI節流，不逐checkpoint push。

完成：必要交付／證據／採納理由齊全，或具體BLOCKED與可直接接續位置；不是技能文字存在就稱自動最佳化／自動派工已完成。沒有supervisor、lock／ACK或第二份進度帳。
