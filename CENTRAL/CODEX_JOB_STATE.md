# CODEX_JOB_STATE — 目前唯一任務

task_id: cost-aware-agent-routing-20261016
input_path: CENTRAL/CODEX_INPUT.md
input_blob_sha: 9bf518f277755828a8ffb8b600dc1c1221f3bfbf
dispatch_commit: 9f942f04a287b8904c4dc2d12a7860449b1fd865
dispatch_base_main: 1a0afe996411643425417c315bff6bd02c6bf0e2
status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
executor: 原 C_AIStock_1 Codex；唯一正式Writer
recommended_main_profile: SOL_MEDIUM
recommended_main_model: gpt-6.1-sol
recommended_main_effort: medium
recommendation_reason: 一般routing/schema/治理實作；高風險獨立子項另分級，現行主Agent不熱切
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
task_path: RESULTS/cost-aware-agent-routing-20261016/TASK.md（受理後建立）
report_path: RESULTS/cost-aware-agent-routing-20261016/REPORT.md（受理後建立）
completion_sha: NONE
ci_result: NOT_RUN_FOR_TASK

使用者23:40明確確認本Job尚未啟動，授權開工前將最終適配與原成本/Planner要求合併至同task；不是僅憑STATE未受理推斷可覆寫。此次發布後固定，原Codex尚無受理證據。

使用者23:21授權：納入Token整體成本、每工作唯一等級、未來派工附主Agent建議；Planner拆工作後，無衝突可並行OR子等級不同於主Agent則外派，適任既有agent優先復用。使用者23:36最終定稿為5自動＋1封印：L1 Luna High、L2 6.1 Sol Medium、L3 6.1 Sol High、L4 6.1 Sol Extra High、L5 Astra Medium自動選用；L6 Astra Extra High必須Codex提出具體建議、user明確同意該scope後才啟用。Sol Low取消常態路由；舊receipt語意保持，Max/Pro不擴權。Astra Medium自動權限由本次明示指示承接，不能誤沿用舊Astra一律受限條文。
主/子建議與實際觀測分開，批次同級小工作/最小packet降低重讀與整合成本；不同等級有依賴則順序外派、不破壞單Writer/唯一計算者。不為比較重跑研究或做六模型live benchmark；唯一映射下Jev通常UNIQUE_ROUTE skip，無需展示呼叫。詳INPUT，本次發布後固定，不原地追改。
原Writer負責規範/工具/必要測試與報告，預計1、最多2位獨立唯讀helper；本輪不修改策略/舊研究/Candidate/Champion/FREEZE/002。先push受理，再工作；成果一次CI、敘事skip、billing阻擋如實記。發布不等於原Codex受理，需原對話Do job。

## 前案已完成／停止
task_id: governance-routing-handoff-20261016
status: COMPLETE
writer_stopped: true
completion_sha: 0bb3b670adaa2eed924e5e8e556716559444fef9
ci_run_id: 38922814709
ci_result: PASS
task_path: RESULTS/governance-routing-handoff-20261016/TASK.md
report_path: RESULTS/governance-routing-handoff-20261016/REPORT.md
已核TASK停止與STATE一致；前案接手96a365e先push、唯一原生唯讀helper實際回收2項P2並修復、137本機tests/package及source CI PASS。舊TASK／native evidence原位保留；本新派工不撤銷其結果，也不以請求profile當宿主遙測。
