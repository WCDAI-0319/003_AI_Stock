# tw-193-oddlot-evidence-calibration-20261114

task_id: tw-193-oddlot-evidence-calibration-20261114
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: fd48bfc5a47c086cd0eb8bcc61cce48cd2b181d1
predecessor_task_id: tw-193-fill-gap-factor-attribution-20261114
predecessor_state_blob_sha: a77050a426b4f4c7019d843a4408823fbba39211
predecessor_task_blob_sha: c96343a3837b59a05d3544dfa28b66e2a78be49f
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 7e411c581f96893d7a92bcc1e14ef793ded6e2a4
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

- **預計交付**：對代表性零股訂單取得可核歷史市場證據，交按制度／股數／時段的成交模型校準與有限配對；來源不足時交實查證據、可支持界線及可執行替代。
- **Roadmap 對應**：現行193進攻策略驗證與落地的真實成本／成交容量；前案八配對確認零股假設使220.57降至4.38倍，本單直接處理該重大可信度缺口。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 3db51db46921dd84a94fb9b95450c9737c5d4eb7
accepted_input_blob_sha: 3db51db46921dd84a94fb9b95450c9737c5d4eb7
completion_sha: 22b42b8b93cbbc3a4d74aac643942b390d395669
research_executed: true
ci: PASS_SOURCE_43617064452
native_handoff_status: ORIGINAL_THREAD_ADMITTED

## 原授權與固定比較
使用者在讀回兩案缺口後明示「派工吧」。原C2單線接續，使用現行193／最多15個至少1股持倉、取消每日票數上限、不足1股合成餘額仍留帳不占位；100萬元連續2017–2025。原選股、費稅、交割與盤前買力保持，2026封存。前案三因子結果精確復用，不再重跑八組、不重新調Williams／勝率。真實證券股數、1–999股零股與不足1股合成單位必須分清。
## 證據取得與校準
1. 從前案保存帳戶與first_fill_differences、逐年成交明細挑事先固定的代表樣本。至少涵蓋2017-04-11四檔首批零股（6426／2344／3437／3006）、2020-10-26制度切換前後及2020–2021資金放大期的買／賣、成交與未成、不同價格／流動性；先以當時訂單與制度選樣，不能按最終贏輸挑證據。來源對不上時記精確缺口，勿強填。
2. 先查現有本機資料、既存來源回執及官方公開零股成交統計／歷史行情／交易規則／可核逐筆資料；免費合法來源自主查到底，只補代表樣本，不搜全市場全歷史。保存精確URL、日期、欄位、時段、原始回應hash和失敗證據。遇拒絕不繞過驗證／權限、不申請或付費。非零股日線不能冒充零股成交；市場成交也不證明本策略委託在隊列中成交。
3. 分盤後零股與盤中零股制度，核限價、撮合時刻、數量／量綱、股利與配股後可交易股數。以可取得的市場價格與量構建樣本訂單的可成交條件／延遲／部分成交界線；沒有訂單簿或券商歷史委託時，不憑少量有成交日估「真實成交概率」，不生成無證據隨機填單。排隊未知留UNKNOWN，不能用UNKNOWN=零成交。
4. 前案10bps價格壓力令成交推遲而更便宜、複利劇變，沿原資料檢查是執行錯誤還是既有OHLC路徑假設；只修可證錯誤，不把非單調本身等同bug。校準需同時交零股成交與限價時序的證據限制。
## 有限驗證與完成
有足夠資料支持一個固定校準規則時，先在同TASK寫規則、來源可用時點、未知處理與驗收，再跑必要完整2017–2025連續配對，最多4個新增帳戶設定；精確同設定已算者復用。保留未涵蓋年份的假設，不將2020後制度回填2017。比較原基準與同成本校準版本的年化、MDD、逐年、勝率／中位數、現金、費用、大贏家、零股成交／延遲及名額／買力；不能以賺最多決定成交假設。
若歷史來源盡力仍不足以校準，就交已取得的樣本與可核範圍、不可識別原因、可實作替代及其代價；可準備針對現有紙上流程的未來觀測規格，但不寫原帳本／排程、不用2026市場資料校準歷史，也不把來源不足當作要全量重找。不得只停在「需要資料」。
同單交REPORT、精簡樣本／證據表與必要程式、來源及結果hash；原件／快取留DATA/local，來源依法保存；不大量產生小檔。核單位、制度／資料時鐘、限價、部分成交、費稅、交割買力和NAV，僅跑相關新增與原必要檢查，CI如未跑明記。完成所有可做分支再一起交結論與停止，普通問題自主解決不逐案例等GO。
## 接手與發布者檢查
前案STATE及TASK均核COMPLETE／writer_stopped true。原C_AIStock_2先核宿主在途、main、固定INPUT，真接受後早同步RUNNING／接受SHA。reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_CHECK；spawn_reason: NONE。請求L3/SOL_HIGH，observed UNKNOWN，不自動升級。原紙上中央INPUT／STATE保持，不改正式帳本、排程、FREEZE／Champion／LIVE，不下單／付費。
本環境無原thread呼叫工具，native_handoff_status: BLOCKED_NATIVE_NO_THREAD_INVOKER；文件發布不是原生受理。宿主狀態／實際配置由原端核實，不能假稱接球或執行。
Roadmap Alignment Gate: PASS；本單直接驗證前案已證明材料性的零股成交可信度，並交校準或有證據的受限結論。手工核必填兩欄各一次、非空且在首個二級標題前；未執行本機publication-check，不稱工具PASS。純派工ci: NOT_RUN_DISPATCH_ONLY。

