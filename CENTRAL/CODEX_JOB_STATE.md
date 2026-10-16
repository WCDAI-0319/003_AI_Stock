# CODEX_JOB_STATE — 目前唯一任務

task_id: cost-aware-agent-routing-20261016
input_path: CENTRAL/CODEX_INPUT.md
input_blob_sha: 862264fa54544cc1f2364c9745fc0d1cae86a1e9
dispatch_commit: de59369977d003283ee70540662763c1104d9f6f
dispatch_base_main: 1a0afe996411643425417c315bff6bd02c6bf0e2
status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
executor: 原 C_AIStock_1 Codex；唯一正式Writer
recommended_main_profile: SOL_HIGH
recommended_main_model: gpt-6.1-sol
recommended_main_effort: high
recommendation_reason: 必修治理，涉及模型自動權限/外派邊界/接手狀態相容性；L1/L2子項可拆，不將主Agent建議當觀測
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
task_path: RESULTS/cost-aware-agent-routing-20261016/TASK.md（受理後建立）
report_path: RESULTS/cost-aware-agent-routing-20261016/REPORT.md（受理後建立）
completion_sha: NONE
ci_result: NOT_RUN_FOR_TASK

使用者23:40明確確認本Job尚未啟動，23:43明示要求補入治理分級，授權開工前將最終適配與原成本/Planner要求合併至同task；不是僅憑STATE未受理推斷可覆寫。此次發布後固定，原Codex尚無受理證據。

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

本次同task開工前合併治理對應：fix_priority=必修/順手修/暫不修與work_class分開；無語意格式L1、局部已定案L2、高影響權限/INPUT/狀態/外派相容L3、深入故障L4、未定架構L5、最高難度L6封印。每工作包唯一profile，依影響不依副檔名；本輪主Agent建議修正SOL_HIGH/high，與observed UNKNOWN分開。原Writer尚無接手證據，後續讀定本版再先push RUNNING。
