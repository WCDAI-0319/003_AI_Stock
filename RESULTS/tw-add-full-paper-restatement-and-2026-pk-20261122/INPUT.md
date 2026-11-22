# tw-add-full-paper-restatement-and-2026-pk-20261122

003｜ADD 全期紙上回算與 2026 同條件比較

task_id: tw-add-full-paper-restatement-and-2026-pk-20261122
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: fb2551cde76ae809a04b827690a53aec1ee7bfe6
predecessor_task_id: tw-add-paper-cutover-and-comparison-20261122
predecessor_state_blob_sha: 285a798ffa8271f7b83931520dbd09c6a5882a59
predecessor_task_blob_sha: aa472d7f1f3bea982a3368fc7eab5d6c308e7e08
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 4ba816e60ddad3e61afe53be882f85d8c1e387da
work_class: L3
requested_main_profile: SOL62_HIGH
requested_main_model: gpt-6.2-sol
requested_main_effort: high
input_path: RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122/INPUT.md
state_path: RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122/STATE.md
task_path: RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122/TASK.md
report_path: RESULTS/tw-add-full-paper-restatement-and-2026-pk-20261122/REPORT.md

- 預計交付：同一試跑帳本自第一筆起的 ADD／011 完整歷史、新狀態和次日計畫，以及 2026 年初到最新共同可驗交易日的原候選逐日同帳比較。
- Roadmap 對應：C1 紙上試跑歷史重建，以及 Plan B 定版後首次對既有 2026 資料進行統一、凍結規則的候選檢驗。11/22 使用者明確授權取用 003 的 2026 資料；002、004 不在本次開放範圍。

## 全期紙上回算

從 2026-11-05 收盤訊號與 100 萬元空倉，第一張 11/06 委託即用已凍結 ADD／011，逐日重建至原帳本最新已收盤日，續到既定 11/30。驗原始 bootstrap 和每日正式來源包、當時可用營收、資格、公司行動及曆法，有前一版或已看資料時標明。日結、完整控制器、委託、成交、費稅、交割、持股、現金、NAV、規則來源與次日預案同路徑生成。建立可驗 ADD 首筆與每步 checkpoint 的實作；既有 paper_cutover 的 TRANSITION 會先結算 193，不能用於首筆。核期初、11/12 高點、11/20 期末，逐票解釋和前次凍結舊財報回放的差異。不得以報告數字或覆寫標籤替代重算。僅原雲端 21:00 Writer 可按 fresh version 條件更新同一正式帳本，保留舊版本可追溯，將更正歷史清楚標記為事後回算。原排程同一時間至既定截止。不把研究淨值寫入紙上日結。C2 負責程式、來源和可執行交接，協調人核原帳本及回執。

## 2026 比較，結果揭露前固定

四個原候選為 ADD（強勢持股加碼優先）、B0（原順位）、NEW（新訊號優先）、RECLAIM（釋出無法使用的預留買力）。以同一程式版本及同一 011 成交成交量／10 bps 滑價、同富邦費稅、T+2、最多 15 檔、同時可得訊號與公司行動，分別從 100 萬元空倉跑連續帳至共同末日；0050 用同成本可投資對照。按原研究程式保留實際暖機、日曆、資料範圍與成交假設。原 193 每日 15 票加相同 011 可另列制度對照，成交假設差異歸入同一策略的敏感度。交同期累計費後報酬、峰谷回撤、完整平倉勝率及筆數、未平筆數、對 0050 的差額、逐月及逐日 NAV。當年未結束；已曝光期間、代理公司行動、缺報價或舊財務快照的區段揭示。若 11/20 缺可靠覆蓋，先交最新完整共同日數字，繼續核剩餘窗。既有研究比較可復用並留輸入與程式指紋；不同期績效不可拼接。2026 結果只診斷，凍結模型維持 ADD。既有 001／011／111 不另計成候選。原始兩案工單和既有正式歷史版本保存。不得交易、變更券商或啟動付費服務。
