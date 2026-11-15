# tw-193-oddlot-market-fill-integration-20261115

task_id: tw-193-oddlot-market-fill-integration-20261115
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: b99afd284b292a83cc4f7f99ce1944aae5d1fcf1
predecessor_task_id: tw-193-oddlot-evidence-calibration-20261114
predecessor_state_blob_sha: d1a0961abbd4bec776f735a50f5b987cdfd89393
predecessor_task_blob_sha: ea9654ad6cd7eb2e5e8d23af1bd39c59bf13515e
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: b3cc83c18ab738fcd043b9adcab66cd9fe83d7a9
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

- **預計交付**：把官方零股獨立行情接入新研究成交判定，補齊舊10bps時鐘受影響必要帳戶，交有效比較與剩餘可識別限制。
- **Roadmap 對應**：193進攻策略驗證與落地／成本和成交可信度；前案REPORT及CI #119已確認普通股代理零股限制與滑價時鐘缺陷，本單直接修正受影響研究比較。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: e9b6273163b25d00ffba87a0b5153cdb076b8cc9
accepted_input_blob_sha: e9b6273163b25d00ffba87a0b5153cdb076b8cc9
completion_sha: 22461d43d37d5e96b1f5d3acd72dae8658e45251
research_executed: true
ci: PASS_SOURCE_43683079837
native_handoff_status: ORIGINAL_THREAD_ADMITTED

## 已授權範圍
使用者讀回兩案後明示「Both go next」。原C2沿原thread單線接續。固定現行193、100萬元起始、2017–2025連續帳戶、最多15個至少1股持倉、無每日票上限、不足1股合成餘額留帳不占位、原費稅與T+2盤前買力；2026封存。原紙上帳本及排程不變。
## 研究工作
1. 精確復用前案12份官方零股原件、24筆固定樣本、修正事件時鐘與001／111的95.16／3.49倍帳。將舊八因子結果中所有含10bps項標記失效範圍；補算未修正的011與101兩個設定，形成四個含10bps的有效比較。無10bps帳指紋相同直接復用，不能拿舊2091.21／6.13或379.09等當有效基準。獨立驗事件交點／時段、價格限價、NAV與費稅，修正表保留原數字及撤回原因。
2. 新增獨立零股市場資料adapter，與普通整股OHLC分列；區分TWSE／TPEx與轉板、盤後單一成交價及盤中OHLC／量、2020-10-26制度前後及後續撮合頻率。不足1股不可送單；合成單位未映射真實股數處醒目標記，不能將825股市場量當651合成單位必可成交。
3. 先以24筆做對照，納入2021-01-04 2344賣出限價29.20高於零股最高29.05的已知代理問題，檢查買／賣及部分成交、無行情與無成交的不同語義。只在正確時段有符合限價價格才允許對應市場相容情境；市場價格可用只是事後成交判定，不能當盤前訊號。盤中日高低不能給出逐盤排隊或精確觸價順序。
4. 優先取既有保存基準／修正帳實際需要的歷史零股股票日集合，只補其官方公開日線；新路徑若產生新需求再按需求快取，不下載全市場全歷史、不付費或繞拒絕。資料無法完整取得時，完整記覆蓋日／股／意圖金額與影響，不靜默丟棄無資料股票或沿用普通行情冒充。先固定可核研究規則與未知處置：可用行情、無成交、來源缺漏、隊列未知各自分開；價格相容、固定量參與代理若採用均標研究假設，不能以24筆擬合真實填單率。
5. 資料足以支持完整比較時，最多新增2個零股市場行情配對帳，連續2017–2025各自重算持倉、委託、資金與交割；選股／其他設定保持，資料缺口保留有依據的情境，不能因追求最高終值選成交模型。本單最多4個新增完整帳戶（含011／101），原精確帳復用；不重跑技術門檻、Williams、其他無關候選。
## 交付與完成
交REPORT、有效三因子對照表、官方零股輸入覆蓋／例外表、樣本票對照、逐年績效與現金、費稅、勝率／中位數、大贏家保留、帳戶及程式／來源hash。對比原220.57倍時說明其零股代理仍受限；零股不成交不是實盤下界，市場價相容也不是保證填單。
來源不足則同單交能做的adapter、樣本與覆蓋材料性、有限情境及具體替代，不能只停在「要資料」。普通錯誤自行修、一次跑完全部可做年份和分支再交。相關驗證覆蓋制度／時鐘、單位、價格與量、來源缺漏、交割買力及NAV，必要CI另列。未校準隊列、股數或歷史完整權益時不聲稱實盤認證。
## 接手與發布審查
前案TASK與STATE均COMPLETE／writer_stopped true；原C2接手前核本機在途、最新main與固定INPUT，真接受後同步RUNNING／接受SHA。reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_CHECK；spawn_reason: NONE。L3/SOL_HIGH請求、observed UNKNOWN；不自動升級。宿主即時狀態待原端核，不開第二Writer。
Roadmap Alignment Gate: PASS，直接修正前案有證據的重大缺陷並交有效研究比較。手工核兩必填欄各一次非空且在首個二級標題前；未跑本機publication-check，不冒稱工具PASS。純派工ci: NOT_RUN_DISPATCH_ONLY。
本環境無原thread啟動工具，native_handoff_status: BLOCKED_NATIVE_NO_THREAD_INVOKER；發布不是原生受理。正式中央紙上INPUT／STATE保留，不改帳本／排程／FREEZE／Champion／LIVE，不付費／下單、不讀2026。
## 同單工作包
| 依賴 | 負責者／範圍 | 驗收 | 選路與真實結果 |
|---|---|---|---|
| 受理後 | 原C2；時鐘修正必要帳戶 | 有效比較與撤回標記 | L3/SOL_HIGH請求；尚未啟動 |
| 證據復用後 | 同Writer；零股adapter與按需來源 | 獨立行情、缺口及24筆對照 | 共享資料單線；工時／tokens UNKNOWN |
| 規則與資料足夠後 | 同Writer；最多2個零股配對 | 完整帳戶或可核受限結論、來源及CI | 不重複派代理，統一交付 |

## 原 Writer 受理

原 thread 環境核符，前案停止，無相關研究在途，INPUT blob 已核；沿原 Writer 接手，observed model／effort UNKNOWN。

## 本機成果

已完成011／101修正帳66.9450／3.4946倍，其他精確復用成有效八因子表。獨立零股adapter與24票對照完成；349份原件hash核實，但TWSE官方端點HTTP403，基準行情覆蓋405/5961意圖（6.79%）、名義金額4.90%，缺5556股票日，不足以交完整市場校準帳；依原INPUT交可核受限替代，無新增市場帳。缺資料與實股／隊列UNKNOWN保持。兩新帳核限價／費稅／資金／NAV／持倉通過，570 repo、5個adapter測試及package PASS；來源CI #120通過。

## 正式結案

來源 `22461d43d37d5e96b1f5d3acd72dae8658e45251`，[CI #120](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43683079837) PASS。依原INPUT來源不足替代交付條款完成；兩必要修正帳、adapter、樣本及覆蓋材料性均交，未產生不可靠市場校準帳。HTTP403、實股與隊列未知仍列限制；原Writer停止，正式帳／排程未切換。
