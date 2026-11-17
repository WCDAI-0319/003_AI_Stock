# tw-high-winrate-architecture-parameter-study-20261117

task_id: tw-high-winrate-architecture-parameter-study-20261117
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 994ba1ac103427a79554843e3f8e89526cd92c99
predecessor_task_id: tw-193-longrun-robustness-alpha-20261117
predecessor_state_blob_sha: bc382e3d09f8f1c0893259540839f2b875d0b1a6
predecessor_task_blob_sha: 399638c1005cfc6858dd1f88dc9eebc8eba8f721
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 71196c05720f7c4c21ee755291b069a0c2804c0b
spec_reference_sha: fb7d55af984af054713cbe55ac188155c9770da9
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: gpt-6.1-sol
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：原193、193模組調參版及獨立高勝率決策核心的完整配對研究；完成美股／市場狀態／進退出／Williams參數面、觸發與交易增量、穩定區／必要交互及時間成本驗證，交淨勝率75%目標是否可達及代價，不以單點無效否定整類方法。
- **Roadmap 對應**：既定003雙策略及前夜美股／GIM／Williams方向。前案bfb18e1只完成E/X/EX三假說；前輪US僅一條件且0新增攔單、共用W僅10%、退出僅20日/-10%，未證193是天花板。使用者本輪明示派工003，要求每類方法深入fine tune，允許足以改變結構的設計；直接完成此研究增量。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: b2dc6c90017304d6a8b803841cb06e50fcdbea99
accepted_input_blob_sha: b2dc6c90017304d6a8b803841cb06e50fcdbea99
completion_sha: 246bbd4d1f790f27c3b6387839b9f9c96f2a4eb2
research_executed: true
ci: PASS_SOURCE_44005471685
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED

## 目標、對照與範圍
名稱用「193進攻基準」及「高勝率臂」，避免最近口語A/B對調；淨完整持倉週期勝率>=75%及高收益臂CAGR>75%仍為研究目標，非達標保證。高勝率臂CAGR底線未由使用者指定，交前緣，不自改門檻。保留B0、193系譜、有效成本／成交矩陣及前案權益／PIT／名額限制；舊E/X/EX、W/U/P以及已完成單股5–15%×買入門檻結果精確復用，失效滑價舊帳不得復用為有效結果。

在同資料／股票池／成本與帳務下比較三種結構：
1. 原B0：完全保留作控制。
2. 模組調參：原193核心上分別接美股、G狀態、進退出及Williams，先識別每個模組新增作用，再看交互。
3. 獨立高勝率核心：重用資料及成交／交割引擎，獨立產生進出場、冷卻／恢復及目標部位，不能只把B0舊交易名單套濾網稱重建。候選母體沿003原歷史可核股票資格，不能今天選贏家；原財務因子若PIT不明仍標代理，不改資料可信度。

新核心固定兩個有明確差異的入口供比較：A「上升趨勢回落後確認」與B「相對強勢突破確認」。原C2在看任何新結果前，以原資料能支援的欄位登記精確定義、視窗與參數；兩者都須有候選→待確認→持有→退出／冷卻→可恢復的因果狀態機，市場狀態控制准入／曝險，Williams只控制新買／加碼金額。相同股票／動能歷史、權益及費稅限制一併承接，不能稱新核心已解資料偏差。若其中入口只是原機制同義，先核觸發與目標差異並改成實際不同的定義，不能以零作用帳充數。

