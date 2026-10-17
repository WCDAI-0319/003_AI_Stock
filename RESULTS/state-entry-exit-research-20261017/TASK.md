# state-entry-exit-research-20261017

status: COMPLETE
writer_stopped: true
completion_sha: 52b9486b8a024bbf75fd84fa82601648155a9970
accepted_input_blob_sha: 3c715c29b1cec26eec20b9f2ee2fdc7597df363d
accepted_publication_state_blob_sha: 1bc14f7e8cf3ab573039a9f498c771a593d2fe1c
accepted_at: 2026-10-17T16:55:20.795432+08:00
accepted_publication_commit: 6f9cb3fb6dbaf487a79a0b8e3b5aec49695b65be
executor: 原C_AIStock_1/root，唯一正式Writer
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
work_class: L3
recommended_main_work_class: L3
native_receipt_turn_id: 01a14910-8775-7ef2-8361-a9d4c513b133
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN

## 受理核對與固定範圍

固定提交／最新origin main均6f9cb3f，INPUT／STATE blob與發布一致；原HEAD為前案closure ab131570、工作目錄乾淨，只有兩個發布檔快轉；新task不存在本機／remote TASK，無重複受理。前案同TASK header COMPLETE／writer_stopped=true，原Codex identity與cwd已由read_thread核對，本次inProgress turn為本派工的唯讀核對步驟，前turn已完成，非另開Writer。以上成立才由原Writer受理一次；沒有READY/RUNNING鎖／ACK／preflight／OpenClaw修改。

讀GitHub connector本回合回not available，改以既有唯讀GitHub API讀指定commit兩檔並驗git blob，無重送工作。先push本初始TASK／STATE，核remote成功後才實質研究。

研究僅既有候選的狀態×入場品質×退出：先復用003 baseline／完整帳戶及根因結果，區分未入選、資金／配額、未成交、主動留現；必要單因素再有限交叉矩陣，每candidate可有不同執行。2017–2025研究／分段檢驗，2026只在歷史規則定後獨立診斷，已曝光不得用來反選。共同PIT／盤前決策／持倉／每日actions／成本及帳務沿原規則；Champion／FREEZE不替換，002／DATA／Initial_Files遞迴唯讀。

## Planner與驗證計畫

維持L3原宿主／原Writer，不升級、不重啟、不fork。一次讀必要證據與程式後固定少量假說／矩陣；共享資料與新wallet只有原Writer計算一次。最多2位適任既有唯讀helper可分別核既有研究缺口與因果／帳務邊界；具體可驗收scope與配置核對後按既有OR規則承接，不為展示派工，不讓helper重算或改正式檔。

逐階段保存本TASK與結果：復用／缺口→固定歷史單因素→有限交互→歷史選擇封存→2026獨立診斷→必要驗證／source push／CI。報告逐candidate的年度／複利／CAGR／MDD／成交率／現金／換手／成本與採納理由，原始日帳與執行輸出可重現；成本標明單邊／來回含稅口徑。估計成本／token與observed root/helper配置未知分列，無省X%宣稱。

Actions依發布前補充：辨明實際錯誤類型，額度無可得資料記UNKNOWN；本地失敗照常修正，保存命令／環境／退出碼／結果／SHA。本地／研究完成與雲端CI分列，未跑不報PASS／整體完成。不加skip-ci、不停workflow／改required checks／加runner／加購／循環rerun；受阻仍保存有效研究，恢復後僅補最後SHA必要CI。共用治理不改，本輪後不自開新研究。

## Historical design fixed before new simulation

Pinned DECLARATION: M/I/MI conditional first-entry pricing and X one-session target-removal confirmation;20 historical singles, at most5 evidence-gated entry+X interactions; F0/F1/0050 reused. Prior-close adjusted coordinates only, UNKNOWN original. Exit reason taxonomy absent, so no rank/profit claim. Prefix/segment diagnostics retain original continuous wallets.2026 unopened by new calculator until historical freeze. One readonly helper completed and pinned source hashes unchanged; requestedSolHigh, observedUNKNOWN.

historical P3 M: 105.694262264x, receipt0aa4b34fb97a01bafe7f354a, new complete account saved.

historical P3 I: 95.147852567x, receiptc3a29f413c584011b74f3968, new complete account saved.

historical P3 MI: 107.681659562x, receipt29bbeacb3787b52fd9900eaf, new complete account saved.

historical P3 X: 113.168309785x, receipt539eb2161cb8949459667908, new complete account saved.

historical CAPITAL_quota6 M: 114.332141461x, receiptc7ee6103c27666f244e9365d, new complete account saved.

historical CAPITAL_quota6 I: 104.514686025x, receiptb7df77b2d218a2fd7f18f389, new complete account saved.

historical CAPITAL_quota6 MI: 115.679970554x, receipt682dd44a43cb9a6dd8c3924c, new complete account saved.

