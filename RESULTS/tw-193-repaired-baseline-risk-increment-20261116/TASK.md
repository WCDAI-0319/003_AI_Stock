# tw-193-repaired-baseline-risk-increment-20261116

task_id: tw-193-repaired-baseline-risk-increment-20261116
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 51a4f0225f81d2adb2aee94448aee29ca7fd220e
predecessor_task_id: tw-193-baseline-validation-package-20261116
predecessor_state_blob_sha: c5a698e79224bc2182c92f18363c68db620c4ad4
predecessor_task_blob_sha: 83903104230d167f3ac8d250d282d80afd896498
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 273faf944eda4403ae9e62bb04c796e8e3d3a95c
spec_reference_sha: 052b6a15fff120de0abf9c27797793a85e7578aa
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

- **預計交付**：同一包交193修正版研究基準、前夜美股／003職責映射／Williams共用風險增量配對、必要交互與Plan A/B取捨表；有條件成立或未達標均須有完整帳與證據，不能只再交設計。
- **Roadmap 對應**：整包驗證已COMPLETE／writer_stopped=true，裁決RESTRICTED_PROXY_ONLY；接續11/16既定Plan A/B及風控研究，以可修規格／帳務差異與新增資訊比較推進，不重新驗一次193或全量補資料。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: f32cb3cf1cb831318867b48711fa897e475a942f
accepted_input_blob_sha: f32cb3cf1cb831318867b48711fa897e475a942f
completion_sha: 84db993b891160165af14f41daeb7f77d0b3cb6a
research_executed: true
ci: PASS_SOURCE_43816924195
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED

## 範圍與可精確復用成果
延續193 original_A_strong_recycle／193_holdings15_subshare_excluded_20261112，保留選股主幹、取消每日票數上限、使用者只管新買／加碼的單筆風險預算5–15%。先讀前案REPORT及NEXT_RESEARCH_DESIGN，復用九模型帳、有效八因素比較與0050；220.57倍／82.24%為受限研究模型，舊錯滑價帳不得沿用。不是重新選Champion或重新開資料專案。

## 同包先修可解問題，再實算新增量
1. 以獨立工作版本修可證程式／事件時鐘／費稅／權益入帳錯誤，保留舊帳並交逐項NAV橋；10bps時鐘已修者直接復用。沿前案已核公開費稅及T+2、盤前買力，不混35bps舊帳或004費率。不能把公開費率情境稱個人真實費率。
2. 處理3日16檔與「盤前准入15／全天15」差異：查跨1股的合成權益事件，對盤前可知將占位事件研究預留名額／阻擋新增的方法，核逐日持倉與權益。不得任意刪除不足1股估值、追溯強賣、偷改真實股數；不可證者明列例外，不冒稱嚴格全天15通過。若此缺口仍不能修，受影響版本標RESTRICTED，不讓其他有共同口徑的配對研究停止。
3. 真實財報首次發布PIT、公司行動及零股隊列未認證仍保留。優先核實際高曝險、可能改變候選結論的事件，不逐筆全補；252筆／35筆高曝險是曝險而非損失。已知TWSE403及5556零股意圖缺口不再盲重試或換工具／身分繞拒；有真正獨立合法新來源才限量試。不可補者交明確受影響結論／敏感度，不能偽造真實成交上下界。

## 三類新增資訊與交叉比較
看新結果前在同TASK固定定義、時鐘、有限參數與選擇規則；復用已測方法，只跑新增差異。
- 前夜美股：由003自己既有合法來源取數；先覆用preopen-us-risk-research，核美台日曆、夏令時間、發布時點與缺值。比較對193自身訊號的新增條件資訊，不能把已測SOX下跌停買換名重跑；不得載入004原始資料／帳戶。
- G/I/M：先把使用者職責對應003真實market_allowed／classify／probe／quality等程式與已有I/M因子，列現有／缺少／新增資訊；沒有三欄正式契約就照實說。不得匯入002七池或宣稱已整合GIM；僅對有資料和因果定義的新機制實算。
- Williams：既有單股5–15%與2%買入門檻交互直接復用，不重新掃同矩陣。新增研究為全組合共用風險剩額：舊持倉先占風險、同股跨臂合併、新買／加碼使用剩額；風險估計只用此前已完結持倉與既有公式，核暖機、無歷史／零值及失效情境。單筆5–15%是使用者範圍，組合總額另由研究者在看結果前登記有限設定與理由，不冒稱使用者指定10%。既有持倉不因漂移超額被迫賣出。

