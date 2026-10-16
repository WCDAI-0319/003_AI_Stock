# CODEX_JOB_STATE — 唯一派工狀態

task_id: c1-buy-fill-rootcause-20261016
input_path: CENTRAL/CODEX_INPUT.md
input_blob_sha: cb60322acadcf23d1892a3bc3eab39214155bffb
dispatch_commit: d66821fcfdb6bb424998f7c3f34e261c93d1da0f
dispatch_base_main: eb8293b91c2600cb03f8367c354cd9accc9694be
status: RUNNING
native_codex_started: true
executor: 原 C_AIStock_1 Codex，唯一Writer／計算者；原對話Do job，不走Slack
report_path: RESULTS/c1-buy-fill-rootcause-20261016/REPORT.md
completion_sha: NONE
ci_result: NOT_RUN_FOR_TASK

使用者Go授權本輪「買單未成交根因＋機會成本」診斷階段，五個固定Preopen candidate，2017–2025與已曝光2026至10/12，優先復用35bps帳戶，檢查限價0.99/1.00/1.005/1.01影子觸價及後續5/10/20日收益、買力與場景交互。此輪只讀策略／引擎與舊帳戶，可新寫分析程式/報告，不正式重播新策略、不選winner、不改Champion/FREEZE、不派下一Job。原任務 c1-preopen-35bps-candidates-20261016 COMPLETE，成果8af323b2ff37cdb7b886579e7e427dd13f40703c／CI38881309260 PASS。發布不等於宿主受理。

實際受理：2026-10-16本對話Do，原Writer已開始同TASK；無helper，Jev跳過。
