# tw-entry-selection-market-longrun-20261117

task_id: tw-entry-selection-market-longrun-20261117
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 00625ea6b17beb31b087e97d8183b924340f39f7
predecessor_task_id: tw-high-winrate-architecture-parameter-study-20261117
predecessor_state_blob_sha: 3c9778c92789b00c0c208739b010b926750ae2f3
predecessor_task_blob_sha: 6e542f0d614c1a89f466564905ac45e6c9c1f761
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: 67b886b32e67db10d6ce2364e9b27fa4ad593813
spec_reference_sha: 6c43702882c9b71ac5492ada31d1107a716a9362
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: gpt-6.1-sol
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：可重現的事前選股×進場×市場狀態交叉研究、獨立高勝率完整候選帳戶及必要退出／US／Williams交互；交75%淨持倉勝率目標的達成與代價、跨期成本前緣及未達標的具體邊界。
- **Roadmap 對應**：003既定193進攻基準＋高勝率臂；前案79格／62路徑未找到75%，COREB風控改善但仍弱於0050。11/13兩案只完成窄特徵／單點過濾，不能直接重派；本單承接既有數據，將可用事前特徵及漏失機會落成完整策略，直接完成現行選股與交易品質研究。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: c4eb3a861daf3bb43665b94c4b9ef6ebca918f66
accepted_input_blob_sha: c4eb3a861daf3bb43665b94c4b9ef6ebca918f66
completion_sha: 4a9d2b1a08e29933a0f755517e128f2cbdb01be5
research_executed: true
ci: PASS_SOURCE_4a9d2b1a08e29933a0f755517e128f2cbdb01be5
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED

## 目標與已完成證據
使用者2026-11-17明示「派工003 4 長線研究」，接續原003；ETF年度上漲比例不作本研究75%目標。目標是扣成本完整持倉週期淨勝率>=75%的獨立高勝率臂，同列CAGR／盈虧比／尾部／MDD；沒有使用者指定的高勝率臂CAGR最低線，不自行發明。193進攻基準保留對照，CAGR>75%為進攻目標而非已認證成果。無合格雙臂前不做比例配置。

精確復用前案REPORT／KPI／逐日帳及有效000/001/011基準，新增機制才重算；79訓練設定、62路徑與33全期帳不重跑。先建立「已測／未測／同義／零作用」小表：
- tw-193-winrate-loss-diagnosis-entry-exit-20261113已查弱市近高、RSI／量比／市場交叉及E/X/C；tw-193-loss-winner-source-attribution-20261113已查首次強勢受益來源，分段方向反轉、完整池來源UNKNOWN。這些窄特徵不包裝成新研究；該兩案舊M滑價結果若屬錯時鐘帳不可作有效比較。
- 前案COREA/B、G/US/ATR/峰值／固定退出／Williams參數面均保留負結果；US／Williams在COREB部分成本有增量，不等於所有核心有效或無效。
- fixed20正報酬比例是重疊批次診斷，非完整持倉勝率，不能直接判定入場是唯一原因。

## 本單連續研究範圍與階段
S1 事前機會面板與輸贏診斷。以當期歷史eligible名單／決策前資料建立股票×日期面板，包含實際買入、候選未買與可核未選機會，追溯排除於資料、資格、排名、確認、quality、買力、容量或成交各階段的原因。原始池來源無法恢復者UNKNOWN，不猜標籤。未入選贏家由全體當期eligible未選集合機械產生，不由現今知名飆股清單倒推母體。缺完整池只能限制相應歸因，沿可證共同母體繼續策略比較。

可用特徵家族固定為：個股相對0050強度及其變化／加速度；價格趨勢與回落或突破確認；成交量／成交額變化與流動性；市場趨勢、波動、可證廣度；003既有財務／營收與其變化（公布時鐘未認證則代理並與價格組分報）；前夜SOX/COMP有效session絕對及相對訊息。原C2在新結果前登記精確視窗、缺值、暖機、樣本和候選尺度，以現有欄位可支持為限。外資流量只有既有合法且當時可用資料可核才進主比較；否則具名缺口，其他家族繼續，不用後補新聞／最新財報。美股沿003自有來源與08:25/DST／休市時鐘，不讀004資料；G/I/M只依003實際職責，不匯入002七池。

