# tw-high-winrate-architecture-parameter-study-20261117

task_id: tw-high-winrate-architecture-parameter-study-20261117
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 994ba1ac103427a79554843e3f8e89526cd92c99
predecessor_task_id: tw-193-longrun-robustness-alpha-20261117
predecessor_state_blob_sha: bc382e3d09f8f1c0893259540839f2b875d0b1a6
predecessor_task_blob_sha: 399638c1005cfc6858dd1f88dc9eebc8eba8f721
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 71196c05720f7c4c21ee755291b069a0c2804c0b
spec_reference_sha: fb7d55af984af054713cbe55ac188155c9770da9
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: gpt-6.1-sol
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：原193、193模組調參版及獨立高勝率決策核心的完整配對研究；完成美股／市場狀態／進退出／Williams參數面、觸發與交易增量、穩定區／必要交互及時間成本驗證，交淨勝率75%目標是否可達及代價，不以單點無效否定整類方法。
- **Roadmap 對應**：既定003雙策略及前夜美股／GIM／Williams方向。前案bfb18e1只完成E/X/EX三假說；前輪US僅一條件且0新增攔單、共用W僅10%、退出僅20日/-10%，未證193是天花板。使用者本輪明示派工003，要求每類方法深入fine tune，允許足以改變結構的設計；直接完成此研究增量。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: b2dc6c90017304d6a8b803841cb06e50fcdbea99
accepted_input_blob_sha: b2dc6c90017304d6a8b803841cb06e50fcdbea99
completion_sha: 246bbd4d1f790f27c3b6387839b9f9c96f2a4eb2
research_executed: true
ci: PASS_SOURCE_44005471685
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED

## 接球
原C2核本機／宿主在途與最新main後按固定INPUT受理，實質工作前同步RUNNING。本單範圍已授權，不逐小步驟問GO；發布尚不代表開算。中央紙上維護INPUT／STATE不變。

## 原生受理
accepted_at_utc: 2026-11-17T01:37:30.195523+00:00
同原thread、最新main a3d7e5e、固定INPUT已核，無同scope計算在途；沿C2唯一Writer。宿主提供模型gpt-6.1-sol，effort仍UNKNOWN。前單負結果只限制已測定義，不否定整個家族，更未證193是天花板。

## 訓練粗掃／細調可恢復checkpoint（未完成整包）
S1固定退出12、G6、US18、ATR3、峰值3、獨立核心A/B各9＝60粗掃；G/US各3單層細調；新核心Williams5名額×2門檻及3共用額度＝13配對，共79個完整訓練格點。相同交易/零作用不當有效新增資訊。586測試與package PASS（不是策略採用證明）。目前11候選/交互已在FROZEN_OUTER_REGISTRY固定，每組先驗新程式訓練前綴，再跑000/001/011全期；run_outer.py正執行，DATA/local本單outer.log／outer_progress.json為實際在途位置。outer尚未全算完，不COMPLETE。剩餘：外層33帳、跨期/成本/2×2、獨立核帳、最終REPORT/KPI/CI/停止讀回；不另等GO。

## 整包交付已齊，待最終source CI／停止讀回
79訓練格點(62條不同交易路徑)、11組凍結候選/交互×3成本共33全期新帳，11個機械前綴重現不算新策略；含6控制帳核39帳PASS。79訓練帳及96617先行loss決策核對PASS；固定20日38545批次、39帳時間與機會覆蓋、588測試及package PASS。所有預定階段已交REPORT，無75%高勝率臂、不採用新版本，不稱193天花板。原Writer仍做CI／Git收尾，尚未停止。

## 最終驗收與停止
completed_at_utc: 2026-11-17T02:51:02.026508+00:00
source_sha: 246bbd4d1f790f27c3b6387839b9f9c96f2a4eb2
source_ci: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44005471685
精確source CI success及tests/package步驟已讀回。79訓練格／62經濟路徑、11前綴核對、33新全期成本帳及39帳獨立驗證、588測試／package全部交付。G/US單層細調、新核心A/B及Williams、必要2×2、時間與成本、固定20日及來源限制已交；本單研究COMPLETE，不是75%／實股認證通過。C2全部計算已結束，真正停止研究寫入；不切紙上／LIVE、不發下一單，2026封存。此純敘事closure[skip ci]引用source CI，不宣稱closure另跑CI。