## 必做參數面與研究順序
以下為研究者起始網格，不是建議交易參數或使用者已採納數值；在同TASK登記精確變數與身份後實算。先完成各家族單獨參數面，再沿訓練段穩定區細調及必要交互，不把全部家族全乘成巨型搜尋。
| 家族 | 起始比較範圍 | 必交診斷與後續 |
|---|---|---|
| G市場狀態 | 原0050市場代理MA20/60/120 × 連續確認1/3觀測，r20及缺值規則事前固定；沿同一成交引擎 | 至少6個狀態設定，區分新買准入、曝險減少及恢復作用；紅黃綠狀態的動作與解除分別登記，不能只換欄位名稱 |
| 前夜美股 | SOX與COMP既存可核資料，1/3/5個有效US session；訓練期下尾20/40/60百分位門檻；暫停新增／新增預算減半兩種動作 | 核新增警報、原本會送出的新增／加碼意圖、真正攔單／改量及既有gate重疊；單一舊WEAK條件0作用不等於家族失敗。相對分歧與絕對市場訊號分開，不重跑已核完全相同帳 |
| 固定時間／損失退出 | 完成持有5/10/20/40個TW session × 淨經濟虧損5/10/15%，含舊20/-10精確復用 | 完整12格；另比較ATR14波動尺度退出及峰值回撤退出，各至少3個事前尺度，與固定損失分成不同家族，不用未來高低點 |
| 進場／確認／再入 | 新核心A/B各有趨勢與相對強弱確認，回落距離／突破確認至少3個事前尺度；退出冷卻0/3/5個TW session | 交實際首買／加碼、空手時間、錯失大贏家及反覆進出；尺度由原欄位與訓練期形成，不事後以測試段收益選 |
| Williams與資金利用 | 單股5/7.5/10/12.5/15%及有／無2%新買門檻的舊矩陣作參考；對新核心／已變更交易的候選做必要配對 | 風險估計只取此前自身已完成週期，明列暖機。組合共用額度另至少3個事前設定，以訓練段資金利用與風險分布定範圍，不將使用者單筆5–15%誤當組合總額；原10%若精確相同可復用，不因單點高現金直接否定家族 |

美股門檻只能用各評價時點之前已固定的訓練分布，無新US session不當0；核台北盤前可得、DST／假期與資料首次發送UNKNOWN，不讀004資料或002七池。G/I/M職責用003自己的欄位對照；研究者新增的指標具名登記，不宣稱原正式三欄早已存在。Williams存量先占風險、同股整零共用預留、未成交賣款不先釋放；超額漂移不強賣。ATR／峰值等輸入若明確受合成權益造成錯誤，先修該候選的尺度或保持BLOCKED_SCOPE，不拿錯尺度硬跑。

## 粗掃、細調、交互與時間評價
1. 預先固定整體研究協定及家族表，核新增機制真正改變意圖／部位／交易；零作用先排程式或接法冗餘，不以重複帳當有效實驗。
2. 只在2017–2021訓練作各家族粗掃；輸出全參數結果及觸發熱圖。不依全2017–2025終值調參。每家族取最多3個「鄰近設定同方向、樣本足夠」區域作一層局部細調；若沒有穩定區，交完整參數面與足夠觸發的反證，不能只交最佳一格或以第一個負值收工。
3. 進入同TASK的新階段，不新增等待GO工單。先用2017–2021已完成標籤決定候選及模型；2022–2023作時間選擇診斷，參數與選擇規則固定後再展示2024–2025。全部歷史已曝光，稱時間穩健性而非全新OOS。若研究中看過外層又改方法，記明曝光，不能重命名fresh；2026不開封。
4. 對穩定候選做「入口／退出 × 市場／US狀態」必要2×2交互，以及新核心×Williams／買入門檻的資金中介。保留單因素增量，避免將少交易、少投入、獨立風險判別混成勝率提升。新候選按自身持股與訊號連續重算，不套舊委託／舊風險估計。
5. 完整帳同NTD1000000連續資本、費稅／最低費／買力／T+2、持倉與零股規則；沿已核公開成本情境，35bps原193只作相符身份對照，不換低費率湊績效。對入圍者及B0、0050同步使用有效000／001／011等情境；111僅零股完全不成交的壓力，不稱實際收益或下界。必要重算成本／容量情境與策略參數數量分開。