同一共同母體交「選股特徵×進場狀態×市場狀態」的分層與必要2×2；優先二階交互，不全欄位笛卡兒爆炸。分別統計首買／加碼、固定20/60日淨標記、實際完整週期、樣本、覆蓋／UNKNOWN與贏家留存。按年份／股票／時間區塊檢查方向穩定與相關性；多重切分、事後標籤、同日共振不當獨立證據。固定持有標記不能用作當期訊號，也不能以資金加權金額替代等權勝率。

S2 從診斷落成獨立策略。本單必須將有支持的事前特徵轉為可重播規則；至少比較「共同機會面板的多訊號排序核心」與「依市場狀態切換進場／確認規則的核心」兩種實際不同設計，外加精確B0。新核心獨立產生候選、排序、買入／加碼／退出／恢復，不只攔B0原單；各有選擇→確認→持有→退出→再入的因果狀態、同分與缺值處置。若特徵診斷無穩定區，按事前固定的簡單價格／相對強度基線做反證完整帳，不以「沒找到特徵」只交表格結案。

S3 家族細調及交互。只在2017–2021訓練部分，逐家族先核新增觸發、目標及實際交易差異，粗掃有根據尺度及相鄰穩定區，再作一層局部細調。原C2先登記各家族範圍、最小樣本、鄰域與選擇準則，無穩定區交完整失敗邊界；零交易／相同路徑合併，不算新證據。不繼承兩輪／12假說停止配額，也不無限追外層結果。
對新核心選股／進場×市場狀態做必要交互；分別配同一退出與新退出，辨識選股、時機、退出的作用。對有真實觸發的入圍者接既有US、Williams做有／無配對，不能以COREB局部改善外推所有核心，也不重掃已完全等價區。各候選自身重新計算訊號、持股、風險、買力和成交，不套B0舊委託。

Williams只管新買／加碼，單筆風險5/7.5/10/12.5/15%沿使用者範圍；此前自身已完成損失估計、暖機、存量先占、同股整零共享預留。組合額度另列研究者變數，不把單筆當組合；先核是否bind，必要才配有限訓練尺度。不得為追勝率延後承認虧損、強迫獲利了結或把未賣輸家排除；退出不是成交保證。

S4 時間、成本及完整帳。特徵定義、標準化／分箱／門檻／選優全部只用當時過去及已完結標籤；跨時間標籤重疊須purge/embargo，具體長度按標記窗口固定。2017–21訓練、2022–23時間診斷、2024–25固定規則敏感度；歷史已反覆曝光，不稱fresh OOS。跨窗持倉保留，不拿尚未完結結果訓練。若看外層後改規則，記選擇偏誤並不得將改版當未見驗證。2026封存，不開新樣本。
以NTD1000000連續帳、原公開分項費稅／最低費、T+2盤前已確認買力及無每日票數上限比較；原193/35bps只是歷史身份。有效000/001/011的候選、B0、0050配對，111僅精確復用極端壓力，不作真實下界。合成權益／財務PIT／零股隊列限制如實承接。盤前最多15個>=1股持倉，不足1股仍留NAV；合成權益跨1股造成全天超限須明列，不偷讀當日權益或刪殘股過關。影響正式認證，不阻全部探索。

## 交付與整包完成界線
本單RESULTS交一份REPORT、TASK/STATE及必要機器表：既有研究差異、事前特徵字典與可用時鐘、共同機會漏斗、交叉結果、全參數／觸發與等價路徑、獨立核心規格、時間／成本／完整帳KPI與來源／程式hash。巨量面板、逐日帳、原始快取／日誌在DATA/local，不製造大量過渡檔。

