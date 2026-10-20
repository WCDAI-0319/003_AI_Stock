# C1 狀態切換後退出／再進場時序歸因

task_id: c1-state-transition-attribution-20261020
status: RUNNING
writer_stopped: false
completion_sha: null
executor: 原C_AIStock_1；唯一正式Writer
codex_session: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
accepted_input_blob_sha: bb66dee9e3c5e942239877486a44890b22c81aaf
accepted_publication_state_blob_sha: 3518a31bc33be0ad0a1ef0977555b126e0d477d9
accepted_publication_commit: e949e73244895f62e2e57c123ce36f8b644b5d22
accepted_at: 2026-10-20T15:00:26.026501+00:00
native_receipt_turn_id: 01a159d2-30fd-75b3-a382-3099cccac73a
source_thread_id: 01a15929-5ed3-7922-8b14-10428d133acb
source_reference: project-pairs:00000007
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
mapping_digest: eac030bbc08dab928665c5dfc3d4a7e3d53d31fc3dc9adb07db993ecb60ccc82

## 接受／固定範圍

固定e949e732讀單，兩blob及原Writer已核。原worktree乾淨、ae0d026為該提交祖先且僅兩控制檔差異；正常ff-only至固定提交。傳入READY為傳遞狀態，正式發布兩檔均PUBLISHED_NOT_ADMITTED，未把送達視為執行。本turn由官方read_thread核inProgress/error=null；接受後同步原STATE／初始TASK，無READY/RUNNING鎖、ACK、preflight或新治理流程。

只使用2017–2025原分類／已保存帳戶與委託證據，新增去重與機制歸因；不改策略／規則／門檻，不跑Controller、Planner、simulation、account replay或新特徵。不重算已有coverage/市場／ticket/KPI／H2／X結果，不讀2026、不擴raw。INPUT與舊研究原bytes保持，Champion/FREEZE不變。Gateway／Workboard／治理工具修整／權限／模型映射均不做；不另建／fork Writer。

## 復用與本次差異

已讀固定面板、X_local、H2 REPORT：面板已保存分類／相鄰轉移但沒有收益與交易時序；X_local有持股×日缺席／defer與SELL→BUY診斷，承認重複SELL可共用同BUY；H2有恢復需求funnel但未配對事前狀態切換至執行延遲。它們未完整回答此新鏈，原數字及負結果直接引用。

接著核原TASK／來源manifest與保存trace schema，於讀取新事件結果前固定DECLARATION：事件鍵、狀態語意、觀察期間、重疊／右設限／UNKNOWN分母與價格標記窗口。只將既有歷史state矩陣與原ledger事件作一次共享join，不以帳戶表現或收益挑事件。不補跑缺失trace；可識別／描述關聯／UNKNOWN分開。至多一項支持的單機制後續建議，負結果可完成。

## 執行表／checkpoint

| 階段／依賴 | 角色 | 範圍／交付 | 驗收／配置／實際 |
|---|---|---|---|
| 讀單／無 | 原Writer | 固定INPUT／STATE／原工作目錄 | L3接受；遠端待核 |
| 已有證據／讀單 | 原Writer | 指定state/X/H2 TASK／REPORT／manifest及保存trace schema | 先復用、列缺口，不整樹重讀 |
| 定義與一次join／證據 | 原Writer唯一計算者 | 新CODE/tools/tests、此RESULTS與ignored DATA/local | 固定去重／PIT／分母、無新帳戶或策略收益 |
| 獨立核對／保存產物 | 可安全獨立的原生唯讀helper（適任者先復用） | 指定新diff／合成案例／保存事件摘要 | 同批L3，不以成本否決OR；不得重算共同資料 |
| 交付／核對 | 原Writer | REPORT／明細／必要測試／source CI／一致終態 | 完成後停止，不啟下一增量 |

本批主L3原請求保持；L4/L5/L6不啟用。Jev只有單一合法配置略過，API0。已有治理inventory helper上下文不適任本研究核對，待真獨立工作成熟再決定復用／新建；不為分工重讀大量資料。estimated／observed wall/token/cost尚UNKNOWN；不誇稱節省。
