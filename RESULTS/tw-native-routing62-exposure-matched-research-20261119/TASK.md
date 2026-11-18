# tw-native-routing62-exposure-matched-research-20261119｜6.2 原生路由先行與退出補位風險拆解

task_id: tw-native-routing62-exposure-matched-research-20261119
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 7b7854f4fa5807e08463c4f85ebcb98fb1dd1adb
predecessor_task_id: tw-routing-cash-execution-attribution-20261118
predecessor_state_blob_sha: 09115b6decab07e80c642f989ae8b71fb881b164
predecessor_task_blob_sha: 25399185a97f3ae874a9ddbcf7a4815061cbd4b5
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 489cfb26a588c4b7546b374c0d5f56f47c004a49
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL62_HIGH
requested_main_model: gpt-6.2-sol
requested_main_effort: high
observed_main_model: gpt-6.2-sol
observed_main_effort: high
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：先實裝並驗證 6.2 路由，再交 193／0050／R／清理退出殘留候選的同口徑完整帳與曝險配對，逐年驗收並說明取捨。
- **Roadmap 對應**：承接 193 進攻基準與高勝率臂的長線研究；11/18 已找到補位卡住的原因，本單拆清報酬改善有多少來自提高曝險、多少來自資金部署，檢驗可減回撤的版本。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 3f6e35e3dddb573b261750bd4980fbd2edc63606
completion_sha: 02f206b3e757391442ba33efc88f3547b8505f40
routing_deployment: L3_NATIVE_PASS
observed_research_model: gpt-6.2-sol
observed_research_effort: high
research_executed: true
ci: PASS_SOURCE_02f206b3e757391442ba33efc88f3547b8505f40
input_path: RESULTS/tw-native-routing62-exposure-matched-research-20261119/INPUT.md
task_path: RESULTS/tw-native-routing62-exposure-matched-research-20261119/TASK.md
report_path: RESULTS/tw-native-routing62-exposure-matched-research-20261119/REPORT.md

## 第一階段｜路由及開跑驗收

以[固定 INPUT](INPUT.md)第一階段為執行規格。保存路由 commit、實際入口與同 run 宿主證據，達成後再開始研究。

## 第二階段｜研究與結案

以[固定 INPUT](INPUT.md)第二階段為研究規格。保存帳戶／可重播報表、差距、負結果與真實來源 CI。結案再讀同 run 實際模型與 effort。

發布核對已確認[前案終態](../tw-routing-cash-execution-attribution-20261118/STATE.md)及 Writer 停止，並以本批可重跑的研究驗收對應當前 [Roadmap](../../CENTRAL/ROADMAP.md) 與 [Spec](../../CENTRAL/SPEC.md)。兩個必填欄位各一次且位於第一個二級標題前。原生宿主即時狀態未觀測，原 Writer 接球時須完成查核。

## 原執行緒受理
accepted_at_utc: 2026-11-18T16:20:25.803477+00:00
published_mapping_digest: 080bd27f2742f34fa579e0b53e9393fdb3c953594051dc7a0c09eb393de2a5c8
原thread ID已核，遠端前案完整且停止；未見本單在途 Python。主模型由本回合宿主指令標明為 gpt-6.2-sol，推理強度仍 UNKNOWN，研究先等同回合驗收。固定 INPUT 發布時的主模型請求為 6.2 high，現行全域 L3 映射仍是 6.1。

## 同回合路由驗收
路由來源 68b113a，正式 dispatch.py 由固定受理 INPUT 生成 scoped 唯讀 probe。宿主以 parent call ID、child root_turn_id、同一份 opaque 訊息 SHA-256 對上，從主／子各自 turn_context 核實 6.2 Sol high。原生完成及算例均通過；全域 L3 現可啟用。L4／L5 新 profile 僅靜態核對；L6 不呼叫。證據見 ROUTING_EVIDENCE.json。研究計算門檻在此通過。

## 研究與本機驗收
18 新帳、12 舊帳原身分核對、6 訓練前綴、599 測試及套件通過。比例式目標遇原 2% 門檻，完成平滑組及一組保留單檔目標、僅限總買力的診斷。011 近似配對後清理版 2.22 倍、原退出版 2.81 倍。主及唯一研究子 Agent 的同回合 host model/effort 已讀回，研究中的原始帳務由原 Writer 計算。路由 CI 44347726226 success，待成果精確 source CI。

## Acceptance and stop
completed_at_utc: 2026-11-18T16:48:16.590599+00:00
source_ci_run: 44350693082
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44350693082
source_ci_conclusion: success
source_ci_receipt_sha256: 313d7e1c47c145ef6ec90fd76eb9effe916cfcce9c9a4f5630f46e8719cd0f24

All deliverables verified on the exact source. 18 full new wallets, 12 immutable controls, 6 matching 011 prefixes and 599 tests. Original Writer and the sole research participant both have same-root-turn host runtime evidence for gpt-6.2-sol / high. L3 was deployed before research. L4/L5 6.2 efforts have static mapping evidence only. The original Writer is stopped. The closing commit records the exact source CI result only.
