# governance-simplification-20261020

task_id: governance-simplification-20261020
status: RUNNING
writer_stopped: false
completion_sha: null
executor: 原C_AIStock_1；唯一正式Writer
codex_session: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
accepted_input_blob_sha: 4630a0bfee2f243b16e36d5158f4292a9239bb3f
accepted_publication_state_blob_sha: c6fb1817e7a7d4d6704c2403c007e84eaf1c0eb0
accepted_publication_commit: 1c5117630cc46f4753b0e4386d0b2ada9ad12df1
accepted_at: 2026-10-20T09:44:03.936248+00:00
native_receipt_turn_id: 01a158b0-eec1-7012-a996-5957a8d2899f
source_thread_id: 01a13cf7-54a7-73b0-9a44-1b02a12b601a
work_class: L3
fix_priority: 必修
governance_impact: boundary
fix_reason: 真實followup回執相容性與目前狀態／文件權責去重
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
mapping_digest: eac030bbc08dab928665c5dfc3d4a7e3d53d31fc3dc9adb07db993ecb60ccc82

## 接受範圍與來源優先序

保留已發布INPUT原bytes。2026-10-20本次新授權限定六項repo工作：單一runtime映射與每批配置；Jev合法選項skip／必要觸發；原OR外派；integrate_subtask宿主真實schema／Agent及完成事件；文件責任去重與真實STATE；必要驗證與可證成本。第三節修正優先於INPUT附錄；本次明確排除恢復服務／總管、Gateway、timer、Workboard、共用plugin、權限、安全設定、研究／策略／資料管線及模型分級政策修改。原GO及本次授權不是任意merge／部署權限。

新授權來源對話見source_thread_id；來源稱送交前已核原Writer idle／前turn完成，這只是來源證據。本回合另用官方read_thread核原Writer active、本turn inProgress且error=null；不能把送交當完成。沒有其他live helpers（collaboration.list_agents僅root）。repo乾淨、原HEAD／遠端相符；未覆寫INPUT或前案歷史。

### 原樣保留的授權對話證據

<transcript_evidence>
Jarvis 於 ChatGPT 訊息 Sentinel_fe59a2d2d9988191a9a935c79fa9ff83 說：「這包不改：主模型預設、L 級映射政策、L6 邊界、研究目標、選股策略、共用 Gateway／timer／Workboard。」並說：「003 這包目前仍在討論，尚未派出。」
使用者直接回覆該六項範圍訊息，Sentinel_dd6fb327fef08191aee8ea24eca12f56：「Agree. 現在就派嗎」
使用者先前對 Gateway 重啟批准後又說，Sentinel_5fcd71c8b838819194066b8dddf8125e：「等等」。重啟未送出。
</transcript_evidence>

## 一次規劃／checkpoint

| 步驟／依賴 | 角色／agent | 讀寫範圍 | 交付／驗收 | 配置與拆工 | 實際結果 |
|---|---|---|---|---|---|
| 1 接受／無 | 原Writer | INPUT唯讀；STATE／本TASK／runtime plan | 固定blob、RUNNING推送、真turn | L3；原請求SOL_HIGH；觀測UNKNOWN | 本機接受，待核遠端 |
| 2 文件責任定位／1 | 唯讀helper | 指定現行治理文件，禁止寫入 | 權責重複／缺口及行號 | L1；獨立並行OR不同配置；無適任live既有helper，需新spawn；packet最小背景 | 待執行 |
| 3 真實回執缺陷／1 | 原Writer | tools/dispatch.py、受影響tests | RED→GREEN；身份／重複／假完成防護 | L3邊界；無已證一般方法不足，不升L4／L5 | 待定位 |
| 4 文件整合／2、3 | 原Writer | AGENTS、README、contract、workspace、planner、當前導航、STATE、TASK、REPORT | 單一權責、連結、真實目前視圖；歷史保持 | L3整合；同範圍單Writer | 待執行 |
| 5 驗證／4 | 原Writer | 受影響測試／package／必要全測、既有CI | source精確SHA／CI、終態與停止 | 不跑研究、不新Jev API、usage缺數UNKNOWN | 待執行 |

已有效先復用：AI_RUNTIME_LEVELS及SKILL_ROUTING_POLICY已有唯一模型映射／非模型Skills；OR、L6、snapshot、unique-route skip及既有JEV_LIVE證據。只針對受影響行為驗證，研究／原資料與已完成回測不重跑。單線會與程式除錯重複佔用上下文；唯讀文件定位可獨立驗收並行，主Writer只整合一次。估計helper牆鐘120秒／tokens UNKNOWN；root及helper實際tokens／成本UNKNOWN，不宣稱省費。

規劃決定：直接沿既有main與本TASK執行，使用者已授權push；不額外建branch、worktree、Plan或第二進度帳，不固定第二審批。按repo Planner與本次六項授權執行，通用skill的額外儀式不擴張此範圍。
