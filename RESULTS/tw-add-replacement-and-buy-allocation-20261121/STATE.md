# tw-add-replacement-and-buy-allocation-20261121

003 高投報版整體換股和買力分配

task_id: tw-add-replacement-and-buy-allocation-20261121
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: d7ceb60336421251721d6c8bd5c15808740e4068
predecessor_task_id: tw-b0-return-verification-and-improvement-20261121
predecessor_state_blob_sha: 6d4e4bdfa1e6123eb53880150b2c0ed2e9c53f38
predecessor_task_blob_sha: 9e9da86b02b3dc0858eece2a08c251abfa0f8783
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

- 預計交付：一張工單完成 ADD 與新舊股換股、賣出順序及分配方式的交叉連續回測；優先核對足以翻轉年勝負的零股。按 9/9 優先、複利次之，交一個勝出候選或保留原 ADD 的裁定。
- Roadmap 對應：003 Plan B 高投報研究，以 2017–2025 逐年勝 0050 優先、費後複利次之，保留 75% CAGR 的研究差距。ADD 是唯一已選高投報候選，在 001 與 011 皆為 9/9。本單判斷全帳換股／買力分配能否在相同成交情境提高策略表現。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 6c8261c8986456482a463c33604c6dd734036e24
input_blob_sha: 6c8261c8986456482a463c33604c6dd734036e24
accepted_at: 2026-11-21T22:34:49+08:00
publication_sha: 79bb38066653513bdfdf029faff7d42c86e4e3d7
native_root_turn_id: 01a1fe87-3b68-76a3-a752-62d5c22de1fe
host_runtime_record_sha256: 86209f19945da97342cdf279ef1f22d779767e9893f4180890780fa04750b57a
research_executed: true
ci: PASS_SOURCE_36c582b22c2cc58c4f3f36585dc741619cf36841
input_path: RESULTS/tw-add-replacement-and-buy-allocation-20261121/INPUT.md
task_path: RESULTS/tw-add-replacement-and-buy-allocation-20261121/TASK.md
report_path: RESULTS/tw-add-replacement-and-buy-allocation-20261121/REPORT.md

## 發布與接手

Roadmap Alignment PASS。原 [結案工單](../tw-b0-return-verification-and-improvement-20261121/TASK.md) 已停止，已核對原生結束回執。原 C_AIStock_2 核對固定 INPUT／STATE／TASK 後受理。本單為獨立研究，中央紙上維護指標維持原用途。

## 成果來源候驗收

research_result: RETAIN_ADD_AFTER_REPLACEMENT_ALLOCATION_AND_ODD_RANGE_STRESS
development_accounts: 14
full_same_profile_variant_accounts: 9
additional_odd_limit_only_stress_accounts: 1
add_111_exact_reproduction: true
holdout_2026: SEALED
runtime_plan_digest: 35bd5c3c6ed51d7e23da202de320bd0dce83d43b7f0f52698dbd61e645da12da
runtime_mapping_digest: b7a1cc8cde264b4561bfe50376d88fbdd94c374f29b895a75f5e61a31aa13f3e

## 驗收與終態

completion_sha: 36c582b22c2cc58c4f3f36585dc741619cf36841
completed_at_taipei: 2026-11-21T23:00:31.469810+08:00
source_ci_run: 44916457895
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44916457895
source_ci_conclusion: success
source_ci_receipt_sha256: 834c01abf6795b92f5f094b99e720c104eedabe908095da14c6fae5e707ba876
research_holdout_2026: SEALED
acceptance: PASS_REPLAY_AND_VERIFIED_ODD_RANGE_RETAIN_ADD

原 ADD 在 001、011 均為 9/9；換股不增加全期複利，比例配置掉到 7/9。2023 官方零股範圍敏感度仍為 9/9，保留 ADD 高投報研究候選。原 Writer 停止本工單寫入。