每候選列完整持倉淨勝率與區間／樣本、淨中位數、盈虧比／期望值、持有期／未平倉價值、CAGR／MDD／回復、費用／換手／現金、大贏家與漏失機會。固定期正報酬另列，年度勝率不代替75%指標。選股／時機／退出和減曝險效果分開；不可識別就UNKNOWN，不能用觀察分組當因果保證。目標未達仍交最強可信完整候選、相對193／0050差距和已排除範圍，不稱193天花板。
完成S1–S4及必要驗證後到整包checkpoint；單一負結果自主轉下一預定分支，一般修錯／核帳／測試／package／原CI／source保存讀回在同單做完，不逐小步等GO。執行環境中斷或額度不足保存可恢復位置與真狀態，不冒稱COMPLETE。來源不足只停依賴分支；超出本單的新家族留具體後續，不無限調參。

## 接手與分工
原C_AIStock_2同thread唯一Writer／面板計算者，受理前核宿主與本機是否另有同scope在途；先推送固定INPUT blob、RUNNING及真接受時間，再長計算。CENTRAL紙上INPUT／STATE與帳本／排程、FREEZE／Champion／LIVE保持原bytes。scope為003新工作版本與本單RESULTS，不讀002/004投資資料、不付費／新權限。
| 階段／依賴 | 接球人與寫入範圍 | 驗收 |
|---|---|---|
| S1／先受理 | 原C2，003面板及本單 | 真時鐘、共同母體、可識別交叉 |
| S2/S3／S1 | 同C2，獨立工作版本 | 兩核心、參數面及有用交互 |
| S4／凍結選擇 | 同C2，完整帳與本單 | 同口徑前緣、source／驗收／停止 |
reuse_decision: ORIGINAL_C2_ONLY_PENDING_NATIVE_CHECK
spawn_reason: NONE_SHARED_PANEL_AND_SINGLE_WRITER
work_class_reason: 已界定家族、因果時鐘與同帳務整合，L3/SOL_HIGH；不暗升既有主模型，原端核請求快照，實際配置無證據UNKNOWN。
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
本發布環境沒有原C2 thread喚起／狀態工具，發布不等於原生受理或開跑；不另開重複Writer。原端do job讀CURRENT_STATUS最新研究入口並受理。
fix_priority: 必修
fix_reason: 完成使用者已授權之高勝率長線研究增量
governance_impact: boundary
Roadmap Alignment Gate: PASS_MANUAL。直接交既定雙策略的候選完整帳與75%目標／代價；前案失敗證據、受理與停止、中央兩blob條件已核。必填兩欄各一次在首個二級標題前。手工發布未執行本機publication-check；ci: PENDING_SOURCE_VALIDATION。

## 原生受理
accepted_at_utc: 2026-11-17T08:32:07.599206+00:00
同原thread、main41955c1、固定INPUT及前案停止已核，無同scope計算在途。唯一Writer/面板計算者沿C2；宿主提供gpt-6.1-sol，effort未提供仍UNKNOWN。先推接受再算；不重跑79格，不開2026。

