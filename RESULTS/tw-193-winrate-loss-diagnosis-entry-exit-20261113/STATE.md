# tw-193-winrate-loss-diagnosis-entry-exit-20261113

task_id: tw-193-winrate-loss-diagnosis-entry-exit-20261113
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 216d5da2159d8704179c991c49c75e15ceec3a24
predecessor_task_id: tw-193-williams-cap-channel-attribution-20261113
predecessor_state_blob_sha: c0c44d2b82e251a8eeaa16c56a59e8c2a7958491
predecessor_task_blob_sha: a3b85a00f9c5510c6a89a06d3efb77afcdbe5cf8
predecessor_writer_stopped: true
roadmap_reference_sha: 92094d793d7a227d00d4cd38e1b60d4f30d9e02f
spec_reference_sha: 7ff2796260b780afd4e2b9aa92a9bd14e4ff4eb1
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

- **預計交付**：交低勝率交易的事前特徵與交叉歸因、進場／退出候選及完整連續帳戶，對照勝率、中位數、複利、大贏家、回撤及可成交壓力。
- **Roadmap 對應**：193進攻研究的交易品質與落地；前案15檔基準勝率42.87%、Williams限額未改善配置，舊A2過濾雖提高勝率但顯著犧牲複利；本單直接尋找可改善的交易特徵與可核完整結果。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 861a6dbe9dfaf5e96c4368e27b311ca5f8b04330
accepted_input_blob_sha: 861a6dbe9dfaf5e96c4368e27b311ca5f8b04330
completion_sha: e353baf8a28dfec74005168c89961de077095d11
research_executed: true
ci: PASS_SOURCE_43382641710

## 接手

前案已完成停止；原C_AIStock_2核宿主在途及固定INPUT，真受理後同步RUNNING。Git發布不是原生受理；本環境無原thread啟動工具。2017–2025，2026封存。

## 原 C2 受理

原始對話 `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 在使用者 Do 回合於 `2026-11-13T14:50:05+08:00` 接受；核前案 COMPLETE／writer_stopped true、本機無相關Python研究在途及固定 INPUT blob `861a6dbe9dfaf5e96c4368e27b311ca5f8b04330`。observed model／effort UNKNOWN；2017–2025研究，2026封存，正式帳本與排程不動。

## 本機研究與驗收

復用原15檔帳hash；1,052已結束持倉診斷，829有完整盤前條件。探索E／X／C及E／X的M共5帳，並在主結果後補50bps同成本基準／E／X三帳，皆各自2017–2025連續重算。原牌告費稅原基準220.57倍／勝率42.87%；E213.67／42.21%、X120.29／40.02%、C135.23／40.68%，未同時改善。50bps同成本基準64.11倍、E82.95倍但回撤更深，樣本已曝光且前五年落後。8帳獨立訊號／現金／費稅／限價核對，M量能、完整持倉獨立重建、3項邊界測試、repo 570與package PASS；來源CI已通過。原正式帳、排程與2026封存不動。

## 結案

來源提交 `e353baf8a28dfec74005168c89961de077095d11` 的 [GitHub CI #116](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43382641710) PASS；原C2完成並停止。原費稅E／X／C均未同時改善完整持倉勝率與終值；後驗全包每邊50bps下E終值較高但回撤更深且前期落後，不能跨成本口徑比較或視為OOS。8帳獨立核對、3項邊界測試、570 repo測試及package PASS；詳見 [REPORT](REPORT.md)。2026封存及正式紙上帳／排程不動。
