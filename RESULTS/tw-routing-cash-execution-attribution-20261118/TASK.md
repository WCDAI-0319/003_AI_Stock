# tw-routing-cash-execution-attribution-20261118｜AI Routing、資金閒置與成交改善

task_id: tw-routing-cash-execution-attribution-20261118
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 2ef8331b274e48b6a1b00b1eaaee2e340c73bfd8
predecessor_task_id: tw-entry-selection-market-longrun-20261117
predecessor_state_blob_sha: c685b3e9d718c125ecacd4dea2deec88466a46e3
predecessor_task_blob_sha: 56585a97511134f7ace0d9e4600d6d140cf95338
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
observed_main_model: gpt-6.2-sol
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：驗收 6.2 routing 映射，交資金閒置金額橋、同排序 2×2 完整帳及相對 193／0050 的選擇。
- **Roadmap 對應**：承接既有 193 進攻基準／獨立高勝率臂。前案 R 的現金與成交差距已量化，本單辨識成因並完整驗證可行改法，保留 75% 勝率目標。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 6c3de5f18c938b4b96caa7844ef2a6209d138024
accepted_input_blob_sha: 6c3de5f18c938b4b96caa7844ef2a6209d138024
completion_sha: a7baa783c7a24f5a49ec3cce2d2a0fc82bfa97c1
research_executed: true
ci: PASS_SOURCE_a7baa783c7a24f5a49ec3cce2d2a0fc82bfa97c1
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED

## 第 1 項｜AI Routing 修正（接單後優先）

1. 先驗現有入口是否真的能把指定的 model／effort 傳到宿主，並從原生回執確認實際啟動配置。優先用已知正解的同一份唯讀 L3 案例，在相同輸入與 high 下比較 6.1、6.2 Sol 的驗收結果、耗時與可觀測用量。先核有無既有相容 Agent，再沿原契約實作驗證。缺宿主證據的欄位記 UNKNOWN；無法喚起的分支記 BLOCKED_NATIVE 與原因，勿把離線解析／已請求寫成已啟動。
2. 驗證後以本 repo `CENTRAL/AI_RUNTIME_LEVELS.json` 為單一映射來源，保留 L1＝`gpt-6-luna` medium、L2＝`gpt-6.1-terra` medium，將 L3／L4／L5 各改用 `gpt-6.2-sol` high／xhigh／max；L6 設 `gpt-6.2-astra` xhigh 且維持封印，配置修正本身不授權呼叫 L6。以新 profile 身分或等效相容機制留存舊 profile 語義，核對 L1–L6 解析、舊快照接續、L6 禁自動啟用及現有工具入口；只改有必要的映射、工具與文件。若某型號／effort 暫不可驗，受影響路由沿已知可用配置，留實際差異與接續方式；不得開未受驗的自動派工旗標。
3. 本工單的受理配置以發布時現行映射為準，原執行緒接手後先推送固定 INPUT blob、RUNNING 與接受回執。修正後新版只適用後續新工單，已受理工單依原快照；不靜默換模型、不付費或增權。Routing 成果保存前後映射版本、相容性檢查與原生驗證狀態。若宿主驗證卡住，完成可做的本地檢查後，直接以既有受理配置續做本單研究；不另等 GO。

## 第 2 項｜找出 R 資金閒置的原因，再驗證改法

沿前案 [REPORT](../tw-entry-selection-market-longrun-20261117/REPORT.md) 和已驗帳本。R 在 011 情境平均現金 64.11%，191 天現金占比 ≥99%；193 衍生基準 B0 分別 28.98%、63 天。兩者 011 的零經濟曝險天數都是 61 天，不能把近全現金全數當成完全沒投資。前案 R＋Williams 勝率 41.22%（427 筆），尚未達 75%。本輪先解釋已觀察的差距，不重跑已驗參數網格。

- 用相同日期逐日對上 cash／NAV、已交割可用買力、待交割、風控保留、訊號、掛單、成交及剩餘額。建逐日金額橋，分出確認等待／退出後補位與冷卻、主動降低曝險、名額／部位限制、價格沒成交、容量截量、交割或最低費與股數限制。按「訊號→送單→成交→重分配」首個可證原因歸類，重疊另列，殘差明列 UNKNOWN；未入選不直接算成可成交收益。
- 以同一排序和資料固定照原 R 設定，事前登錄「原／改進場確認 × 原／改成交或補位」的 2×2。先用歸因找材料性步驟；若成交和補位都重要，再各單獨驗證後才合併。補位限下一個合法決策時點與已知買力，不借尚未成交的賣款、不用同日結果倒填盤前、不放寬 15 檔准入。用前段設定，後段凍結。沿原 000／001／011 口徑配對 R、B0 與 0050，2017–2025 同 100 萬、固定成本／T+2／交易規則，2026 封存。沿原無每日票數上限、合成權益超限披露與稽核口徑；原 193 系譜與 B0 列清楚。
- 交付逐日歸因與累計金額、有效部署變化、完整帳與可重現報告。核 CAGR、MDD、完整持倉期扣費淨勝率、單筆中位數、費用／換手、大贏家捕捉與未平倉。高投入若只多買入輸家或在容量情境失效，如實交負結果。75% 勝率仍是研究目標。一般修正與受影響帳務驗證／既有 CI 同批做到可結案。