## 新結果前研究協定
S1共同母體=原歷史panel同日eligible、四碼非0開頭、當日收盤/量有效；股票資格來源仍是既有固定歷史集合，不稱完整上市名冊PIT。以訊號日t收盤可知資料決策t+1，不輸入當天t+1行情。B0最後target、orders/fills按signal_date/date與code對齊；原native排名全池不可還原者UNKNOWN，不由目標權重猜原排名。
特徵固定：相對0050 r20/r60；RS20五日變化及其再五日變化（加速度）；總報酬指數/MA20/MA60、20日回落及此前20日突破；5/20量比、20/60成交額比、log20日成交額；市場0050 MA60+r20、20日波動、eligible可知股票在MA20上比例；SOX/COMP有效session 1/3日絕對等權訊息與SOX-COMP相對分歧。營收YoY、此前YoY差、age<=120及available_at<=訊號日只作UNKNOWN_PIT_PROXY單獨組，價格主核心不把它當正式PIT；現存原NPZ只到2025，先核sha與日期。外資若無first-publication/合法當期口徑，不進主比較並具名缺口。
特徵日橫截面百分位只在該日共同eligible及已知值內形成，缺值不補0。分組top20%/bottom20%/中間/UNKNOWN；比較RS水平×加速度、RS×量能、選取×進場(first/add)×市場，僅預定2階交互，不全笛卡兒。未知全池原因保留UNKNOWN。
標記=訊號收盤到20/60完整TW session後之合成總報酬，兩端按公開比例佣金/賣稅計固定持有估值；無量/缺價窗口UNKNOWN，不稱可成交。不得讀取2026。2017–21訓練標記必須在2021末完全成熟；共同訓練母體purge最後60個TW訊號日，60日embargo後再評價；實際持倉標籤只用在截點前已完全退出者，跨窗持倉保留。
特徵支持：同訓練共同樣本、每格>=50股票日且>=10日期/10股票；按年、股票分組及非重疊60日時間塊，top-bottom平均淨標記差至少4/5年份為正、>=60%有效時間塊同方向。相關與多重比較如實標，非獨立因果。只以此選可支持特徵，不看2022後結果；特徵無穩定性時用預定簡單RS20+MA20價格基線作完整帳反證，不以沒有特徵結案。
S2兩個獨立核心：R用被訓練支持的價格/相對/量能百分位等權排序（缺支持則RS20+趨勢基線）；候選分數在eligible前80/90/95百分位、下一日仍合格確認1/2個session，依分數/相對強度/code排序，最多15准入、各1/15目標。S依市場狀態切換：UP用此前20日高收盤突破且趨勢/相對強度正，DOWN/MIXED用MA20附近回落後收盤回升確認；UP曝險100%、其他有效50%、未知停新增。分數80/90/95×附加冷卻0/3。非B0舊名單濾網。均以自己實際持股決定HOLD，未完全退出的殘股仍EXITING，不冒算關倉。
共有退出=自身價格跌破MA60或相對r20<0連2觀測；新退出=已持有10完整TW且淨經濟報酬<=-5%目標退出（與共有退出有/無配對），不強製成交。候選/確認/持有/退出/再入有因果狀態。粗掃R6、S6，共12設定；簡單RS+MA基線若無穩定特徵必跑。只取訓練相鄰設定樣本>=30完結、正平均淨報酬、鄰近勝率同方向且CAGR代價一致的至多3區、各一層中點細調；沒有穩定區保存失敗邊界。
S3必要交互：入圍排序R或切換S的相同選股配相同進場(確認/立即)×市場(切換/不切換)2×2；共有退出與新退出有/無配對；US沿前案有效絕對5日q40半額，但先核新增真觸發再做有/無；Williams沿訓練單筆5–15中間10%，另共用額度只以入圍核心自身訓練盤前風險分布中位數固定，先核bind、只在有作用時比較，不重跑等價額度網格。
S4只在訓練選擇後凍結候選（高勝率主排序，樣本不足不入圍；同分正期望值/CAGR/MDD），2022–23時間診斷、2024–25固定敏感度，不改參數。入圍及必要互動以000/001/011、同1百萬/費稅/最低費/T+2/15盤前准入/無票數上限與B0/0050配對。完整週期勝率75%未達則交最強可信候選及邊界，193不稱天花板，不開第二層/新家族。
當前順序：S1建面板/漏斗/訓練交叉→凍結支持特徵→兩核心訓練/單層細調→必要交互/時窗成本→固定標記/完整週期核帳→CI與停止讀回。同TASK自主續作，尚未跑者PENDING，不冒稱完成。

## S1時鐘修正（尚未看交叉結果）
原先標記以訊號收盤為起價，卻擬納入下一盤前US資訊，時間不一致。為避免使用US資訊後回頭假設前收盤已買到，所有共同標記統一改為下一TW session開盤參考價，持有第20/60個完整session收盤估值；扣公開比例費稅，不假稱真的買到開盤。US特徵對應下一TW決策08:25。此修正先於特徵交叉/選擇，原close標記不使用。20/60窗口要求有效量價、合成因子，UNKNOWN保留；60-session purge/embargo不變。

