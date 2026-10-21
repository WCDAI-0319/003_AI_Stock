# 歷史缺價估值與拒單核對

task_id: c1-stale-valuation-audit-20261021
status: RUNNING
writer_stopped: false
completion_sha: null
executor: original C_AIStock_1 / sole Writer and shared reader
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
native_receipt_turn_id: 01a15c63-221e-7340-8221-11c1f550f0ee
accepted_input_blob_sha: 13b08cb9dc3ef3825893149466f1967abde3bc7b
accepted_publication_state_blob_sha: 3eb53a4a3fa576872c6e74eb11f2fa837d4a6f91
accepted_publication_commit: 624722e9db9e85923a8a462dad56c02f6a4f2e90
accepted_at: 2026-10-21T02:58:23.873455+00:00
work_class: L3
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_model: UNKNOWN
observed_effort: UNKNOWN
mapping_digest: eac030bbc08dab928665c5dfc3d4a7e3d53d31fc3dc9adb07db993ecb60ccc82
plan_digest: 9e16e6d1b294419541cd66eb7201095572225aad442852a4df0b65699f048226

## 接受／界線

本次Do job核遠端新發布624722e，僅INPUT/STATE/CURRENT_STATUS差異，原工作目錄乾淨並ff-only；宿主read_thread確認原C_AIStock_1及本turn inProgress。先唯讀讀遠端後才接手，未把舊BLOCKED當成新工單。前案TASK blob26ba169與原STATE d3c011da及停止證據已核；前案4a31033／221tests／CI待補不變，無新原Writer衝突。沿DISPATCH_CONTRACT已交付並停止語意；publication-check不支援BLOCKED適配缺口不改、不宣稱PASS。

上一輪僅對話的兩日核對直接復用，當時未改檔／查外部panel；新發布本包已明示允許保存TASK/REPORT/精簡證據及讀既存來源panel。只補七固定歷史帳戶全期摘要、逐股恢復序列、現成日曆/panel及讀碼核對，不重做回測或既有收益研究。舊來源／帳戶／FREEZE／舊TASK與CI／固定INPUT不改；不抓新價、不補價、不重建cache、不看新2026、不調參、不模擬／重播，不新增正式程式或可重用功能。純文件skip ci，不啟動或查重試Actions，不通知Slack。

## 單一相依工作表

| 步驟／依賴 | 角色 | 範圍／交付 | 配置／驗收 |
|---|---|---|---|
| 接受／none | root原Writer | 固定INPUT/STATE、同TASK一次同步 | L3，原身分、去重、前案停止證據 |
| 定位及讀取／接受 | root唯一資料讀者 | 七ledger identity、既存historical panel及calendar metadata、holdings/orders/daily與必要trace | 原path/hash；缺資料不補建；上一輪兩日發現復用 |
| 摘要及逐股鏈／來源 | root | 本TASK/REPORT與精簡CSV，臨時腳本/日誌ignored DATA/local | 逐股→日級carry、恢復與拒單時點、>20/50%、最長/期末；不改原KPI |
| 保存核對及發布／證據 | root | 來源hash、日期/status/金額一致性；normal push skip ci、終態停止 | 既有221測試復用；零新CI、simulation/replay；外部驗收不代簽 |

本包L3一次解析，Jev唯一配置略過、API0；runtime/token/cost未知只記UNKNOWN。流程相依且同級，未出現可獨立驗收且不重讀共享資料的子工作，不另派helper或固定第二審批。估計與實際成本皆UNKNOWN。無新治理／lock／ACK或registry。完成或真實缺口皆保存同TASK。
