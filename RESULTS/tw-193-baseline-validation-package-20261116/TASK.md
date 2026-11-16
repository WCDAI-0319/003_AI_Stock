# tw-193-baseline-validation-package-20261116

task_id: tw-193-baseline-validation-package-20261116
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 2bed53749347f0e0c463eb2df55cd4cd3a8a8b2e
predecessor_task_id: tw-193-oddlot-market-fill-integration-20261115
predecessor_state_blob_sha: 60af0b205110ac48e87e404408af60342962de33
predecessor_task_blob_sha: 5432e41a88813ef03e1fec2dc30c7cd07b00c291
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 29108a396d4183345980bc65070f156a8ea11330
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

- **預計交付**：一次完成舊003／193基準的整包驗證與可信度裁決，交唯一研究規格、有效績效對照、重大缺口及可接雙策略研究的範圍，避免逐小項反覆結案。
- **Roadmap 對應**：現行193進攻策略驗證與落地；使用者11/16指定先一包驗證，再延續003研究Plan A勝率75%與Plan B CAGR>75%及風控配置。本單先交基準驗收，不把未驗績效當達標。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 684cfc8cc138e91141d8a94a8426d05992cf673f
accepted_input_blob_sha: 684cfc8cc138e91141d8a94a8426d05992cf673f
completion_sha: 3b91e15633852b14be9488496f61cce6d8d4fe11
research_executed: true
ci: PASS_SOURCE_43801674606
native_handoff_status: ORIGINAL_THREAD_ADMITTED