## 完成標準：方向研究深度，而非兩輪／12假說配額
本新單不繼承前單「兩輪、最多12不同假說」停止配額。完成預定參數面、穩定區細調、兩種核心結構及必要交互／時間成本驗證，才達checkpoint；不以花多久、跑幾帳或單一負值宣布方向已失敗。為防無限追參數，細調限一層、每家族最多3個事前訓練穩定區；超出本家族的新方向保存為後續，不偷加無界搜尋。一般錯誤修復及負結果選路在同包自主續作，無需逐小項GO。

同TASK保存清楚可恢復階段、已完成格點與hash／下一命令；原執行環境中斷／額度不足時存checkpoint與真實缺口，不冒稱COMPLETE。各比較批次完成即可存進度，無需每格push。只有依賴真正缺失／明確資料錯誤的候選停該scope，其他已授權家族繼續；不把全部公司行動或歷史零股資料補齊當探索前置。保留來源限制、HTTP403等既有回執，不繞資料授權或安全拒絕，不為重試而改身份／工具。

## 勝率、收益、樣本與交付
完整週期從首次建倉至完全退出，合併加減碼、費稅、權益及殘股；未平倉損失／數量另列，另作固定20日與全NAV估值對照，防不賣輸家灌勝率。每個候選交淨勝率／區間、樣本與持有期、淨中位數、盈虧比／期望值、尾部／MDD／恢復、大贏家留存、CAGR、換手與現金；不能以勝率單項採納。A/B比例僅在有獨立合格臂時研究，共用總本金、持股／買力及重疊成本，不相加CAGR。

RESULTS/tw-high-winrate-architecture-parameter-study-20261117/REPORT.md先回答193是否天花板（未證不能稱是）、各方法哪些範圍有效／無效、結構改變有何增量及75%目標的代價。交PARAMETER_SURFACE.csv、TRIGGER_AUDIT.csv、ARCHITECTURE_COMPARISON.csv、INTERACTIONS.csv、TIME_VALIDATION.csv、KPI.csv、帳戶／來源hash、必要程式與熱圖；巨量raw／完整帳留DATA/local。相關失敗行為先寫必要合成檢查、修正後核帳／受影響測試／package及原CI；CI通過不等於績效認證。正式結案保存source SHA、CI真結果及Writer真正停止，推送讀回。

## 接手、分工與發布檢查
原C2同thread唯一Writer／共享計算者，前案TASK／STATE均COMPLETE且writer_stopped:true；接手仍核宿主、本機在途及最新main，實質修改／長計算前同步固定INPUT blob、RUNNING與真接受時間。研究INPUT／TASK／STATE在本目錄，CENTRAL/CODEX_INPUT與CODEX_JOB_STATE仍屬紙上維護，保持原bytes。
| 步驟／依賴 | 負責與範圍 | 可核交付 |
|---|---|---|
| 受理與精確復用 | 原C2；003本研究 | 原結果／未試範圍、先行協定及接受blob |
| 家族粗掃與細調／依協定 | 同C2；同資料只算一次 | 全參數面、觸發熱圖與穩定／失敗邊界 |
| 新核心與必要交互／依前項 | 同C2；獨立工作版本 | 結構對照、資金中介與完整帳 |
| 時間成本驗證與整合／依前項 | 同C2；本單RESULTS | KPI前緣、可採／拒絕／未識別及最終驗收 |
scope: 003研究工作副本及本單RESULTS；不寫004／002、不帶跨repo數據、不改正式紙上帳本／排程／FREEZE／Champion／LIVE、2026封存、無付費／新權限。工時／tokens UNKNOWN。
work_class_reason: 已界定模組、參數網格與三結構之資料／模型／帳務整合，L3/SOL_HIGH請求；原main不因本單暗升級，observed未核記UNKNOWN。
reuse_decision: ORIGINAL_C2_ONLY_PENDING_NATIVE_CHECK
spawn_reason: NONE_SHARED_PANEL_AND_SINGLE_WRITER
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
本環境沒有原C2 thread喚起工具；發布不是原生已受理／開始。不得另開相同Writer掩蓋接線缺口。
Roadmap Alignment Gate: PASS_MANUAL。交付直接完成既定雙策略／新因子及使用者明示的深入調參需求，不只交設計或CI；兩必填欄各一次、非空且位於首個二級標題前。未跑本機publication-check，不冒稱工具PASS；純派工ci: PASS_SOURCE_44005471685。

