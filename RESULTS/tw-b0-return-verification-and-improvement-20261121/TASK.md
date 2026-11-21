# tw-b0-return-verification-and-improvement-20261121

核實 B0 進攻帳與下一個報酬來源

task_id: tw-b0-return-verification-and-improvement-20261121
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 928b0144f8eba8336bfdf184bf7469c6ae6c2d64
predecessor_task_id: tw-stable-filled-trade-paths-20261120
predecessor_state_blob_sha: e06a267dbbe687fdd7dd4d4af7d8ccdd23373e4c
predecessor_task_blob_sha: 135a75ed55418aad11a36d7ad22bc34712533b59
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

- **預計交付**：由原成交與日帳核回 B0 的費後高報酬，交成交情境、時段及贏家集中度，再以同帳可成交對照驗證至少一項有新增交易機制的改進，交勝出者或可量化的改善上限。
- **Roadmap 對應**：003 進攻臂 Plan B，CAGR >75% 及逐年對 0050 的既定目標。B0／011 全期 59.61%、66.945 倍、MDD −56.41%，2022–25 CAGR 32.96%。本單直接釐清這項績效在不同成交條件的可信範圍，以及能否在原成本與容量下提高複利。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 902f28f16df6dcffb854b367dec463482b0d7702
input_blob_sha: 902f28f16df6dcffb854b367dec463482b0d7702
accepted_at: 2026-11-21T19:12:40+08:00
publication_sha: 5b725e928349a5bd233b00ea5f2a5b6c5ee04391
native_root_turn_id: 01a1fdce-435c-7d20-a2c1-cfd8377a210a
host_runtime_record_sha256: f8ccb58f9814ec476fe6b6069bff7dc0829db7ac86d1a8f177eabbb143d13e1c
research_executed: true
ci: PASS_SOURCE_c73fafe43738f9dc1fd859c47a167838fc04648e
input_path: RESULTS/tw-b0-return-verification-and-improvement-20261121/INPUT.md
task_path: RESULTS/tw-b0-return-verification-and-improvement-20261121/TASK.md
report_path: RESULTS/tw-b0-return-verification-and-improvement-20261121/REPORT.md

## 發布與接手

Roadmap Alignment PASS。前案[結案工單](../tw-stable-filled-trade-paths-20261120/TASK.md)與原執行緒均已停止。原 C_AIStock_2 核對本單固定 INPUT、STATE、TASK，依原程序受理。本單採研究目錄的 INPUT／STATE；中央紙上維護指標沿用原用途。

## 驗收與研究

以 tw-193-baseline-validation-package-20261116、tw-193-longrun-robustness-alpha-20261117、tw-high-winrate-architecture-parameter-study-20261117、tw-193-late-entry-winrate-20261119 與 tw-stable-slots-and-entry-longrun-20261120 的來源及盤前時鐘為起點。原 193.09 倍系譜、B0／000、001、011、111 各自列費率、成交假設、容量、零股與持倉名額口徑，主比較 B0／011。既驗過的 hash 相同帳務可復用，獨立從原成交／每日 NAV 核日期、成本、買力與複利，不只抄摘要。核 2,194 日（2017–2025）011 倍數 66.945、CAGR 59.61%、MDD −56.41%、完整退出 40.96%／857、未平 50；後段承接 CAGR 32.96%、MDD −25.66% 及同期公平 0050。說明 111 零股無成交壓力為何掉至約 3.495 倍；000 或舊 193 不代替 011，並揭露歷史成交代理、零股及權益的不確定性。既有 CI 不代表市場實績。

先用真實帳內的贏家、回撤期、未成交與閒置可用買力找可改變報酬的具體機制。交最大數個贏家／年度貢獻、排除最強年或少數贏家的敏感度及 2019／2025 對 0050 的相對落後。從過去計畫與交易差核對是否已測或等價。優先測盤前買力／名額受限時，如何在已持有強勢股續加與新進訊號競爭資金時調整訂單優先序，僅限已核准池及既有可用資訊；用相同總資金與成本的原順位對照。若已測、覆蓋不足或第一輪無效，由原執行者依可觀測瓶頸自行改測另一有實質交易差的機制，例如保住大贏家的可執行持倉管理。禁止重做原樣 E、X、EX、舊 Williams、單純等待進場或重跑穩定池。選路限前段決策當時資訊；事後報酬僅作歸因。