## 使用者最新方向與本單界線
延續本repo及原C2，復用193原策略及現行取消每日票上限／最多15檔研究版，不重選策略、不重建專案。先一包完成驗證，然後加入尚未驗證的新元素：前一晚美股市場、003自身G／I／M風控、Williams新買／加碼風險上限，目標提高完整持倉淨勝率；後續Plan A勝率75%、CAGR可有取捨，Plan B CAGR>75%、容許較低勝率，最後研究固定／風控動態配置。本單不開始無上限新因子搜尋；後續範圍寫回Roadmap並交可直接接續方案，普通驗證問題同單自行修完。
## 一包驗證的內容
1. 建立唯一基準規格與版本對照：193原帳、現行15檔版、修正時鐘版、零股獨立資料版各自精確程式／輸入／成本／時鐘／權益／委託／結果hash。說清哪些規則已選定、哪些成交仍假設，193是策略血統不是績效保證。220.57與95.16／66.95等不同條件分列，撤回受缺陷影響帳，不任意選高倍數當新基準。
2. 一次對照選股及財務可得時點、目標及強勢再配置、持股名額／不足1股餘額、整零股時段與單位、滑價與限價事件、部分成交／容量、費稅低消及取整、T+2買力、股利／配股待交付及估值、NAV與持倉週期。用原明細、相關測試與已核帳證據復用，只補證據缺口及可證錯誤；不為表格重跑既有完整帳，也不以CI通過代替經濟有效性。
3. 核原有12份／349份零股來源與405／5961意圖覆蓋及403回執，缺口按真實曝險／交易金額與策略選優影響排序。已拒入口不盲重試、不變工具／身分繞拒絕；只調查合法、獨立且未被拒的免費替代與可續取範圍，沿原資料鍵補必要樣本。沒有全歷史隊列就不估真實成交概率；沒有實股映射不能宣稱容量認證。不能把補全所有公司行動／全市場歷史當全域前置，也不能把重大缺口說成已驗。
4. 明確BUG在新研究版本修完，核所有受影響路徑（不是只修一個案例）；按材料性補必要連續帳與0050同成本對照，最多4個新增設定，超出則先交必要範圍與原因。本單不是模型調參，沒有依據就不新增帳戶。全年跑完再統一看問題，逐案例／逐年不另開工單或等一般GO。
## 必交裁決及未通過的處置
一份REPORT整合：A策略規格一致性、B實作與帳務正確性、C資料／權益與成交可信度、D績效可外推範圍，各項分PASS／FAIL／UNKNOWN並有對應證據；不能把任務完成等同全部驗證PASS。固定研究身份、有效績效／逐年與勝率中位數／CAGR／MDD／現金／大贏家、失效結果清單、重大缺口及代價、下一步接球範圍都在同一交付。
結論必明判「可作研究基準」「僅受限代理」或「需重建特定模組」，明確指出哪些新因子比較仍可合法進行、哪些可信績效宣稱必須等待；無法認證就下結論，不持續拆小單找資料。未解項給已實查證據、替代路徑與影響，不將UNKNOWN補零。
## 下一階段研究規格（本單交設計，不冒稱已實證）
先列已測警報／E-X-C／Williams各預算與買入門檻的覆蓋，避免改名重測；新的增量須具體。前夜美股可考慮S&P／Nasdaq／半導體及波動資訊，但來源由003獨立建立，不載入004帳戶／原始行情／費率；限台股盤前真正已收盤並可得資料，核夏令時間、台美休市及發布時刻，2026仍隔離。G／I／M依003明確職責，不抄002七池或004定義。Williams沿使用者只限新買／加碼、風險預算5–15%的已授權研究，不把每張票重領風險額度，也不為提高勝率強制賣贏家。
研究順序：原基準→每個有新增機制的單因子→必要交互→Plan A/B→固定權重對照與風控調整比例。先用少量設計矩陣，不能所有指標／參數全交叉掃。完整持倉週期扣成本後勝率75%為A目標，期末未清／殘股分列；不得以延遲認賠／拆票／持倉拖延灌勝率。A的CAGR犧牲幅度尚未指定，交前緣不自訂硬底線。B>75%是研究目標，原193目前未認證達標；高報酬資料假設不當通過。
兩策略可能持相同股票且同時回撤，比例調整不保證分散；組合要同一總本金／共用買力／實際總曝險核帳，兩臂費用／風險不可重複計算，不能線性相加CAGR。動態因子比較須有固定權重基準、相近曝險對照與切換成本；只用當時資訊，時間先後驗證及樣本數一併交，2017–2025已曝光不稱全新OOS。不新增槓桿、不自動Champion/LIVE。
## 執行與驗收
原C2唯一Writer，前案TASK／STATE停止已核；真接手前核本機在途、main、固定INPUT及原模型，先同步受理SHA與RUNNING。reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_CHECK；spawn_reason: NONE。L3/SOL_HIGH請求、observed UNKNOWN；不自動升級。驗證各步依賴同帳，維持單線，工時／tokens UNKNOWN；報告及必要明細集中本單。
Roadmap Alignment Gate: PASS；整包直接完成基準驗證與後續可研究範圍裁決，非單純資料覆蓋／CI小單。手工核兩必填欄各一次非空且在首個二級標題前；未執行本機publication-check。相關測試、獨立核帳及source CI據實分列，純派工ci: NOT_RUN_DISPATCH_ONLY。
2026封存、原紙上中央INPUT／STATE、正式帳本／排程／FREEZE／Champion保持；不付費／下單。宿主即時狀態待原端核；本環境無原thread呼叫工具，native_handoff_status: BLOCKED_NATIVE_NO_THREAD_INVOKER，發布不是原生受理／開算。完工同TASK／STATE同步裁決、成果與真停止。

## 原 Writer 受理

本回合核原 thread、前案停止、本機無研究在途及固定 INPUT blob，原 C2 單線受理；observed model／effort UNKNOWN。整包驗證與後續設計，不啟動未授權因子掃描。

## 整包裁決與本機核驗

總裁決RESTRICTED_PROXY_ONLY。A研究身份PASS／嚴格全天15檔FAIL（3日16檔）；B選定9模型帳hash、費稅、日曆／訊號、價格與NAV內部驗證PASS，舊滑價缺陷帳FAIL；C真實PIT／權益／隊列UNKNOWN且未過認證；D模型內比較可用、實盤外推FAIL。349與原12零股原件hash核符，原405/5961覆蓋重核；合成權益252事件、35筆>=5%、最高42.55%。零新增帳戶，復用同成本0050，後續A/B設計已連Roadmap。570 repo、5個adapter測試及package PASS；來源CI #121通過。

## 正式結案

來源提交 `3b91e15633852b14be9488496f61cce6d8d4fe11`；[來源CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43801674606)由GitHub API按head_sha核實completed／success。總裁決僅受限代理，並非全項PASS；Plan A/B只交設計。原Writer完成並停止，未新增帳戶，2026封存及正式紙上帳／排程不動。
