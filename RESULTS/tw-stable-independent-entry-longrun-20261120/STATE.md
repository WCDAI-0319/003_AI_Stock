# tw-stable-independent-entry-longrun-20261120

穩定池的市場回穩買點與獨立替代

task_id: tw-stable-independent-entry-longrun-20261120
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 6015d250a9610afc744b17df1be802146a923406
predecessor_task_id: tw-stable-sector-pullback-20261120
predecessor_state_blob_sha: 77dfe8c2ed31b948232cca766e4f56e7c557690a
predecessor_task_blob_sha: a158763ef4006b3743e286ae5ce897dc59097e9a
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 4ba816e60ddad3e61afe53be882f85d8c1e387da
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

- **預計交付**：以當時可得資料裁定兩條有不同經濟成因的穩定池買點；有跨期費後效果者完成 011 連續帳，否則交無效、樣本不足或與舊法等價的量化證據。
- **Roadmap 對應**：003 Plan A 要求完整平倉費後勝率 75%、交易中位數與足夠樣本。前案產業名單歷史不足，且事後強產業回檔沒有優勢；轉向無須產業標籤的獨立機會，保留進攻基準 193 B0。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: f9cc52dd677ede0928542ae17528a74ae0f5a4e9
input_blob_sha: f9cc52dd677ede0928542ae17528a74ae0f5a4e9
research_executed: true
ci: PASS_SOURCE_93c19ad94b3cd99fbc40fc6f7c26be09a5e2f10c
input_path: RESULTS/tw-stable-independent-entry-longrun-20261120/INPUT.md
task_path: RESULTS/tw-stable-independent-entry-longrun-20261120/TASK.md
report_path: RESULTS/tw-stable-independent-entry-longrun-20261120/REPORT.md

## 發布與接手

原 C_AIStock_2 接至本案研究檢查點。Roadmap Alignment PASS，依據見[前案](../tw-stable-sector-pullback-20261120/TASK.md)。核對固定 INPUT、STATE、TASK 及原生回合，按既有程序受理。

## 原生受理

publication_sha: 3528434a0ba1cfb12d04c1f5bd99ceb821ff1f0d
accepted_at_utc: 2026-11-20T11:41:12.581757+00:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f8c1-cf5e-7840-b3f6-958026dde9ce
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: f21942802b06b5d7ea8805096d9a431251be2088b983975fcd5ff86d3bba20e1

## 交付及待來源 CI

兩條固定買點的費後診斷均未達連續 011 帳門檻。A 的後段同日配對 20 組全在同一天。B 的同等超跌對照後段 54 組、47 天，候選費後中位 −0.83%，尚未修復對照 +0.63%。原 C 與 193 B0 保留。

主 Writer 計算 A 及兩條比較。B 訊號由復用原 Sol 6.2 high 子 Agent 實作，同回合宿主執行與回執已核。

[研究報告](REPORT.md) · [A 稽核](A_AUDIT.json) · [B 稽核](B_AUDIT.json) · [原生分工](DELEGATION.json)

## 驗收與終態

completion_sha: 93c19ad94b3cd99fbc40fc6f7c26be09a5e2f10c
completed_at_taipei: 2026-11-20T19:52:51.242046+08:00
source_ci_run: 44730787228
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44730787228
source_ci_conclusion: success
source_ci_receipt_sha256: 75e3e5d37f38709a09bfe3058f40741ee7b404a3bae00825f33293f13dea079e
research_holdout_2026: SEALED
acceptance: PASS_TWO_FIXED_ENTRY_STUDIES_RETAIN_BASELINE

交付市場廣度回穩與個股獨立超跌修復的同日及同股比較。兩條固定規則均未觸發新的 011 連續帳。保留原 C 與 193 B0。原 Writer 停止本工單寫入。
