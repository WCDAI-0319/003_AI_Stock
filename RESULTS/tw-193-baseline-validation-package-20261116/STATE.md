# tw-193-baseline-validation-package-20261116

task_id: tw-193-baseline-validation-package-20261116
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 2bed53749347f0e0c463eb2df55cd4cd3a8a8b2e
predecessor_task_id: tw-193-oddlot-market-fill-integration-20261115
predecessor_state_blob_sha: 60af0b205110ac48e87e404408af60342962de33
predecessor_task_blob_sha: 5432e41a88813ef03e1fec2dc30c7cd07b00c291
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 29108a396d4183345980bc65070f156a8ea11330
spec_reference_sha: 734546f238e30a19c8a3ee8f28ce442df8546e2a
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：一次完成舊003／193基準的整包驗證與可信度裁決，交唯一研究規格、有效績效對照、重大缺口及可接雙策略研究的範圍，避免逐小項反覆結案。
- **Roadmap 對應**：現行193進攻策略驗證與落地；使用者11/16指定先一包驗證，再延續003研究Plan A勝率75%與Plan B CAGR>75%及風控配置。本單先交基準驗收，不把未驗績效當達標。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 684cfc8cc138e91141d8a94a8426d05992cf673f
accepted_input_blob_sha: 684cfc8cc138e91141d8a94a8426d05992cf673f
completion_sha: 3b91e15633852b14be9488496f61cce6d8d4fe11
research_executed: true
ci: PASS_SOURCE_43801674606
native_handoff_status: ORIGINAL_THREAD_ADMITTED

## 接球
前案完成並停止；原C2核宿主與INPUT後真受理，本單尚未開算。

## 原 Writer 受理

本回合核原 thread、前案停止、本機無研究在途及固定 INPUT blob，原 C2 單線受理；observed model／effort UNKNOWN。整包驗證與後續設計，不啟動未授權因子掃描。

## 整包裁決與本機核驗

總裁決RESTRICTED_PROXY_ONLY。A研究身份PASS／嚴格全天15檔FAIL（3日16檔）；B選定9模型帳hash、費稅、日曆／訊號、價格與NAV內部驗證PASS，舊滑價缺陷帳FAIL；C真實PIT／權益／隊列UNKNOWN且未過認證；D模型內比較可用、實盤外推FAIL。349與原12零股原件hash核符，原405/5961覆蓋重核；合成權益252事件、35筆>=5%、最高42.55%。零新增帳戶，復用同成本0050，後續A/B設計已連Roadmap。570 repo、5個adapter測試及package PASS；來源CI #121通過。

## 正式結案

來源提交 `3b91e15633852b14be9488496f61cce6d8d4fe11`；[來源CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43801674606)由GitHub API按head_sha核實completed／success。總裁決僅受限代理，並非全項PASS；Plan A/B只交設計。原Writer完成並停止，未新增帳戶，2026封存及正式紙上帳／排程不動。
