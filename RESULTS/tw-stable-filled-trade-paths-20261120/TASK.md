# tw-stable-filled-trade-paths-20261120

從穩定池實際成交找出虧損發生時點

task_id: tw-stable-filled-trade-paths-20261120
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: ff7bb4b346c708a7cf353577fbb229dfcd4a2e0f
predecessor_task_id: tw-stable-independent-entry-longrun-20261120
predecessor_state_blob_sha: 8ccc2c56e9c10d4d2c8784cb351e61abb18690fa
predecessor_task_blob_sha: d9bf4c78dc7ae936010e8fb283f3cb68794360d1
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

- **預計交付**：核回 C 池 195 筆完整平倉與期末未平持倉，量出進場後即虧、曾賺後吐回及成本影響。若有跨期可執行的改進，直接交 011 完整帳，否則交排除依據。
- **Roadmap 對應**：003 Plan A 的完整平倉費後勝率目標 75%。C 為 71/195 勝、36.41%，前兩條新買點跨期支持不足。先用原成交判斷損益來自進場或出場，再決定穩定池改善空間。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 3c906c1055ed4bb286dfbe443c6650bd38079d55
input_blob_sha: 3c906c1055ed4bb286dfbe443c6650bd38079d55
accepted_at: 2026-11-20T21:39:48+08:00
publication_sha: 9ad1220202679bb08fdc5398c4ffada72f0f708e
native_root_turn_id: 01a1f92d-5a1b-72f1-a2ad-4be9465b4129
host_runtime_record_sha256: 8302f9582aad9641df4a4350d9ed5f87f5acf080e8e2c0e8d79231f1d229d33d
research_executed: true
ci: PASS_SOURCE_0caccc06aa865e8c3023bd3136dabb7ec7369ed6
input_path: RESULTS/tw-stable-filled-trade-paths-20261120/INPUT.md
task_path: RESULTS/tw-stable-filled-trade-paths-20261120/TASK.md
report_path: RESULTS/tw-stable-filled-trade-paths-20261120/REPORT.md

## 發布與接手

Roadmap Alignment PASS。前案[結案紀錄](../tw-stable-independent-entry-longrun-20261120/TASK.md)及原執行緒均已結束。由原 C_AIStock_2 核對固定 INPUT、STATE 與本 TASK 後受理。

## 驗收與研究

重用 [C 與 193 B0 的 011 帳](../tw-stable-slots-and-entry-longrun-20261120/ACCOUNT_COMPARISON.csv) 及 [前案兩種買點的結論](../tw-stable-independent-entry-longrun-20261120/REPORT.md)。固定 C 的實際模型成交、費稅、成交容量、公司權益與盤前買力。核對 C 的 195 個完整持倉週期（71 勝）與期末未平倉，以首筆成交為起點，對每個週期列第 5、10、20 個交易日及策略原退出日的可執行費後損益；日收盤算出訊號時，最早下一個可交易時點成交。處理部分加減碼、原退出早於評估日、停牌與成交量不足，列適用分母。原退出後的價格路徑單獨列影子觀察，不當原帳可賣；期末未平不能算輸贏，另列其 NAV 影響及持有時間，避免只看已結束部位。

按早期已虧且未恢復／曾有可執行費後盈利後回吐／持續獲利等路徑，與入場前已漲幅及持有天數交叉，揭露未分類或缺價數。量出筆數、金額、區段、股票／日期集中及大贏家的貢獻；比較原 193 B0 及曝險差對回撤的影響。先在 2017–2021 固定可執行的判斷、最小可辨識差與對照，再用已分析過的 2022–2025 分段檢查。若回吐有足夠分散且可事前辨識，固定進場測一條保護退出；若虧損多從進場即開始，核使用事前「入場前已漲」能否區分輸贏，匹配同期同類機會並核和既有等待條件的重疊。兩條皆無法分辨便用涵蓋率、可救回上限及被犧牲贏家數交負結果。若機制成立，當單直接完成原 011 連續帳，報費後完整持倉勝率、中位數、樣本、曝險、CAGR、終值、MDD、分期及 75% 差距。193 B0 為進攻對照，兩池配重留待穩定池成立。

研究期 2017–2025，2026 封存，僅用已有或免費合法資料。原執行緒單一 Writer 依同工單處理可回復錯誤、可行替代與負結果至上述檢查點。寫入限本 repo 本單研究程式、必要測試、研究產物與依原程序的狀態。禁止正式帳戶、排程、下單、付費或自動升階。交來源 SHA、實際測試、對應 CI、原生受理／實際模型／停止回執。

## 成果來源候驗收

research_result: RECONCILED_PATHS_BOTH_MECHANISMS_REJECTED
observed_closed_positions: 195
observed_model_wins: 71
open_at_cutoff: 58
new_011_accounts: 0
historical_research_holdout_2026: SEALED
runtime_plan_digest: d3941023c7ff14202274ce551e3ffe4a8b93d87f06041bd110776ceb39a96cfd
runtime_mapping_digest: b7a1cc8cde264b4561bfe50376d88fbdd94c374f29b895a75f5e61a31aa13f3e
review_completion_digest: ade1766c6f85aa81154438b4f6c5b5a7b5f5792a2213cfc8e93148653018e4d3

完整盈虧路徑、分期識別、費稅與期末庫存見[報告](REPORT.md)及[核帳驗證](AUDIT.json)。只拆出一包獨立唯讀的交易時鐘與舊規則重疊查核，主 Writer 單獨重建各帳務路徑，避免重算及寫入衝突。現行宿主沒有可接續的既有子 Agent，由原 Writer 以 L3 派出，實測主／子均為 GPT-6.2 Sol high，採納機制核對並由主 Writer 直接回查兩個包裝來源。[原生完成證據](DELEGATION.json)。實算開發段後固定重現並核 2022–25，保護退出與 10 日已漲 >5% 的配對都未通過固定門檻。本機 599 項與套件身分、8 項逐筆回歸通過，等待確切成果 SHA 的 CI。

## 驗收與終態

completion_sha: 0caccc06aa865e8c3023bd3136dabb7ec7369ed6
completed_at_taipei: 2026-11-20T21:57:28.571253+08:00
source_ci_run: 44748491086
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44748491086
source_ci_conclusion: success
source_ci_receipt_sha256: 0758b9f4d26869173f6b4da184d0c0cdd5275c7d4b62f724713287d19dfa707d
research_holdout_2026: SEALED
acceptance: PASS_RECONCILED_253_SPELLS_REJECT_BOTH_OVERLAYS

核回 195 筆平倉、71 筆獲利及 58 筆未平倉。兩條固定規則均未達跨段驗收門檻。保留原 C 與 193 B0。原 Writer 停止本工單寫入。