## S1支持方向補充（交叉尚未計算）
高/低分位差允許正或負兩個事前方向；至少4/5年份及60%時間塊同符號才支持，負方向以百分位反向，不從外層選方向。財務代理永遠分報，不因支持變成正式PIT。固定20/60下一開盤標記已修且相同母體最後無下一session的2025-12-31排除，對齊舊可核1876661股票日；非今天股票名單倒推。

## 核心精確恢復規則（S1支持已凍結、尚無新核心結果）
價格主score=rs20/rs60/trend20/trend60同日已知百分位等權，再對平均score作同日eligible百分位，80/90/95指此選擇百分位，不混成raw平均0.8。量能、加速度、財務未達支持規則則不硬加權，分組照交。R市場已知才准入，不要求GUP。S的UP=0050MA60/r20皆正、breadth>=.5、20日波動不高於此前252觀測中位數(至少60已知)；其它有效為恢復/回落狀態，新權重半額；未知不新增，存量沿最後已知預算。UP突破此前20高收盤；其它有效在MA20的-5%至+2%且相對r20>=0、距20高至少回落2%形成候選，下一觀測回升才確認。實際帳追蹤持股/殘股；冷卻從完全退出起算。
兩個新核心stable buy error均明定2%（B0仍原5%），避免市場半額恢復至全額的單股差額3.33%被原5%門檻吞掉。這是新策略定義，不改費稅/現金/T+2/成交；兩核心及2x2均同一新門檻，不將相對B0的全部差異歸因排序。

## 特徵支持的因果啟用（新核心尚未計算）
不能把2021末才得到的支持特徵假稱2017交易時已知。故策略在2017–21決策使用事前固定RS20+MA20基線；以已成熟且60日purge的完整訓練標籤選得四特徵，只從第一個2022決策啟用後固定不重訓。causal_multi_score依決策日而非訊號日期切換（2022首日可使用2021最後收盤價及已成熟訓練模型）。訓練參數格在此因果基線上形成，不能稱四因子在2017已可實施。2022–23不回頭改特徵，2024–25同規則；此方法與純price/RS基線作對照。

## 訓練鄰域選路
R在確認2的q0.8→0.9→0.95，勝率/CAGR同向增加且淨已完結期望值正，固定q0.85/0.925中點；確認1的0.9→0.95同向降低，固定中點0.925。僅一層共3區，不超出原域。R0.8/0.9確認1交易完全相同，不把它當兩份資訊；S已完結平均淨報酬全負，無正期望穩定區，仍須原預定完整反證帳。FINE_TRAINING_PLAN不使用外層，後續照預定交互，不因12格結束等GO。

## S1–S3 已完成，S4 在途
共同面板1876661股票日、20/60固定標記、財務代理/US分報及可核B0漏斗完成。四個相關價格特徵支持，財務兩欄支持但PIT未證不進主核心；成交量/加速度未過事前支持。因果啟用與殘股/恢復等7項檢查通過。
12粗格+3單層中點+9必要交互共24訓練設定已保存，經濟等價路徑合併。R以完整週期勝率選q.95確認2；S以q.95冷卻0作最高勝率但負均值之必要反證。R/S自身單筆5–15風險在已觀察訓練均未bind，組合自身存量中位數25.8404%/9.78687%有新增作用，故各跑一設定，不重掃等價額度。US 5日q40半額真買意圖交集R352/S371。
FROZEN_OUTER_REGISTRY凍結13候選（兩核心、純基線對照、退出/US/W配對、R進場×市場2×2），各000/001/011共39連續帳。主C2在兩個獨立子程序同時計算不同帳戶；不新增Agent/Writer，不共寫同帳。沿舊訓練source與array hash精確復用，full000前綴NAV/費用逐值等於原訓練才PASS；SIMPLE在訓練期score逐值相同，外層用以辨四訊號增量。不看外層後選參數。當前RUNNING，尚未全帳核對/報告/CI/停止。
接續命令：觀察DATA/local/selection-outer-20261117.log與原session；run_outer完成39帳後audit_full.py→postprocess_full.py→architecture_diagnostics.py→opportunity_diagnostics.py及本單新增診斷；再全測/package/source CI/closure。不得覆寫partial帳或再跑前案79/33。