先做修正版共同基準與三類可識別單機制，再針對訊號重疊／現金及成交中介作必要交互，不做所有參數笛卡兒掃描。每個候選以自身持倉連續重算，不能套舊成交清單。交「單因子增量×交互增量×可成交壓力」表，分辨提高勝率是少做交易、提早風控或少吃大贏家；受同資料偏差影響的不稱可外推。預計新增主要完整帳戶不超過12個（含必要交互及配置），精確復用不占；機械修錯／公平對照必要重算另明記，不以此數迫使比較不公平，不擴大選參。

## Plan A/B及共同本金驗收
Plan A目標完整持倉週期扣成本勝率>=75%，CAGR可取捨但底線未由使用者指定，交勝率／CAGR／回撤前緣；Plan B目標CAGR>75%，容許較低勝率。目標不是通過保證；未達標直接列差距及不採用理由，不移動門檻。勝率以同股首次建倉到完全退出合併週期計算，含加減碼／分項費稅／現金流；未平倉另列，不用逐筆買賣、部分獲利出場或少量樣本美化。列樣本數、淨中位數、平均盈虧比、尾部與大贏家保留、持有天數、現金、換手、逐年及可比時間分段；歷史已曝光不冒稱fresh OOS。

若有兩個不同且有證據的候選，同包比較一組事先固定權重（50/50僅研究參考）與一組因果風控比例；同總本金、同買力、最多15檔合併口徑、重疊風險及切換費稅一次計算，不線性相加CAGR／重複用本金。不滿足雙臂條件就交單臂／沒有合格候選，不造兩個達標策略。所有主要候選與0050在同時窗／成本／滑價及容量條件配對，保留原始及既有可成交壓力，不能候選樂觀對基準壓力帳。

## 交付與完成界線
RESULTS/tw-193-repaired-baseline-risk-increment-20261116/保存一份REPORT（結論：193保留什麼／修改什麼、A/B達標與否、採納／拒絕理由及唯一下一步）、機器可讀KPI／規格差異／因素交互與來源hash，程式與測試按repo原位置，巨量輸出留DATA/local。修正後基準與真實認證分列；輸出須有可核完整帳或受影響範圍，不以測試數或CI代替績效。必要相關測試、核帳、package及原CI按實際執行記錄；source SHA、CI與真正停止寫回同TASK／STATE。一般缺口／負結果自行處置，同單做到整包驗收推送，再統一回報。

## 原Writer接手與邊界
C_AIStock_2原thread唯一Writer／共享計算者；接手先核宿主在途、最新main、本機及固定INPUT，按DISPATCH_CONTRACT在實質修改／長計算前同步接受blob與RUNNING。CENTRAL/CODEX_INPUT及CODEX_JOB_STATE屬紙上維護，保持原bytes；本研究INPUT／TASK／STATE獨立在本目錄，由CURRENT_STATUS入口接球。INPUT發布固定；前案TASK／STATE不重寫，2026封存、不改正式紙上帳本／排程／FREEZE／Champion／LIVE，不付費／增權。

| 步驟／依賴 | 唯一負責／範圍 | 交付驗收 | 選路與實況 |
|---|---|---|---|
| 核受理與修基準 | 原C2；003本單、工作版本 | 接受blob、差異橋與可比較基準 | L3/SOL_HIGH請求；原宿主即時／effective UNKNOWN |
| 定義與實算／依前項 | 同C2；共用資料只算一次 | 單機制、必要交互、完整帳與壓力 | 共享持倉／資料依賴，單線避免重讀衝突 |
| 整合A/B／依前項 | 同C2；本單RESULTS | 前緣／共同本金或不合格結論、驗收推送 | 不另開Writer；工時／tokens UNKNOWN |

reuse_decision: ORIGINAL_WRITER_VERIFIED
spawn_reason: NONE_SHARED_CALCULATION_DEPENDENCIES
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
fix_priority: 必修
fix_reason: 已證持倉規格落差及新增風控比較需共同可追溯基準
governance_impact: local_research_only_fixed_old_admission_and_paper_preserved
Roadmap Alignment Gate: PASS（手工語意核對：直接交下一階段風控及A/B研究，非另一輪只驗證）。兩必填欄非空且各一次；未跑本機publication-check，不冒稱工具PASS。純派工文件ci: PASS_SOURCE_43816924195；發布不等於原生受理／開算。

## 原生受理證據
accepted_at_utc: 2026-11-16T06:03:33.351151+00:00
原 thread 環境 ID、固定 INPUT blob、main 121f322 及前案停止已核；無其他研究計算在途。沿用 C_AIStock_2，不派生新 Writer。研究尚未開算，先受理後固定機制。

## 看新增結果前固定的研究計畫（2026-11-16）
先讀舊結果／原始來源結構，未執行本單新候選。以下定義與有限設定固定，不依新結果改參數。

