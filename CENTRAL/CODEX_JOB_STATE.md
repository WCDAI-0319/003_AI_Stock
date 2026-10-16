# CODEX_JOB_STATE — 唯一派工狀態

task_id: governance-routing-handoff-20261016
input_path: CENTRAL/CODEX_INPUT.md
input_blob_sha: 46b45c3f29cbfb854b6b78b43b257f7f3209b8b9
dispatch_commit: 191f719dddbc52d9faa3e00a9ce9671b201feff5
dispatch_base_main: 7eba4cb4ad3cbb6a788163af8b762d4986c546f0
status: RUNNING
native_codex_started: true
executor: 原 C_AIStock_1 Codex；唯一正式Writer
task_path: RESULTS/governance-routing-handoff-20261016/TASK.md
report_path: RESULTS/governance-routing-handoff-20261016/REPORT.md
completion_sha: NONE
ci_result: NOT_RUN_FOR_TASK

使用者23:00明確確認尚未派給原Codex，授權開工前合併治理與Planner兩段至同一task；不是依STATE未受理推斷可覆寫。合併後INPUT固定。

使用者22:50授權治理落實：受理後正式修改/計算前更新並push一次RUNNING；已發布INPUT固定、狀態未受理不代表沒在跑、禁止執行中追改INPUT/STATE；外派AI routing與模型請求/宿主啟動/回收/觀測分清並做一次有價值原生唯讀審查；釐清Jev runtime advisory與研究Candidate用途，正常eligible需求才最多一次API，不為展示重呼叫。詳INPUT，既有CI節流沿用，無新策略研究/回測/候選變更/Champion/FREEZE變更。
發布入口兩檔完成後即固定，後續不原地追加；PUBLISHED_NOT_ADMITTED/native=false只為發布時紀錄，不是可覆寫或無執行者證明。發布時尚無原Codex回執；最新實際受理以本檔下方accepted欄位及原TASK為準，不走Slack。

合併的Planner範圍：既有成果復用、依賴/步驟切割、單線vs外派成本評估、子任務角色/精確輸入與讀寫/交付驗收、模型/Skills選路承接原生派工、回收核對與整合，寫入既有execution-planner技能/必要工具；同一TASK小表留證，不建自動排程平台、不新增研究。

分工：原Writer統整/修改，最多1位宿主原生唯讀helper核指定治理diff；共用輸入不重讀面板、不重算研究。Jev按需，模型/effort請求與實際證據分開，UNKNOWN/BLOCKED如實交付；不引入鎖/ACK/新授權鏈。做到治理成果/必要檢查/main發布/source CI/能力矩陣後停止供Read。

## 前案已完成且停止（與本任務受理分開）
c1-buy-fill-wallet-20261016 COMPLETE／原Writer停止。
source_sha: 47cc8614f00b7893a645819b3b18cb9570941b4c
source_ci: 38915049036 PASS
task_path: RESULTS/c1-buy-fill-wallet-20261016/TASK.md
report_path: RESULTS/c1-buy-fill-wallet-20261016/REPORT.md
原受理/執行/完成回執保留原TASK及dispatch_base_main下舊STATE；20新wallet/12基準復用、F1五套歷史皆差於F0且仍8/9，2026只診斷、Champion不變。本次不覆寫舊研究成果，不將治理派工冒充其執行回執。

## 最新實際受理
accepted_input_blob_sha: 46b45c3f29cbfb854b6b78b43b257f7f3209b8b9
accepted_at: 2026-10-16T23:02:41.057237+08:00
accepted_via: 原Codex對話Do／原Writer
checkpoint: 接手回執先推送；尚未進行實質修改／研究計算。
