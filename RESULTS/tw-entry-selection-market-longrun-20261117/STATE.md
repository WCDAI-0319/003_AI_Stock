# tw-entry-selection-market-longrun-20261117

task_id: tw-entry-selection-market-longrun-20261117
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 00625ea6b17beb31b087e97d8183b924340f39f7
predecessor_task_id: tw-high-winrate-architecture-parameter-study-20261117
predecessor_state_blob_sha: 3c9778c92789b00c0c208739b010b926750ae2f3
predecessor_task_blob_sha: 6e542f0d614c1a89f466564905ac45e6c9c1f761
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: gpt-6.1-sol
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：可重現的事前選股×進場×市場狀態交叉研究、獨立高勝率完整候選帳戶及必要退出／US／Williams交互；交75%淨持倉勝率目標的達成與代價、跨期成本前緣及未達標的具體邊界。
- **Roadmap 對應**：003既定193進攻基準＋高勝率臂；前案79格／62路徑未找到75%，COREB風控改善但仍弱於0050。11/13兩案只完成窄特徵／單點過濾，不能直接重派；本單承接既有數據，將可用事前特徵及漏失機會落成完整策略，直接完成現行選股與交易品質研究。

publication_status: PUBLISHED_AND_ADMITTED
status: RUNNING
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
writer: C_AIStock_2
writer_stopped: false
input_blob_sha: c4eb3a861daf3bb43665b94c4b9ef6ebca918f66
accepted_input_blob_sha: c4eb3a861daf3bb43665b94c4b9ef6ebca918f66
completion_sha: null
research_executed: true
ci: PENDING_SOURCE_VALIDATION
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED


## 接手與真實狀態
原C_AIStock_2沿原thread核宿主／本機在途與最新main，受理前固定INPUT blob；長計算前先保存並推送RUNNING、接受時間與實際配置證據。前案TASK／STATE已完成且writer_stopped:true；本發布尚無原生受理或研究執行證據。本環境無原thread喚起工具，不另開重複Writer。長線包依固定INPUT階段連續推進，完整成果／驗收／停止後才結案。
input_path: RESULTS/tw-entry-selection-market-longrun-20261117/INPUT.md
task_path: RESULTS/tw-entry-selection-market-longrun-20261117/TASK.md
report_path: RESULTS/tw-entry-selection-market-longrun-20261117/REPORT.md

## 原生受理
accepted_at_utc: 2026-11-17T08:32:07.599206+00:00
同原thread、main41955c1、固定INPUT及前案停止已核，無同scope計算在途。唯一Writer/面板計算者沿C2；宿主提供gpt-6.1-sol，effort未提供仍UNKNOWN。先推接受再算；不重跑79格，不開2026。
