# tw-193-late-entry-winrate-20261119｜193 急漲轉弱後的首次買進與勝率

task_id: tw-193-late-entry-winrate-20261119
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 6df9e708a9f3ecda9e80481a1a86f5af2c5788df
predecessor_task_id: tw-193-paper-forward-observation-20261119
predecessor_state_blob_sha: 119cb735948cff42de85a4c3d57883363c3d0e9c
predecessor_task_blob_sha: a6baa29eea2f6549827b594e7ac99814c206166d
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 4ba816e60ddad3e61afe53be882f85d8c1e387da
research_reference_blob_sha: 531dad27388d2b9e0a176254c06062aafe5ac69f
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

- **預計交付**：拆解訊號、買力／限價與成交延遲，以同一 193 歷史基準比較延後買或首筆縮小，交費後持倉勝率、複利、大贏家與交易漏斗。
- **Roadmap 對應**：承接 CENTRAL/ROADMAP.md 高勝率架構與長線進出場研究，直接驗收新進場機制是否改善完整持倉費後勝率並保留大贏家。11/13 的弱市近高點暫緩是歷史對照，11/18 紙上樣本僅提示急漲已轉弱及首次部位的新增量。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: 6dd2553023d6f9da228774ccb3e0711b31125a0f
research_executed: true
ci: PASS_SOURCE_667be03ee9ca69746f72da8675145fbf78b8d88a
input_path: RESULTS/tw-193-late-entry-winrate-20261119/INPUT.md
task_path: RESULTS/tw-193-late-entry-winrate-20261119/TASK.md
report_path: RESULTS/tw-193-late-entry-winrate-20261119/REPORT.md

## 發布者核對

Roadmap Alignment PASS。已核 [前案 TASK](../tw-193-paper-forward-observation-20261119/TASK.md)／[STATE](../tw-193-paper-forward-observation-20261119/STATE.md) 終態且停寫，直接復用 [既有研究](../tw-193-winrate-loss-diagnosis-entry-exit-20261113/REPORT.md)。研究走獨立入口，原 21:00 紙上任務維持。

## 接單與執行

原 C_AIStock_2 核前案已停、同案固定 INPUT／TASK／STATE 及最新 main。以既有 L3 配置接手，先保存真實原生受理、同回合 gpt-6.2-sol／high 的宿主證據與固定 INPUT blob。受理、模型觀察、研究成果和來源 CI 分開記；單一 Writer，不開額外任務。結案交可重現結果、來源提交、必要 CI 與停止寫入回執。無付費、券商、正式採納或實盤操作。

## 研究問題

原 21:00 紙上 193 僅作唯讀例子，沿原版 `original_A_strong_recycle`、富邦費用及 15 票的實際身份。11/18 的麗臺、資通、競國只用來定位假說，2026 全段維持既有分類與封存，這三檔／該週結果不作選參或回測績效證據。本單不續修紙上帳，不改中央紙上 INPUT／STATE、排程、正式帳本、LIVE、Champion、B0 或既有 Freeze。

1. **先拆買晚的原因。** 復用 193 決策／目標／委託／模擬成交明細與既有大贏家留存資料。區別首次訊號、首次在當時母體達到進場資格、首次委託及首次成交，記各時間距離及當時原因：排名、資金／名額、票位、限價未成交或證據不足。缺當時排名時保留 UNKNOWN；未成交列入機會漏斗。先證實紙上 193 身份和可重現歷史基準相同到哪一層；若只能完整復用研究帳，清楚標示身份與差異，絕不把 B0 冒作現行紙上策略。
2. **量化急漲與轉弱是否要一起處理。** 以盤前已知資料，事前定義「先有急漲」與「急漲後確認轉弱」，做急漲有無 × 轉弱有無 × 必要的市場狀態或買入延遲分層。保留相同候選母體與交易窗口，分報樣本數、持倉週期費後淨勝率、中位數、平均淨利／盈虧比、買後 5／10／20 日回吐與上行、尾部及大贏家貢獻。重用已測的「弱市近前高暫緩」及 RSI／量價交叉資料做對照，避免重試同一條規則。門檻和對照先用 2017–2021 區段定義並落盤，2022–2025 依固定設定做時間分段與至少一個既有成本／成交壓力比較，已看歷史不得稱全新樣本外。
3. **一次交策略對照。** 用同一底層訊號、退出、費率、可用買力、交割和限價準則，比較原入場、急漲轉弱時延後至強度恢復再買、同條件下首筆縮小三臂。凍結一個可解釋的延後期限與風險比例，說明縮小後閒置資金如何處理，不掃參數。先做可配對機會分解，再跑至少基準與兩候選的完整連續帳以捕捉現金／持倉／漏單交互。若鎖定資料有缺口，照常先交可核診斷、壓力範圍及能完成的配對，精確指出無法重現處和其可能影響。

## 成果及判定

交 `REPORT.md`、首次訊號到成交的配對清冊、分年分組表和可重現的連續帳指標。研究決策同時看費後完整出清勝率（未出清另列）、淨報酬中位數、盈虧比、CAGR、回撤、0050 同期、大贏家損失及現金變化。區分延後買改善勝率與縮倉僅改變虧損金額，無穩健增益就保留原版、給負結論。原 C2 在同一單推進到上述比較，不為中間分表另開工單。

## 原生受理

publication_sha: 0a52b7fd15869ecd10ac9e582b1c33eb6f512050
accepted_at_utc: 2026-11-19T06:13:47.704721+00:00
accepted_at_taipei: 2026-11-19T14:13:47.704721+08:00
native_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
native_root_turn_id: 01a1f26e-f6dc-73a1-9a1c-1c07803b4d5c
host_evidence_source: codex_host_rollout_turn_context
host_evidence_record_sha256: 7d724331fc16381ba188e7f49ec9ad0ef139cb0dd8fef643ece6398f9eb69db8

## 研究執行與分工

| 階段 | 角色與範圍 | 證據 |
|---|---|---|
| 鎖定規則、配對及完整帳 | 原 C_AIStock_2 L3，唯一全期帳戶計算者。既有歷史來源只讀，結果限同工單。 | PROTOCOL.md、TRAIN_TRIGGER_COUNTS.csv、VERIFICATION.json |
| 基準進場漏斗程式 | 原生子工作 baseline_entry_funnel，獨立寫入 entry_funnel.py，無另一組歷史帳戶重算。既有可見閒置子 Agent 的請求是 6.1/high，6.2/high 子 Agent 當輪清單不可用。 | DELEGATION.json。請求 6.2-sol/high，完成回傳及交付已核對，實際配置 UNKNOWN。 |
| 獨立帳務核驗與回收 | 原 C_AIStock_2 重跑漏斗並比對已存原帳、持倉期與逐票數據，核對再併入報告。 | REPORT.md、帳務及配對清冊 |

## 驗收與終態

completion_sha: 667be03ee9ca69746f72da8675145fbf78b8d88a
completed_at_taipei: 2026-11-19T14:33:02.713042+08:00
source_ci_run: 44472583028
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44472583028
source_ci_conclusion: success
source_ci_receipt_sha256: cece7af4ff8efa94ebdfb997aaae2063dcec5cc73b2a42a2ff7ce157ce04c91e
research_accounts_computed: 7
research_accounts_reused: 1
sampled_full_window_trading_sessions: 2194
research_holdout_2026: SEALED
acceptance: PASS_RETAIN_ORIGINAL

原 C_AIStock_2 已交付三臂配對、完整帳、成交壓力、逐年和大贏家核對。本機 599 項測試及套件通過，成果來源 SHA 的 CI 通過。原 Writer 停止本工單寫入。
