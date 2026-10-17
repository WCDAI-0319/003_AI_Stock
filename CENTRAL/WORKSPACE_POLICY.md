# 工作與協作規則

## 範圍與保存

本工作副本僅屬 WCDAI-0319/003_AI_Stock，所有新檔留在 AI選股/research_output。002_TW_Stock、TW_Stock/DATA、Initial_Files 及其子目錄遞迴唯讀；只推送 003。

運算輸出、快取、日誌、本機路徑、暫存及金鑰設定使用被 Git 忽略的 DATA/local 或程序環境。可發布的研究報告／交付物放 RESULTS；不覆寫既有帳戶。既有計算來源、FREEZE、歷史報告與明細保持原檔身分，新策略使用新工作副本／版本。

研究结論、淘汰理由與限制寫在其原報告，RESULTS/RESEARCH_INDEX 只導航；不另建 knowledge registry。HISTORY 保留既有冷封存，不再為每輪複製報告。Git 管文件／程式修訂；只有 Git 無法恢復的唯一資料才需實體備份。分類或過期標記不等於刪除授權。

## 執行與派工

外部GPT僅在前案實際交付並停止後，依剛讀取blob SHA條件發布新的INPUT／初始STATE；發布後INPUT固定，新增需求留對話至決策點，不覆寫執行中回執。PUBLISHED_NOT_ADMITTED／native=false不證明沒有執行者。原Codex接手先把已接受INPUT身分／RUNNING及初始TASK一次push，再實質修改；失敗如實記本機受理／遠端未同步。固定流程、停止證據與本機guard邊界以DISPATCH_CONTRACT為單一規範；主Agent角色不擴大外部GPT權限。

依 DISPATCH_CONTRACT 沿用已發布任務的 task_id／TASK；新工作尚無記錄時才準備一份。主Agent負責協調、整合與必要驗證；每次派工記主Agent建議及各子工作唯一class/profile，實際觀測分開。同範圍一位Writer；Planner依DISPATCH_CONTRACT的「可安全並行 OR 子工作所需解析配置異於主Agent已接受請求快照」外派，有依賴則順序，適任既有agent優先；不以未量化省費判斷覆蓋此OR條件。

共用資料與回測由指定執行者處理一次；其他人讀成果／明細。已完成且输入／設定相同的工作直接復用。更換執行者先保存進度並停止原修改者，收到宿主受理再記錄新執行者；訊息送達不等於執行或完成。

每完成階段更新同一 TASK 的成果、檢查、卡點與下一步；優先上下文壓縮持續執行。既有授權內的測試、排錯、接續自行完成，僅真正需使用者決策、無法繼續或完成時回報。

單線已授權研究與治理工作預設直接提交／push main；僅有實際修改衝突或獨立重構需求才考慮 branch／PR。Git 可恢復的文件不另做實體備份。研究成果進 main 與 MODEL Champion 定版分開，沿用既有版本／FREEZE／RESULTS；不另建保護鏈。ChatGPT GitHub Plugin 的寫入前詢問屬帳戶設定，本政策未更動該設定，Codex 的獨立 Git 認證仍分開使用。

## Routing 與檢查

規範意圖引用L級，模型唯一映射／使用權限由AI_RUNTIME_LEVELS.json管；每批用同TASK映射指紋與接受快照，kind只從SKILL_ROUTING_POLICY.json選Skills；治理按規則影響分類，fix_priority與模型難度分列。L1～L5依現行映射授權自動，L6仍需具體問題／已試不足／預期交付／可得成本的Codex建議及使用者對本task/subtask/scope與當時解析配置明示同意；換映射不繼承授權；Jev／override／其他舊同意不解封，Max／Pro維持受限。Skills與runtime可用性都不擴任務權限。

一般診斷／程式只驗受影響行為；治理文件做一次權責、連結及修改範圍一致性檢查。研究成果或 Champion 定版再核來源身分、PIT、資金帳務與 KPI；已完成且適用的驗證直接复用，不為文書重跑研究或全面 audit。只有實際影響交付的問題才修，reviewer 並非每張任務的必要條件。保留現有輕量 CI，不加 Job／dispatch 狀態／ACK、preflight、Terminal 或反覆審批門檻。

Jev 真實 smoke test 最多一次；若實際發現程式缺陷，最小修補、針對性回歸後才重測。缺金鑰或服務權限記 CREDENTIALS_UNAVAILABLE／具體原因，不能冒稱 live PASS，也不購買方案；其餘已授權工作繼續，採確定性 routing。