## 原生受理
accepted_at_utc: 2026-11-17T01:37:30.193414+00:00
同原thread、最新main a3d7e5e、固定INPUT已核，無同scope計算在途；沿C2唯一Writer。宿主提供模型gpt-6.1-sol，effort仍UNKNOWN。前單負結果只限制已測定義，不否定整個家族，更未證193是天花板。

## 新結果前整體協定與可恢復階段
時窗：訓練2017–2021；診斷2022–23；最後敏感度2024–25。粗掃只產生訓練帳，不預先算外層；公開成本/15盤前准入/原T+2/合成權益及UNKNOWN限制沿前案。每家族最多3個訓練穩定區一層細調，沒有穩定區不硬選最佳格。穩定區須至少30個訓練已退出週期、相鄰尺度的勝率及CAGR增量同方向；記錄未平倉與前緣，不以75%勝率單項選。
批次S1固定損失：5/10/20/40完整TW session × -5/-10/-15%，沿自己的episode淨經濟報酬含部分賣出與費稅；0050豁免；原20/-10全期結果精確復用但訓練切段期末清單不可冒稱相同帳，必要訓練前綴重算核對。batch runner只用<=2021面板，未計算2022後KPI。
後續S2：G=0050總報酬指數MA20/60/120×確認1/3；GREEN=前收>=MA且r20>=0連續達標，新買原額；RED=前收<MA且r20<0，新買0；其他有效YELLOW新買半額，UNKNOWN停新增；現有不強賣。准入與減量/恢復分列，與原market_allowed不同。
S3：US為SOX及COMP各1/3/5有效session複合報酬之等權平均，門檻q20/q40/q60×新買0/半額，共18格；訓練時門檻只用此前252 US session至少60樣本，外層凍結2021末分布。無新session不觸發且UNKNOWN另列；沿08:25/DST來源代理，沒有first-publication認證。先對真會送買單核作用，非舊WEAK子集。
S4：ATR14以同日原high/close及low/close比例轉到合成總報酬指數，對前一指數收盤算TR；14完整值平均，避免用未調整除權價差。尺度1/2/3倍，前收自持有指數峰值跌超ATR尺度退出。另峰值回撤5/10/15%三格；峰值只逐日更新，非未來高點；這與固定時間淨損失不同。
S5新核心：股票資格沿原歷史eligible，候選不沿B0名單。A：指數>=MA60、MA20>=MA60、r20相對0050>=0，上20日峰值回落2/5/8%觸發候選，下一有效收盤回升確認後准入；B：相同趨勢/相對條件，收盤突破此前20日高收盤0/1/2%先候選，再下一有效收盤仍高於突破線確認。各尺度×退出冷卻0/3/5TW session，18個設定。狀態CANDIDATE/CONFIRM/HOLD/COOLDOWN/READY；HOLD失去MA60或相對r20連續2觀測退出；市場RED停新買，恢復須GREEN。最多15個合併>=1股標的，新入按前收r20相對強度排序，未知不補零。原quality及費用規則不變，分辨其冗餘。
S6 Williams：舊單股五級×2%門檻精確復用；新核心入圍後才配自己已退出週期估計的風險，至少20筆且有正虧損才READY。共用額度先由訓練B0每日曝險×先前maxloss分布的25/50/75百分位形成3級（不得引用未來週期），記設定而非使用者額度。存量先占額、跨票/同股共用，不預支未成交賣單、不強制削存量。
fine tune只在各家族訓練穩定區相鄰尺度中點一層；每家族至多3區，無區即完整負邊界。必要交互為入圍入口/退出×入圍G/US的2×2，以及新核心×Williams/買入門檻；所有變更帳自身連續計算。尚未實作/未跑格點均保持PENDING，不因S1結束而結案。
當前階段：S1 runner與訓練固定損失全表；之後S2→S3→S4→S5→S6→穩定區/交互→外層/成本→核帳/CI。中央紙上bytes不動。此同TASK接續，不另開研究單。

