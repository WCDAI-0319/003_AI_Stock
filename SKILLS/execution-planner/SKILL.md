---
name: execution-planner
description: Use for multi-step implementation, shared-result coordination or resuming an interrupted task from its existing progress.
---

# Execution Planner

1. 接手／發布／改派先讀[DISPATCH_CONTRACT](../../CENTRAL/DISPATCH_CONTRACT.md)。固定已接受INPUT身分，原Writer先同步一次RUNNING／初始TASK再實質工作；checkpoint留同TASK。完成範圍、停止點、可精確復用成果、新差異與必要來源先寫清。
2. 比較單線與可行拆法：共享資料是否重讀、寫入是否重疊、計算依賴、轉述／整合成本、預期牆鐘及token。估計與實測分列，未知記UNKNOWN。同批已定義工作一次選L級與主Agent的recommended_main_work_class，從同TASK runtime_plan／mapping digest解析配置；同級零碎工作合包，不逐grep／檔案重分類。只有工作性質／證據升降級或新任務新映射才重分類並記原因。治理必填priority／impact／理由，按規則影響分類；無語意整理L1、高影響邊界L3，不按副檔名。有適任既有agent先復用。共用資料／帳戶只由一位計算者產生。
3. 切成可驗收子任務，逐一指定角色、精確讀／寫範圍、依賴、交付、完成判準與責任。同範圍一位Writer；可並行與必須順序分清。在唯一TASK維持下表，不另建Plan／registry。

| 步驟／依賴 | 角色／agent | 精確輸入及讀寫範圍 | 交付／驗收 | 選路與拆工理由／估計成本 | 實際結果與採納 |
|---|---|---|---|---|---|
| 依本任務填寫 | 現有適任者或新建理由 | 指定檔／固定diff；共用輸入負責者 | 可查結果，不只是handle | 單線比較、model/effort/Skills、UNKNOWN可保留 | tool/agent_id、觀測／token、採納或拒絕理由 |

4. 可安全並行 OR 子工作所需解析配置不同於當前主Agent已接受請求快照，就用既有route／packet接原生spawn/followup；有依賴則順序派。標completed_dependencies／active_write_scopes，未ready／同scope衝突不並行，保存具體阻擋並重切；不自行加省費否決OR。復用前核閒置／保存／上下文、原映射身份與完整requested_configuration（profile/model/reasoning），不能更配就記限制並新spawn，不冒稱effective已認證。同級零碎工作批次最小背景一份packet／去重讀取。唯一映射下Jev通常UNIQUE_ROUTE skip，runtime可用不等於任務權限／已啟動。
5. 每次派工以主recommended_main_work_class／child work_class與原因為意圖，profile/model/effort保留為同指紋解析的請求快照，依親自處理的判斷選，不取child最高；這不切現行主模型。L6先按DISPATCH_CONTRACT提出具體建議等user同task/subtask/scope及當時解析配置同意；改映射不繼承授權，不能讓override／Jev解封。回傳後核packet身分、實際交付與問題，接受／修正／拒絕理由寫同TASK。accepted與completed、requested與observed model/effort分開；宿主未提供就UNKNOWN。根/helper token各自記未知或證據，範圍指令不是OS唯讀保證。宿主拒絕記BLOCKED_NATIVE，不拿合成程式當原生證據。
6. 接續原已接受runtime_plan／digest，保持原配置；新映射的新工作重解，舊TASK／receipt不重解。每階段保存同TASK checkpoint，跳過已完成項；失敗只重做必要差異。方法可在原範圍內調整，擴目標／讀寫範圍回使用者決策；換Writer先保存／停止並確認宿主受理。成果必要檢查及source CI後發布一次真實終態，純敘事closure依現行CI節流，不逐checkpoint push。

7. 遇 inspect reference 錯誤、requestId/payload 衝突、正式發布缺口或 Desktop unavailable，按 [情境分類與故障接續](../../CENTRAL/WORKSPACE_POLICY.md#情境分類與故障接續) 處理：保留原 error/request/payload，取得 own-scope 證據，完成可證的原範圍修復；缺口交既有 Jarvis 協調，列原因、已試方法、證據、精確缺口、最小解法。修復後重驗現行 authority/admission，再沿原 once/native receipt 路徑處理；資訊恢復不等於 send grant。accepted/already_running 只觀察、unknown/denied 不重送；terminal 任務僅驗收回報。沿同 TASK 留結果，不另建工單、supervisor 或 writer。

完成：必要交付／證據／採納理由齊全，或具體BLOCKED與可直接接續位置；不是技能文字存在就稱自動最佳化／自動派工已完成。沒有supervisor、lock／ACK或第二份進度帳。