API key 優先讀程序環境；未提供時，僅實際 Jev 呼叫可按 DATA/local/jev.json 唯讀讀已授權的既有 .env，值只留當次 Adapter 私有記憶體並用認證 header。不改全域環境，不進程式、文件、TASK、CI secrets 或日誌；設定只存路徑，普通 dispatch 不讀憑證檔。新輸出避免原始行情／完整帳戶外傳；Jev 僅接收任務摘要及允許選項。

Actions沿既有workflow驗證成果source SHA；指定純派工／狀態／報告／導航文件由精確paths-ignore略過，程式／模型／來源／帳戶證據／依賴與混合變更仍驗證，純文件closure可標[skip ci]並引用source CI，不冒稱closure自身CI PASS。


## 情境分類與故障接續

使用目前可驗證的情境列判斷待做動作；每列記 id、scope.project/paths、allowedActions、actors、guards、evidence、rollback、escalation，沿用同 TASK，不另建 registry。分類僅為 PREAUTHORIZED（現有授權內低風險唯讀）、PREAUTHORIZED_WITH_GUARDS（原範圍可回復修復，須滿足逐項 guard）、RESERVED_USER_DECISION（超出 scope、權限、憑證／安全設定或服務重啟）。分類與 Skills 不新增 TASK、publisher 或宿主權限；缺情境證據只停止該動作並交接，其他獨立已授權工作繼續。

| id／scope／actor | actions／class | guards／evidence | rollback／escalation |
|---|---|---|---|
| inspect-reference；003／本 task 原 receipt；原已認證 Project Agent | 修正唯一錯誤 reference 後唯讀 status 一次；PREAUTHORIZED_WITH_GUARDS | 同 Agent/project、目前 invocation 有效；唯一可證原 request/thread 與原 receipt，不修改 payload 或跨 Agent/project | 保存原 reference／查詢結果；非唯一則不修正，交既有 Jarvis／必要時使用者 |
| receipt-conflict；003／本 task 原 receipt；原已認證 Project Agent | 唯讀比對 requestId/payload、保存衝突；PREAUTHORIZED | 原 receipt 與本次輸入均可在 own scope 讀取；保留原值與判定證據 | 原 receipt 不變；交 Project Agent 診斷及既有 Jarvis 協調，不覆寫或換 ID 繞過 |
| formal-publication；003／CENTRAL/CODEX_INPUT.md、CENTRAL/CODEX_JOB_STATE.md、RESULTS/<task>/TASK.md；Project Agent 診斷、既有 publisher 寫入 | 未發布診斷 PREAUTHORIZED；原已授權發布修復 PREAUTHORIZED_WITH_GUARDS | writer 已停止及現行 DISPATCH_CONTRACT 成立；記錄 before blob／缺檔／未受理證據；publisher 原 scope/grant 仍有效，修復後重驗 authority/admission | 未寫入維持原狀；已發布沿既有契約保存真實回執；缺 publisher 權限交既有 Jarvis／使用者 |
| desktop-bridge；003／本 task 原 receipt 與固定已授權 host endpoints；原 Agent 診斷、既有宿主維護者修復 | 端點與 receipt 唯讀診斷 PREAUTHORIZED；憑證／存取設定／Gateway restart RESERVED_USER_DECISION | Desktop unavailable 與 actor denial 分別留證；僅用真實 actor、原 bridge；修復後先驗原 receipt status | 保留故障與修復回執；需 restart 或授權變更先列理由交使用者，不以新 actor/client 繞過 |

Project Agent 負責診斷與原範圍修復；交接列原因、已試方法、可查證據、精確缺口及最小解法。既有 Jarvis 暫代協調，超出權限的決策交使用者；不新增 supervisor、writer 或進度帳。原 task 已 COMPLETE／terminal 時只做驗收回報，不借舊授權接續研究；accepted/already_running 只觀察，unknown 或拒絕不重送。僅可證先前未受理且目前原授權有效時，沿既有 once/native receipt 路徑處理。

同 task／logical step／cause 的嘗試保留原 ledger，首次加 retry 共三次；request、session、model 或 plan 改名不歸零。reset 須由既有上層以原因已排除或可驗證的新方法背書並保留歷史；權限／資料／斷線缺口不藉模型升級解決，reset 不解封 unknown、terminal 或被拒絕的工作。