## 可恢復錯誤記錄
S1已完成12格並驗20/-10與前案訓練前綴精確相符。G6/US18/ATR3/峰值3訓練粗掃已完成。核心A9格與核心B首格完成。新增參數身份寫入隔離cost env漏傳FAMILY，B的0/3設定在保存摘要前失敗；其原result.pkl留原failed partial folder，不刪／不冒稱完整帳。修env後用相同參數r2新身份重算，記此為機械恢復而非新增假說。source hash逐帳舊批次未全部捕獲；最終入圍者須凍結程式後驗訓練前綴，再做外層，不能將舊source字段升格為完整新程式證明。

## Williams觸發範圍核對
B0風險分布17%/35%/42%額度不是新核心的已校準風險。新核心自身盤前存量×先前完結loss的訓練分布另存CORE_RISK_RANGE；若原3額度全部不bind，保留原格點並只補該核心25/50/75分位三點，修正無觸發範圍而非靠收益挑額度。沒有看外層；此後不再無界擴額度。單股5–15%及有/無2%目前重複帳不當新增資訊。

## 訓練粗掃／細調可恢復checkpoint（未完成整包）
S1固定退出12、G6、US18、ATR3、峰值3、獨立核心A/B各9＝60粗掃；G/US各3單層細調；新核心Williams5名額×2門檻及3共用額度＝13配對，共79個完整訓練格點。相同交易/零作用不當有效新增資訊。586測試與package PASS（不是策略採用證明）。目前11候選/交互已在FROZEN_OUTER_REGISTRY固定，每組先驗新程式訓練前綴，再跑000/001/011全期；run_outer.py正執行，DATA/local本單outer.log／outer_progress.json為實際在途位置。outer尚未全算完，不COMPLETE。剩餘：外層33帳、跨期/成本/2×2、獨立核帳、最終REPORT/KPI/CI/停止讀回；不另等GO。

## 核帳器參數修復
39帳獨立核對至Williams時，舊驗證器硬編碼10%總額造成錯誤拒絕。候選實際額度為其EXECUTION.json的total_risk；無共用總額者為單股限額，不當成10%組合。只修驗證器讀自身額度，不改交易／績效帳。前次log與已核episode原件保留，僅復用明確PASS且相同固定result sha的已核項，其餘繼續驗；不全量重播帳戶。

## 整包交付已齊，待最終source CI／停止讀回
79訓練格點(62條不同交易路徑)、11組凍結候選/交互×3成本共33全期新帳，11個機械前綴重現不算新策略；含6控制帳核39帳PASS。79訓練帳及96617先行loss決策核對PASS；固定20日38545批次、39帳時間與機會覆蓋、588測試及package PASS。所有預定階段已交REPORT，無75%高勝率臂、不採用新版本，不稱193天花板。原Writer仍做CI／Git收尾，尚未停止。

## 最終驗收與停止
completed_at_utc: 2026-11-17T02:51:02.026508+00:00
source_sha: 246bbd4d1f790f27c3b6387839b9f9c96f2a4eb2
source_ci: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44005471685
精確source CI success及tests/package步驟已讀回。79訓練格／62經濟路徑、11前綴核對、33新全期成本帳及39帳獨立驗證、588測試／package全部交付。G/US單層細調、新核心A/B及Williams、必要2×2、時間與成本、固定20日及來源限制已交；本單研究COMPLETE，不是75%／實股認證通過。C2全部計算已結束，真正停止研究寫入；不切紙上／LIVE、不發下一單，2026封存。此純敘事closure[skip ci]引用source CI，不宣稱closure另跑CI。