## 來源審查／修正一輪
按requesting-code-review技能補一個read-only reviewer。即時Agent清單僅root，舊環境名稱不是可用target；新selection_final_review不是Writer、不計算面板/帳戶。L3/SOL_HIGH原生spawn已完成，觀測配置UNKNOWN，收到FINAL_ANSWER兩個P2：跨episode bad退出計數未歸零、HOLD殘股恢復未先保留未來slot。親核採納；新增兩項測試均先FAIL，再修正為PASS（共9項）。費稅/交割外部模組不在該reviewer讀取範圍，該審查不替代父Agent完整45帳核對。
審查準備曾遇獨立的module path/無效kind/class-impact設定錯誤，分別以已核tools路徑、validate合法kind、PIT/帳務boundary L3修正，未原生重送、未改研究權限。call/packet/runtime與原生回執存同TASK DATA/local。
STATE_FIX_MATERIALITY以39個v1帳逐觀測查：多帳存在首次HOLD直接EXITING；所有帳未見HOLD殘股恢復歷史觸發。v1不得沿用為修正版績效，wallet/metadata原樣保留；原始Core/runner與選擇registry已保存。
唯一修正輪：重跑同12粗格+原固定3中點訓練為v2，按原勝率優先規則重選（不以外層績效選）；再按原有限US/W/退出/2x2及3成本重算。V1外層已見事實保留，v2不稱fresh unseen OOS。不改特徵、費稅、資料、退出門檻、交易模型或新增家族；2026未開。全數v2完成後才取代本單工作表與結論，v1 registry/map/surface明標SUPERSEDED。

## 修正版 S1–S4 完整交付／source 待CI
v2同有限24訓練設定、19經濟路徑；R改選q0.8確認1，S仍q0.95冷卻0。US有效意圖R400/S355；自身組合風險中位數27.7630%/9.80304%。13凍結候選×三成本39完整帳，另B0/0050六帳，45帳獨立PASS；13訓練前綴NAV/費用逐值相同，v2首次HOLD退出計數洩漏0。
共同面板、交叉/股票/時間塊/支持相關性、原及新漏斗、已知/UNKNOWN排除、原與新策略完整週期及固定20/60、獨立候選來源、贏家保留/漏失、費用/現金/換手/回復、逐年5pct分布、成本/時間前緣與必要交互均已交REPORT及機器表。最高新完整淨勝率R_W/011=41.2178%（427筆），75%未達。R000 CAGR20.3562%，001/011為16.1274%/14.9196%，後兩者弱於同成本0050；不採納新臂、不作雙臂配置，不稱193天花板。
597全測、既有package PASS（不是策略證明），兩審查問題已修並全範圍重算；無deferred minor或Ruling。OBSERVED reviewer配置仍UNKNOWN，完整原生完成digest見REVIEW。來源與本地驗收齊備，待同一source精確SHA CI及遠端讀回，仍RUNNING/writer_stopped:false。中央紙上兩blob及本單固定INPUT未改，2026封存、紙上/排程/Champion/LIVE不變。

## 完成驗收與停止
completed_at_utc: 2026-11-17T09:59:55.759874+00:00
status: COMPLETE
writer_stopped: true
completion_sha: 4a9d2b1a08e29933a0f755517e128f2cbdb01be5
source_ci_run: 44060108965
source_ci_url: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/44060108965
source_ci_conclusion: success
source_ci_receipt_sha256: e233edb158a2d30c32a975467d2edd02d0575adf333608b083e2cd7d462b4604

597全測／package在精確source的verify job兩步皆success；24修正版訓練、39全期成本帳、45帳獨立核對及13前綴均PASS。S1–S4、兩審查修正與全部必要交付完成；來源程式／模型／帳戶證據在上述source，本次只保存終態及CI敘事，closure不另稱自身CI PASS。沒有待完成計算或仍在途Writer，未新增研究工單。75%目標未達是已完成研究結論，正式實股／PIT／排隊認證仍受限；不修改2026封存、紙上／排程／Champion／LIVE。原單INPUT與中央兩blob保持原bytes。