historical CAPITAL_quota6 X: 131.729608336x, receiptc9d89f3452129c934c831bec, new complete account saved.

historical RISK_probe M: 125.261773912x, receipt00a90b79009f96a3e4f0bf8d, new complete account saved.

historical RISK_probe I: 119.608575613x, receiptbf4f7689d8f36b31099fb763, new complete account saved.

historical RISK_probe MI: 125.865285792x, receipt11461c9556a92850eba9e838, new complete account saved.

historical RISK_probe X: 140.660594690x, receipta1d29c22569723fb70aff5ee, new complete account saved.

historical risk_quota6 M: 132.333595492x, receipt6c71cc0ed74efc4c2322b33a, new complete account saved.

historical risk_quota6 I: 126.501613634x, receiptad1db4e20003898ae0e946f5, new complete account saved.

historical risk_quota6 MI: 134.162748248x, receipt6ebf43070f2edf7181ea30db, new complete account saved.

historical risk_quota6 X: 151.591241161x, receiptd5c90ea7ce9c6f60c37fe9ac, new complete account saved.

historical risk_quota6_original M: 127.185739081x, receipt5ef802ac04f5007d93951d6a, new complete account saved.

historical risk_quota6_original I: 121.610964696x, receipted3585b3c6da65a1361ceb9e, new complete account saved.

historical risk_quota6_original MI: 127.044101759x, receipt27b3758850bbda3297b6707c, new complete account saved.

historical risk_quota6_original X: 141.551413715x, receipt634ab7ee242787a19a86ce1d, new complete account saved.

## Research complete; validation/publication checkpoint

20 new historical wallets /43,880day rows /334,258orders /236,394fills independently reconciled PASS. All five selectF0 by predefined score; historical freeze saved before any2026 stage. Gated interactions0 because entry factors fail F0.2026 selected F0 reused5; no new2026 calculation or selection. Best151.591241x35bps remains8/9,2025fails;2026+50.2106pct vs0050+76.2916pct. Xglobal probe bypass99.09pct days causes0 activation, no proof position-specific exit fails.

Helper reused for readonly causal review; no confirmed material defect; original4hashes unchanged at review. Root checked P3/probe risk flag semantics and feature offset/date mapping (SEAM_VERIFICATION); added synthetic nonzero-offset plus imported risk diagnostic test after review. Six new behavior tests PASS; full existing suite RUNNING, packagePASS. Published only new20wallets,120.5MB; references22 retain original location, no duplicate baseline/calculation. Actions quotaUNKNOWN; recent source CI runs successful but no quota inference. Pending full tests, source push/exact-SHA cloudCI and final original-writer closure. No governance/workflow/Champion changes.

Full synthetic/unit/receipt suite PASS:158tests,84.871s,exit0; no completed strategy replay. Package PASS:726copied sources/17frozen calculations; reference checks retained. Independent final analysis/account verification running; only verifier/report code adjusted after full suite, no calculation code/test changes. Next source commit+push and exact-SHA cloud CI.

Final independent accounting/analysis PASS exit0;42KPI and annual rows reconciled. LOCAL_VALIDATION preserves exact commands/environment and working-tree file hashes, to be bound to source SHA after commit. Source publication contains new scoped code/results only; no skip-ci flags or workflow edits. CloudCI pending; quotaUNKNOWN.

## Final source, cloud CI and writer closure

completed_at_utc: 2026-10-17T09:24:22.591517+00:00
source_sha: 52b9486b8a024bbf75fd84fa82601648155a9970
source_push: VERIFIED_REMOTE_MAIN
cloud_ci: PASS
cloud_run_id: 39020644098
cloud_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/39020644098
cloud_check: verify PASS; dependency install, full synthetic/unit/receipt tests and package all success
research_status: COMPLETE_NO_NEW_RULE_ADOPTED
local_validation: PASS_158_TESTS_PACKAGE_43880_ACCOUNT_DAYS_42_KPI
writer_stopped: true

LOCAL_VALIDATION working-tree hashes independently match the committed source files at this exact SHA; commands/environment/exit0 receipts bind this source. Cloud UbuntuPython3.12 runs existing tests/package, local source-panel accounting is separate. All required source CI complete; no quota/billing/storage failure observed, available allowance remainsUNKNOWN, no purchases/workflow/runner/skip-ci/rerun changes.

Closure modifies only existing ignored TASK/STATE/CURRENT_STATUS/RESEARCH_INDEX narrative, plain commit message; no skip flag, no claim that closure itself has CI PASS. Validated calculation/report bytes and all research receipts remain source52b9486b. Original Writer stops after closure publication, no next research/dispatch. One readonly helper reused2scopes and completed; requestedSolHigh/observedUNKNOWN.2026 remains exposed diagnostic and original F0 results, no newwinner or Champion/FREEZE.
