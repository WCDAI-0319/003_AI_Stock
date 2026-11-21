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

## 驗收與研究

只派一張整合研究單，以下各組是同單的對照試驗。ADD（買力競爭時先加碼現持強勢股）是唯一已選高投報候選。復用原 ADD 和原 B0 的完整成交與清算結果。001（滑價、無量限）ADD 81.877 倍、63.22% CAGR、9/9；011（滑價、既有雙 5% 量限）87.573 倍、64.45%、9/9；111（含量限、零股不成交）3.972 倍、16.58%、4/9。同一套策略按單一版本分組，成交情境分欄，不以獲利最大的一欄定版。沿前案 100 萬元、2017–2025 連續帳、可用資料時點、原生費稅、限價、名額、權益、T+2、股數及同情境 0050，2022–2025 承接並列子段，維持 2026 封存。

1. 換股觸發與資金來源。每天把現有持股及合格新股按同一可觀測標準和前瞻觀察窗比較。以盤前可得訊號估計新舊股差值及風險，凍結有經濟意義的最低預期優勢，校準時明列滑價、費稅與比例的估計方式；分數差不可直接冒充可實現報酬。僅在淨優勢足夠、曝險和個股限制允許時把持股調低，優先用可用現金或只減碼至必要金額；持倉滿且需開新倉，用真實成交後名額。發出賣單、賣成、買力入帳及後續買單分開記；失敗／部分成交沿原引擎計算，等待期間重新確認訊號，禁止提前用未成交或未被確認的款項。原風控強制退出優先。
2. 在相同換股指令、資金缺口及成本下比較賣誰：預設按當時最新訊號的未來持有價值排序；另做最大帳面虧損、最大帳面獲利、最接近可用的歷史已平倉贏單平均費後報酬。以當時的持倉淨報酬率為主，實際金額另記。用當天以前已完成交易計算獲利均值；可將接近自身平均成交成本的損益平衡情境列為另項診斷，勿混用兩個口徑。用同一新股配同一換股門檻，所有替代賣方也必須通過淨優勢、可成交和組合風險檢查。先量出配對覆蓋、與原退出的重合、被保留／犧牲贏家，替代規則有獨立交易差時在同單重跑可辨識候選，避免用事後損益當訊號。
3. 買力分配。兩張以上合格買單同日爭資金時，主測按各股原目標買入缺口同比縮小，金額不超目標缺口，再依實際整零股、費用、最小委託及名額約束入帳並重分可用餘額。以 5 萬分配原需求 6 萬、4 萬為例，初分 3 萬、2 萬；買單不必二選一。另驗等額與依盤前訊號強度加權（60／40 只作例子，規則先固定）。保留原 ADD 順位。主要四格為原賣出／最新訊號比較後換股 × ADD／按缺口比例分配，其餘對照只在開發段驗有可識別的交易差，固定少量候選後整段驗 001/011，對入選版及 ADD 重作 111 壓力。用 2017–21 定義新規則，後段做已見歷史驗證，不依結果掃參。
4. 用已有可信盤中／盤後零股來源及市場欄位優先核對交易路徑差異大、足以翻轉年度勝負的委託（011 ADD 2023 對 0050 領先約 0.72 pp）。保留價格／數量／同時段、排隊及缺值證據，買賣兩端都核。市場可成交量與自身填單量分開，無來源保持 UNKNOWN，不用整股量冒充零股量，並保留有／無量限及其他有依據的敏感度。資料缺口只阻止實盤認證；同單完成可重播的決策比較，揭露可翻轉範圍。

交一張以策略規則為列、成交情境為欄的決策表，附逐年贏 0050 幅度、年化與末值、回撤、費後完整平倉勝率與樣本、換手／費稅、買力閒置與曝險、配對數及卡在成交／資金時點的數量。以同情境 ADD 為主對照，9/9 優先，次看費後複利，補兩窗和回撤驗收。若無跨情境可重驗的優勢，交保留 ADD 及差距；若有則只交一套策略候選。

沿原指定執行緒、原 Writer 和本單固定 INPUT 執行。依既有開發紀錄及 roadmap 自主解決可回復錯誤；第一組沒有勝出可沿本單明列替代路徑繼續，做到有明確候選，或交足以決定下一步的量化負結果。2017–2025 歷史研究，2026 封存。僅使用已有及合法免費資料。權限限本案研究、必要測試、成果與原單狀態，正式策略、正式帳本、排程、券商、交易與付費均不屬本案。交來源／結果 SHA、適用 CI、實際原生受理、模型配置及停止回執。

## 成果來源候驗收

research_result: RETAIN_ADD_AFTER_REPLACEMENT_ALLOCATION_AND_ODD_RANGE_STRESS
development_accounts: 14
full_same_profile_variant_accounts: 9
additional_odd_limit_only_stress_accounts: 1
add_111_exact_reproduction: true
holdout_2026: SEALED
runtime_plan_digest: 35bd5c3c6ed51d7e23da202de320bd0dce83d43b7f0f52698dbd61e645da12da
runtime_mapping_digest: b7a1cc8cde264b4561bfe50376d88fbdd94c374f29b895a75f5e61a31aa13f3e

[完整對照與裁定](REPORT.md)及[驗帳](REPLAY_AUDIT.json)已完成。001、011、111 各用同情境 ADD 與 0050；2022–2025 後段承接既有資產。保留原 ADD，高投報案例 001／011 9/9，2023 官方限價不足再做全期連續帳仍 9/9。資料缺口依[官方零股明細](ODD_LOTS.md)保存。

分工使用現成已完成的原 Sol62 high Agent 接續查零股，另開同級獨立配置函數工作，與主 Writer 的逐日帳戶、換股時序、整合分開。原生派發、完成與實際配置均已核對，[回執](DELEGATION.json)。本機 599 項、17 項聚焦測試與套件核對均通過。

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
