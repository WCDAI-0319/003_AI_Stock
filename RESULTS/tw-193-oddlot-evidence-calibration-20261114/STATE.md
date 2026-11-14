# tw-193-oddlot-evidence-calibration-20261114

task_id: tw-193-oddlot-evidence-calibration-20261114
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: fd48bfc5a47c086cd0eb8bcc61cce48cd2b181d1
predecessor_task_id: tw-193-fill-gap-factor-attribution-20261114
predecessor_state_blob_sha: a77050a426b4f4c7019d843a4408823fbba39211
predecessor_task_blob_sha: c96343a3837b59a05d3544dfa28b66e2a78be49f
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 7e411c581f96893d7a92bcc1e14ef793ded6e2a4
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

- **預計交付**：對代表性零股訂單取得可核歷史市場證據，交按制度／股數／時段的成交模型校準與有限配對；來源不足時交實查證據、可支持界線及可執行替代。
- **Roadmap 對應**：現行193進攻策略驗證與落地的真實成本／成交容量；前案八配對確認零股假設使220.57降至4.38倍，本單直接處理該重大可信度缺口。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 3db51db46921dd84a94fb9b95450c9737c5d4eb7
accepted_input_blob_sha: 3db51db46921dd84a94fb9b95450c9737c5d4eb7
completion_sha: 22b42b8b93cbbc3a4d74aac643942b390d395669
research_executed: true
ci: PASS_SOURCE_43617064452
native_handoff_status: ORIGINAL_THREAD_ADMITTED

## 接球
原C2核宿主與固定INPUT後受理；發布不代表啟動。

## 原 C2 受理

本回合的 CODEX_THREAD_ID 與 CODEX_SESSION_ID 均為原 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746`；前案 TASK／STATE 完成並停止，無同研究 Python 在途，固定 INPUT blob 已核。原 Writer 單線受理；實際模型與 effort UNKNOWN，2026 封存。

## 研究與本機驗證

事先固定六日24筆，取得 TWSE／TPEx 12份同日同時段原始零股資料、逐筆對上24筆並記hash；24標的均有市場成交，隊列與反事實成交未知。發現前案10bps執行時鐘漏掉滑價後交點：3437買與6426賣驗明，原受影響數字不再視為有效比較；獨立研究修正重跑001／111分別95.16／3.49倍，皆非實盤預測。兩帳逐票限價、費稅、NAV、資金、容量及完整持倉驗證；570 repo測試、三項相關測試與package PASS，來源 CI #119 通過。2026封存，正式帳本／排程／策略未變。

## 正式結案

來源提交 `22b42b8b93cbbc3a4d74aac643942b390d395669`；[來源 CI #119](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43617064452) PASS。原 Writer 完成並停止；其餘舊 10bps 帳受時鐘缺陷影響，尚未重算，不得視為有效比較。真實零股排隊與實股映射仍 UNKNOWN；正式帳本、排程與策略未改。
