# tw-193-williams-entry-risk-cap-gate-20261113

task_id: tw-193-williams-entry-risk-cap-gate-20261113
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: db875065df3b16776aad1ef59dfa83c07946692b
predecessor_task_id: tw-193-williams-position-sizing-20261112
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_input_blob_sha: 7c6cdfd28afc4025ca218cee262883e22778c303
predecessor_state_blob_sha: e9b4bedde915bdbbba7b5f39bb32e634ed3e2809
predecessor_task_blob_sha: 5c2591c47cfef90032dee8e8f97cb2b55ded9d08
predecessor_research_sha: 6bd1b4d496bd5fcb34fdd4cfbd8565db7d2de19e
predecessor_ci_run_id: 43256550620
roadmap_reference_sha: 23e580c043780a20257c0586f6e2075578fabb32
spec_reference_sha: 4257ad447f6e63af7a46bee4537e06afd9a6b80c
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
roadmap_alignment_publisher_review: PASS

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
native_routing_status: ADMITTED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 2a7503ef2025038dd2e4b09d3b1bb2b904013ffe
accepted_input_blob_sha: 2a7503ef2025038dd2e4b09d3b1bb2b904013ffe
completion_sha: 6cf36dc745c027adf5e60fb44701476c5d36bda9
ci: PASS_SOURCE_43265756967
research_executed: true

## 發布與接球
使用者核准只管新買／加碼、1%／3%／5%×最低買入門檻的範圍。前案已完成並停止；本環境沒有直接喚起原C2的工具，不另開替代Writer。Git已發布不代表原生啟動；原C2受理後核本機在途、固定INPUT blob、原thread及配置，先同步RUNNING。普通修正自主完成驗收推送。原紙上帳、排程與2026封存不變。

## 2026-11-13 最新使用者指示已追加，未冒稱原生受理

supplement_id: entry-risk-cap-5to15-20261113
supplement_publication_status: PUBLISHED_AND_ACCEPTED
supplement_accepted_at: 2026-11-13T00:44:40+08:00

使用者「派工吧」授權的5%、7.5%、10%、12.5%、15%×兩種買入門檻及生效診斷，見同[TASK](TASK.md)最新補充。原固定INPUT blob 2a7503ef2025038dd2e4b09d3b1bb2b904013ffe保持；不得把新參數回填成先前接受範圍。原C2核本機在途，在受理／安全決策點記真實補充接受回執後續作。上方生命周期僅原已發布狀態，本次未取得即時宿主或執行證據，不另建Writer，不聲稱停止／RUNNING／完成。

## 原 C2 真實受理

本對話 CODEX_THREAD_ID／CODEX_SESSION_ID 均為 `01a15f28-0a1d-7ef2-9f40-6cbc374a5746`，原 C_AIStock_2 在使用者本回合 do 接續；受理時間 `2026-11-13T00:44:40+08:00`。前案 COMPLETE／writer_stopped true，固定 INPUT blob `2a7503ef2025038dd2e4b09d3b1bb2b904013ffe` 已核；依 TASK 補充接受 5%～15% × 兩門檻及最多15帳戶，原 INPUT 保持不變。檢查本機無相關 python 計算在途；observed model／effort UNKNOWN。2017–2025，2026 封存，正式帳本與排程不動。

## 研究與本機驗證

完成10個5%～15%×兩門檻完整帳戶、無上限取消2%對照、兩個近似曝險對照及兩個M壓力帳；另重跑原基準並驗逐筆一致。5%原門檻25.76倍／MDD -40.31%／平均現金43.44%；15%原門檻118.55倍／-52.78%／26.43%，原基準220.57倍／-52.50%／21.73%，取捨與限制見REPORT。原生帳戶費稅／時間／額度／現金與成交檢查通過；13組逐項診斷重播與原帳NAV、現金、委託、成交、持倉一致。新增3項邊界測試、repo 570項、package PASS；來源提交 CI 已通過。初版遺漏0050停泊，已拒用並留紀錄。產業歷史時點分類未驗，不宣稱產業集中度；2026封存及正式紙上帳、排程不動。

## 結案

來源提交 `6cf36dc745c027adf5e60fb44701476c5d36bda9` 的 [GitHub CI #114](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43265756967) PASS；原C2完成並停止。13組診斷重播與原帳逐筆一致；各帳候選獨立核帳、費稅、PIT、額度、價格與M容量檢查通過，原2%／5%穩定門檻差異及曝險對照失配已明列。詳見 [REPORT](REPORT.md)。歷史產業分類缺少可驗證時點口徑，只限制產業集中分析；資料與成交均為研究模型，不改正式紙上帳、排程、2026封存或LIVE。