## 同單工作包
| 步驟／依賴 | 角色與範圍 | 交付與驗收 | 選路／真實結果 |
|---|---|---|---|
| 真受理／前案停止後 | 原C2；本repo | 核宿主在途、INPUT與來源 | L3/SOL_HIGH請求，observed UNKNOWN／未啟動 |
| 樣本證據／受理後 | 同一Writer、共享資料一次 | 歷史零股時段／股數與成交界線 | 原資料復用；工時／tokens UNKNOWN |
| 校準與驗證／證據足夠後 | 同Writer新研究版本 | 有限配對或實查負結論、報告與停止 | 不以零碎步驟拆Agent，避免共用帳衝突 |

## 原 C2 受理

本回合的 CODEX_THREAD_ID 與 CODEX_SESSION_ID 均為原 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746`；前案 TASK／STATE 完成並停止，無同研究 Python 在途，固定 INPUT blob 已核。原 Writer 單線受理；實際模型與 effort UNKNOWN，2026 封存。

## 確認的事件時鐘修正與有限配對

原不利報價引擎只在未加價之限價交點產生事件；若該點加10bps後不能成交，下一事件可能跳過理應首次可成交的時點。獨立研究版按買單 `limit/(1+slip)`、賣單 `limit/(1-slip)` 產生交點，保留原時段、限價與費稅，並核每筆事件及 OHLC 範圍。2017-04-11 3437 買單證明原版從 1.163636 跳至 1.448276，而按連續路徑應在 1.175643 首次達可接受報價；原始模型既有OHLC路徑仍是假設。修正版 001 已先作診斷重跑：95.16 倍，原 001 為 2,091.21；此值先行觀察，非樣本外。接下來固定同一修正測 111（原 M 6.13），總計僅兩個新增設定；不採用兩數作正式策略。零股市場證據仍不足以推定排隊或真實成交率，兩者不稱校準實盤。

## 研究與本機驗證

事先固定六日24筆，取得 TWSE／TPEx 12份同日同時段原始零股資料、逐筆對上24筆並記hash；24標的均有市場成交，隊列與反事實成交未知。發現前案10bps執行時鐘漏掉滑價後交點：3437買與6426賣驗明，原受影響數字不再視為有效比較；獨立研究修正重跑001／111分別95.16／3.49倍，皆非實盤預測。兩帳逐票限價、費稅、NAV、資金、容量及完整持倉驗證；570 repo測試、三項相關測試與package PASS，來源 CI #119 通過。2026封存，正式帳本／排程／策略未變。

## 正式結案

來源提交 `22b42b8b93cbbc3a4d74aac643942b390d395669`；[來源 CI #119](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43617064452) PASS。原 Writer 完成並停止；其餘舊 10bps 帳受時鐘缺陷影響，尚未重算，不得視為有效比較。真實零股排隊與實股映射仍 UNKNOWN；正式帳本、排程與策略未改。
