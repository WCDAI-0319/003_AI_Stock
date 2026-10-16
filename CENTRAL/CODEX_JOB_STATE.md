# CODEX_JOB_STATE — 目前唯一任務

task_id: cost-aware-agent-routing-20261016
input_path: CENTRAL/CODEX_INPUT.md
input_blob_sha: 5fa94252542f12a34135b907b7178a74b8a3a3f6
dispatch_commit: a0404e859a5224b74330d277e82126bba0dfc55c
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

使用者23:21授權：納入Token整體成本、每工作唯一等級、未來派工附主Agent建議；Planner拆工作後，無衝突可並行OR子等級不同於主Agent則外派，適任既有agent優先復用。六個常態對應為Luna High、6.1 Sol Low/Medium/High、Astra Medium/Extra High；這是003成本配置而非官方滑桿排名，Astra既有受限權限保持。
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