## 接球與驗收

由原 C_AIStock_2 在原執行緒單線承接，此批計算及共用面板／原始資料由同一 Writer 持有。接手前核是否已有同範圍工作、宿主回執與固定版本。一般階段檢查留同 TASK，依工作包持續至完整驗收。範圍為本 repo 的 routing 及新研究程式／報告；策略正式採納、Champion、FREEZE、LIVE、紙上帳本／排程與跨 repo 寫入不在本單範圍。原始數據與私有回執留既有本地路徑。中央紙上維護 INPUT／STATE 原樣保留，新研究經 CURRENT_STATUS 進入本 RESULTS 工單。

reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_CHECK
fix_priority: 必修
fix_reason: 使用者明示先修 routing，再接續已討論的長線研究
governance_impact: boundary
work_class_reason: 模型路由相容性與簿帳／研究整合屬 L3；後續子工作按實際需要分級，不隱性升級
Roadmap Alignment Gate: PASS_MANUAL。已核對前案結案、現行研究階段與待驗缺口，交付可直接驗證本階段問題；固定 INPUT 與 TASK 一致。僅發布文件，未跑素材計算或研究 CI。

## Original Writer admission
accepted_at_utc: 2026-11-18T11:22:39.921454+00:00
accepted_mapping_digest: 96355a9de108e376f73a2e6347df85e677c124195e28b847f96b1b0c4b55db5b
accepted_runtime_plan_digest: ae1ee4655b9cddce3df63f9014653bd1ee0a15b5a812b5e5668e74e46a2f4712
Original CODEX_THREAD_ID matched; predecessor is COMPLETE and stopped. No matching Python process was found. Requested startup configuration is retained from publication. The host presented gpt-6.2-sol for this turn; observed effort is UNKNOWN.


## Execution record
- The two L3 probes performed the same fixed arithmetic case. Reused the existing 6.1 high reviewer, created one 6.2 high reviewer because no matching agent was live. Both returned correlated native completion and the expected answer. Effective runtime, effort, latency and tokens were absent and remain UNKNOWN. No other probe was replayed. SOL62 profiles are not automatic. The sealed L6 descriptor updates to 6.2 Astra xhigh; there was no L6 invocation. The public routing evidence uses the original receipt digests and class resolution; private preparation and receipt files stay in DATA/local.
- The matched 011 source wallets are exact reused hashes. The cash bridge reconciled both 2,194-day ledgers. Small exit positions occupying slots and the known limit non-touch amounts passed the predeclared training materiality review. The exact comparison and source constraints are frozen in PROTOCOL.json. The existing same-score immediate account was reused. Only four novel settings were calculated; each uses the original account simulator and frozen inputs.
- Historical simulator and common-panel work remain with the original C2 Writer; two local subprocesses run separate wallet folders. The A/B probes were bounded read-only and changed no files. No extra security, model, approval or dispatch role was introduced.

Local acceptance PASS: 4,388 exact cash rows, 12 new independent full-account checks, 12 reused control hashes, four matching train prefixes, 598 tests and package. X retained for research with full comparison. L3-L5 production routing remains on verified historical defaults under the input fallback. See REPORT.md.

## Acceptance and stop
completed_at_utc: 2026-11-18T11:42:19.757310+00:00
source_ci_run: 44296635872
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44296635872
source_ci_conclusion: success
source_ci_receipt_sha256: be8b3c5088af63f2991e64724a75c1f9c2c12c3d71f55df74a152b35e8256825

All deliverables verified on the exact source. 12 full new wallets, 12 immutable controls, 4 matching 011 prefixes, 4,388 daily cash lines and 598 tests. The native L3 fixtures completed; no host-effective model or effort telemetry arrived, so L3-L5 stay on the existing mappings per INPUT fallback. The original Writer is stopped. The closing commit records the exact source CI result only.