用 011 同本金、可用現金、成本、T+2、原限價／容量、整零股與持倉準入逐日回播；同規則檢查較寬鬆成交與零股無成交壓力並列原因。全期、2017–21、2022–25（另拆 2022–23／2024–25），列淨 CAGR、終值、MDD、勝率分母、大贏家保留、0050 年度勝數與超額，明列 >75% CAGR 及 9/9 的差距。事前定實質增量與風險判準。要稱候選勝出，至少全期及承接後段 011 均提高費後 CAGR，解釋回撤、成交假設及集中度；同曝險或壓力下反轉須明報。若各候選均未勝，指出 B0 於已測範圍仍領先，以及限制高報酬最具材料性的可量化來源。紙上 21:00、正式 193 及 002 合併帳均不屬本單。

使用 2017–2025 免費既有或合法資料，2026 封存。原指定執行緒一位 Writer 與一份固定 INPUT。研究期間對可回復錯誤、方法無差、負結果或資料局部不足，由原執行者核對開發紀錄、現行 Roadmap 與相同因果時鐘，自主選擇仍在本題範圍、確實改變決策的替代並執行。不得在第一輪無效、一般 checkpoint 或單一局部缺值時停工。篩選定義、候選及判準在看該輪績效前封存；2022 以後是已見歷史，避免事後調整門檻。結案為有可複核增量的明確勝出者，或足以改變下一個研發決策的量化 checkpoint，交差距、已排除路徑與唯一下一步。需改授權、付費、調整正式策略或解封才停報。限本案研究程式、必要測試、工單成果及原程序的狀態；正式帳戶、排程、券商、下單、擴股與自動升階均在範圍外。核實來源／成果 SHA、同帳資料窗、必要測試與對應 CI；分開保存發布、原生受理、實際模型／effort、執行及原 Writer 停止回執，無證據記 UNKNOWN。

## 成果來源候驗收

research_result: TWO_011_CANDIDATE_IMPROVEMENTS_EXECUTION_SENSITIVE
baseline_accounts_rebuilt_from_ledgers: 9
same_engine_controls_reproduced: 3
fresh_research_variants_full: 7
holdout_2026: SEALED
runtime_plan_digest: ec0a278d6a1b36894fa51ad54b5879f8404e7e125c3acac85302288b189d7124
runtime_mapping_digest: b7a1cc8cde264b4561bfe50376d88fbdd94c374f29b895a75f5e61a31aa13f3e
baseline_native_completion_digest: 57452c24ac52046102e78382c4996f0509075b46b74bc12fc451233da3c372f7

[原始 B0 帳本核對](BASELINE.md)、[完整研究](REPORT.md)及[情境比較](CANDIDATE_PERIODS.csv)已保存。另以 4 個連續五年帳戶確認開發段，驗證 011 四個全期帳的前綴完全一致。011 優先加碼完成 9/9，提前釋出 CAGR 最高；兩者在取消量限時反轉。

分工限基準舊帳核對，獨立子工作製作基準交付，主 Writer 保留候選重放與整合。當前宿主只列原 Writer，故依 L3 新建一個對應子工作，宿主實際觀測主與子均為 GPT-6.2 Sol high。[原生回執](DELEGATION.json)。本機 599 項與套件身分、8 項資金與名額回歸測試通過，等待成果對應 CI。

## 驗收與終態

completion_sha: c73fafe43738f9dc1fd859c47a167838fc04648e
completed_at_taipei: 2026-11-21T19:30:37.365460+08:00
source_ci_run: 44899141720
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44899141720
source_ci_conclusion: success
source_ci_receipt_sha256: 3ecabad465b95be0953afdf914799c7f8d15cd9811ed59475319b63cb6241694
research_holdout_2026: SEALED
acceptance: PASS_B0_RECONCILED_TWO_011_IMPROVEMENTS_EXECUTION_SENSITIVE

從原帳核回 B0／011 66.945 倍及 857 筆完整平倉。兩個候選通過 011 門檻，001 均反轉，B0 續作基準。原 Writer 停止本工單寫入。
