# tw-stable-slots-and-entry-longrun-20261120｜穩定池持倉名額與較早進場

task_id: tw-stable-slots-and-entry-longrun-20261120
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 736f8371a29f096646132312c1c869ea6ea3099f
predecessor_task_id: tw-stable-limit-fill-attribution-20261119
predecessor_state_blob_sha: 0f326081ebd161a15901f9b345e3f1138758a790
predecessor_task_blob_sha: 219fe45585ddff6687a6bcccf93bc26d6c41e7ad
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

- **預計交付**：量化名額占用對現金與錯失機會的實際影響，並交固定 011 下名額處理、較早進場訊號及二者交互的完整費後帳，給出可採用的穩定池候選或有數據的淘汰結論。
- **Roadmap 對應**：承接 Plan A 的獨立穩定池。前案在後段出現滿額 352→646 日、平均曝險 27.53%→15.51%，且提高限價無助勝率。本單直接驗名額及選股品質各能改善多少，再決定是否已有可供配權的第二條曲線。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 3c3e6367d8d949364a0cafe8c581c6494edb3df0
research_executed: true
ci: PASS_SOURCE_1070cdae746f96ba922e6dc1b86e788c7c9fce45
input_path: RESULTS/tw-stable-slots-and-entry-longrun-20261120/INPUT.md
task_path: RESULTS/tw-stable-slots-and-entry-longrun-20261120/TASK.md
report_path: RESULTS/tw-stable-slots-and-entry-longrun-20261120/REPORT.md

## 接手

已發布，等待原指派執行緒的實際受理回執。

## 原生受理

publication_sha: 25c1ca427c013afb16f585798dda5d105a0b491a
accepted_at_utc: 2026-11-19T21:56:01.346162+00:00
accepted_at_taipei: 2026-11-20T05:56:01.346162+08:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f5ce-775f-7dc2-a547-10712311cd64
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: 38faac50fcefb4ff6c20282d4142a671380a9b75d1cd415cd88af73f9997406e

## 已交付待來源 CI

計算與獨立核帳完成，已核對原價／加一檔 352／646 日、1,224 日共同前綴及 2017–25 全帳。S 的非合成權益清理全期 2 筆成交，後段 +20.56%；ES 後段 +39.94%、費後勝率 21.90%。

| 子工作 | 執行與驗收 |
| --- | --- |
| 原價／加一檔名額歸因 | 復用原 agent，宿主同一回合確認 Sol 6.2 high。逐筆持倉、原排序、孤立 011 價路及供重用的占位機會已驗。 |
| 固定早訊實作 | 另開隔離子工作，宿主確認 Sol 6.2 high。聚焦 8 項通過。實際呼叫文字額外帶路由欄位，準備封包完整比對與宿主證據分列。 |
| 2×2 連續帳與決策 | 原 C_AIStock_2 開發段／全帳分開執行。原 C、B0、0050 檔案身分凍結，研究裁定保留 B0。 |

[研究報告](REPORT.md) · [分工證據](DELEGATION.json) · [原價和加一檔歸因](SLOT_AUDIT.json) · [完整帳戶稽核](ACCOUNT_AUDIT.json)

## 驗收與終態

completion_sha: 1070cdae746f96ba922e6dc1b86e788c7c9fce45
completed_at_taipei: 2026-11-20T06:18:53.665644+08:00
source_ci_run: 44627042081
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44627042081
source_ci_conclusion: success
source_ci_receipt_sha256: df8d8a8cb049011d0808159478f371d6a89b4a90f34d1528fb6e1f81bbcfa960
research_holdout_2026: SEALED
acceptance: PASS_STUDY_RETAIN_B0_NO_STABLE_SLEEVE_SELECTED

名額歸因、原價與加一檔核對、C/S/E/ES 完整費後帳及現金與等曝險對照已交付。清理餘股略增後段報酬和曝險，但全期報酬下降，後段勝率與回撤轉差。較早訊號沒有通過穩定池驗收。原 Writer 停止本工單寫入。