- 基準 B0 精確復用 000；已修 10bps 時鐘，不再機械重算。3 日16檔的根因為2025-07-17 6442合成權益由0.9937413074跨到1.0130840403，同日准入2383。無盤前已公開權益證據，保留規格例外，禁止用actions[t]預留名額或強賣殘股。
- W：新組合共享風險額10% NAV，單股10% NAV（使用者5–15%範圍內中間參考）；兩個10%皆非採用承諾。loss為自己先前完整結束持倉淨損失比例之最大值，至少20個已結束週期且有正虧損樣本才READY；此前沿原單暖機，不聲稱暖機已有風險保證。舊持倉（含不足1股）按盤前mark*loss先占風險，原買單順序共用剩額，整零／parking／同股合併，新買數量向下整股。未成交賣單不釋額，現有超限只停新買，不強賣。資料無效不產生新額度，若有效loss尚無則明示WARMUP。
- U：僅新增「產業相對分歧 × 本地相對弱勢 × 既有加碼」資訊：最近一個新美股session SOX<0且 SOX日報酬-COMP日報酬<=-2百分點，同時該股盤前既有>=1股、前一台股日r20相對0050<0時，不新增該股加碼（原quality仍先執行）。首次進場、賣單不改；缺值／無新美股session不觸發並列UNKNOWN/NO_NEW_SESSION。固定門檻是研究選擇，不掃參數；不同於舊SOX絕對跌幅停全部買單。時鐘08:25台北，美東16:00保守收盤，半日市用16點比實際晚，首次發布UNKNOWN，僅收盤代理。
- P：只改StrongRecycleController的回收資金接受者，要求classify在t-1、t-2、t-3均STRONG；市場market_allowed、原probe、原quality與自然目標不變。這是003分類資訊的持續性配置，不稱正式G/I/M三欄契約，沒有002資料輸入。
- 有限主要帳戶：W、U、P、WU、WUP 各在000樂觀成交與111壓力（盤前20日均量5%送單、當日量5%分批成交、零股不成交、修正10bps）下各1，共10。WU驗共享額度與美股中介；WUP再驗回收資金持續性。非完整笛卡兒，WP/UP純交互未識別不得推斷。原000/111基準精確復用；0050同壓力公平對照機械新增1帳，不占新策略額度。沒有回測票數限制。
- 若且唯若存在不同且有證據的A候選（完整週期淨勝率>=75%）與B候選（CAGR>75%），才跑同本金50/50與動態比例2帳；動態只用盤前market_allowed，UP配A25%/B75%，其餘A75%/B25%，共用15准入名額／買力／風險。若兩臂條件不滿足交無合格雙臂，不硬造配置。
- 所有來源只採2017–2025及必要先行暖機；2026價格／報酬不得解析成數值、不得參與校準。舊SOX/COMP來源逐列日期先篩出<=2025再解價格。

### 實作與驗收步驟
1. 新檔mechanisms.py：W／U純函式、US時鐘及P控制器；test_mechanisms.py先證跨票風險、無賣款預支、暖機與DST／假日／無新session。
2. 新檔run_increment.py：重用既有成本／uncapped規格，隔離新planner、追蹤自己完整週期及每筆風險決策；新帳留DATA/local本單，不覆寫舊帳。
3. 新檔analyse.py：獨立重建episodes、每日股數／NAV／費稅／限價／買力、逐年與2017–20/2021–25、勝率中位數／盈虧比／尾部／贏家／現金／換手、單因子／必要交互／容量壓力及PlanA/B前緣。分列代理達標與正式未認證。
4. 驗相關測試、完整測試與package，報告限制與唯一下一步；正常source commit/push、精確CI、closure及遠端讀回。本單持續至整包完成，不因普通負結果請GO。

## 本輪完整交付已算完，等待source CI
10個主要新帳＋1個0050公平壓力帳；獨立14帳核對PASS。A全未達75%勝率，B只樂觀代理達標；雙臂條件不成立故0配置帳。新策略不採用，slot／PIT／合成權益／隊列限制保留，細節REPORT及ELIGIBILITY。Writer仍在做來源CI與終態讀回，尚未停止。

## 完成與停止
completed_at_utc: 2026-11-16T06:32:17.883426+00:00
source_sha: 84db993b891160165af14f41daeb7f77d0b3cb6a
source_ci: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43816924195
原source CI success已讀回，測試及package步驟均success。14帳獨立核帳、盤前准入、US及自己的先行風險週期核對PASS；本單研究交付COMPLETE，A/B目標未達／不採用新策略。所有新計算已結束，C_AIStock_2停止研究寫入；此純完成紀錄[skip ci]引用source CI，不稱closure自身另跑CI。財務PIT、權益／隊列、嚴格全天15例外仍未認證，不啟下一單或正式切換。
