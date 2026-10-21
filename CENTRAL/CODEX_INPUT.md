# C1 資金利用率與有效曝險：沿Roadmap自主推進至決策點

task_id: c1-capital-utilization-20261021
repo: WCDAI-0319/003_AI_Stock
status: PUBLISHED_NOT_ADMITTED
base_sha: 8a6d777ecdde705b7111e46b279bc98a0a862c17
decision_source_sha: 8a6d777ecdde705b7111e46b279bc98a0a862c17
roadmap_blob_sha: 6d0e8567077117a2fd76f4edcd8ca1687fb881f5
executor: 原C_AIStock_1（Codey）；唯一正式Writer／共享資料計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/c1-capital-utilization-20261021/TASK.md
report_path: RESULTS/c1-capital-utilization-20261021/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 既定C1框架內資金／預留／交割／PIT與合法執行的機制診斷及有限策略改善；非新架構。
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
before_input_blob_sha: 4f8a4aaf09695fd1d367f2397f3788dd67bff045
before_state_blob_sha: 4780d4a8a4a42fdc53549b0017b5c705524fdd7c

## 本次授權與接手

使用者明確要求「加入並照roadmap做到下個決策點 透過slack派工」。以本次ROADMAP為順序，在同一TASK完成資金利用率原因拆解→與市場狀態／目標品質交叉判讀→有限改善實驗→必要交互／穩健性與同帳戶驗證→科學checkpoint。普通定位、局部修正、否決假說、一次計算完成不另問GO、不每小步再派工；不要只交「下一步再研究」後停止。這次恢復原Project Agent的Slack接手，不需使用者另do job；不因此恢復Jarvis／ClawCommander其他研究派工或干涉其timer／斷線修復。

前案c1-repaired-baseline-research-20261021已實質交付且Writer停止：source8e1b86d818764f877a8f2ca5157a6292b37d83d7，TASK blobbe27eeca4ee553655892137ec60b9f6465dc55e1與STATE blob4780d4a8a4a42fdc53549b0017b5c705524fdd7c核實。仍BLOCKED／completion_sha=null，原因僅CI39549299404因帳務未啟動；233本機測試與14有效新帳戶核帳保存，兩次意外重算已披露及防護修復。前案INPUT／TASK／來源／CI原位保留，不偽造COMPLETE、重試CI或改舊接受範圍。
本次依契約「已實際交付並停止」與新GO獨立發布；本機publication-check僅支援COMPLETE/CANCELLED的適配缺口已知，不宣稱該guard PASS、不改guard。原Agent收到GitHub固定版本後核最新原Writer／同task去重，只交原thread一次；UNKNOWN／衝突先唯讀status，不換ID重送／另開Writer。真實受理後原Writer回讀確認STATE RUNNING／accepted INPUT blob／turn及TASK已同步，再實質工作。

## 1．共享核對：現金是什麼、為何未投入

先讀前案REPORT、PERIOD_DIAGNOSIS、KPI、FORWARD_LINKED_GAP及已保存mechanisms；復用修復後三家族×F0/X_local六版本＋0050、前案兩個F0正項及負例，不重算舊帳戶。代表原F0：歷史22.41196%、2025 19.76419%、2026截至10/12為22.89135%平均經濟現金；cash_bridge22.71541%，未解主要未投入問題。未受影響數值直接引用，補缺以一位共享資料處理者讀保存帳本一次。

對齊盤前／委託預留／成交／交割／收盤時點，明列每欄分母。經濟cash=銀行＋應收−應付、可確認買力、BUY預留／未預留、未成交名目／預留不是互斥同一分母，不可直接相加減或把銀行現金當自由買力。建立可核守恆／狀態流，按「策略原目標／主動防守留現→合格BUY需求→Planner排程／資金／整零票→有效掛單與實際成交→當日與後續持倉／現金」定位缺口；標記可能重疊，證據不足列UNKNOWN，不硬湊100%。
區分主動降曝險／無合格目標，合格需求但未排或買力／內部票位限制，已排未成與價格／市場狀態，T+2或其他可用時點；收盤尚有應收不等同當批被它阻擋，未成reserved也不等收盤持續凍結。需以該批預留與需求證據證明阻擋，不從月均現金推原因。前案缺可選trace的帳戶先用完整經濟帳本及適用其他來源，不為補trace重跑。

## 2．交叉判讀與原Agent自主選路

按當時已知市場狀態×資金原因×策略版本×目標／持股品質／財務新鮮度交叉，先歷史全段／逐年含2025，再已保存2026診斷；同股跨日跨帳戶不當獨立樣本。回看收益只作事後描述，不作交易訊號或可直接追回的alpha。
量化上行／恢復錯失、下行留現保護、未成／資金排擠與成本相互影響；平均現金微降不等曝險時點改善。已知財務fresh-known在2026/10/12為0/962，列為目標供給／權重品質的一個機制，與資金／執行交叉，不把主線改成只做財務資料更新，也不宣稱陳舊必然致差。
取捨「配置目標不足、資金用不出去、持有曝險品質不足、付出成本換不到有效曝險」哪個可驗、哪個優先，由Codex依證據判斷；不逐項問使用者。既有高買價H1/F1／M/I/MI／恢復H2、退出確認、cash_bridge／deadband／funding_veto及其組合之正負結果先去重，不能換名字／門檻重掃。沒有新機制支持就如實排除，不能為降低現金把全部資金強塞0050或把理想成交當可執行結果。

## 3．自行落實有證改善，完成Roadmap驗證

在新simulation前，同TASK預宣告最多3項可檢驗、事前可得、全年一致的單機制：可沿既有介面研究目標／配置生成、合格需求與資金預留／合法排序或成交後再配置的有限增量；不預設必須降低全部現金、不得犧牲硬帳務來強制滿倉。閾值／規則按歷史證據固定，不據已見2026調參。總新增歷史策略帳戶上限6個，包含不同原版上下文；只有單項正證才做最多1個額外必要交互整合帳戶。復用精確舊baseline，不重算同身份。
固定2017–2025連續本金1m、35bps單邊總摩擦、Preopen、原OHLC／整零股代理與盤前15實際票／T+2；保留盤前一次決策、不得預支當日未成交賣款、不得重複預留、不可負可用買力或未來資訊。單項增量可新建具名研究版本，不改舊策略或凍結引擎。合理來源／features共用一次，持倉依賴按每個新連續帳戶更新。
以SPEC歷史嚴格勝0050年數優先、再複利選少數候選，MDD／集中／曝險／cash／換手與費用完整揭露；降低現金而降低收益不是成功。對值得保留者在本包內完成一次必要分段／前綴或相鄰條件穩健性，最多2個額外歷史驗證帳戶，先選最能排除該假說風險的一項、不開網格或要求每人全套；資料可得性不足則明列。
歷史選定最多2個候選各一次既有2026 fresh同日期診斷；來源與前案修復依賴一致就直接復用，不抓新2026／更新財報／改freshness定義來製造新留樣。2026目標仍嚴格高於同期0050，報策略／基準／超額pp／是否達標及已曝光偏誤，不反選或據此再改規則。真正新OOS另依原Roadmap，不以等待新資料取代本輪工作。

## 下個決策點與停止

完成資金原因分解、優先瓶頸判斷、所有有支持的有限改善與必要驗證後，交一份完整研究checkpoint並停止。無新假說／改善也須交可查的排除證據、保留原版理由與一個具體後續問題，不能只說資金仍22%或資料未知。
需真正決策才提前停依賴動作：有證據必須改SPEC／目標排序、硬成交／資金或PIT假設；財務更新需要新的當時可得來源身份且現有資料不能支持；正式換Champion／LIVE；付費／憑證／權限／服務重啟；重大資料錯誤使比較失效。提供原因、已試方法、精確缺口、可選路徑與推薦；其他獨立已授權項繼續。資料陳舊不自動阻斷可完成的資金分析／實驗。
本包有界，不無限追求達標；到上述點再與使用者討論，不自開新搜尋。前案及本包雲端驗證待補分列，CI帳務本身不阻止本地研究。

## 執行、去重與交付

原Writer主L3／Sol High，沿既有execution-planner一次規劃。共享資料／帳戶單一計算者；可獨立且不重讀raw或寫同檔的審查沿現行OR規則優先復用適任既有agent，最多2位helper由coordinator整合，通常資料相依主流程單線。主Agent不默默升級；子L4/L5有具體理由、L6仍需明示同意，Jev唯一配置略過，觀測與token未知保持UNKNOWN。

前案2次意外重跑不可重演：先驗本包completed-science／results／fingerprint，即使VERIFIED缺失也不可默認啟動策略；所有失敗命令明確檢查退出碼，驗證失敗立即停止其相依後續，禁止以不檢查成功的shell順序串接研究命令。程式／metadata修改不得把已完成科學結果當新策略身份；保存producing source、完成清單與經濟bytes，修manifest／cache檢驗用讀存檔復原，不重跑帳戶。此為執行使用既有保護，不另建治理服務或registry。

寫入限003新研究版本／必要工具與受影響測試、本RESULTS、ignored DATA/local及新manifest、STATE／CURRENT_STATUS／RESEARCH_INDEX／Roadmap本輪進度。原來源manifest／raw、Initial_Files／002遞迴唯讀，舊策略／帳戶／報告／freeze與前案CI不改，不改Champion、治理、workflow、Gateway、Workboard或共同plugin。

交付REPORT含現金／可用買力定義與守恆、原因×市場×候選交叉表、實際改善資金量／時點與收益／費用代價、全部正負實驗與少數保留決策、同口徑歷史＋2026目標表。保存逐日完整經濟帳本與必要trace／來源hash，必要合成／PIT／帳務核對一次，受影響測試及適用package／合理全測按改動；未受影響233測試證據復用。正常non-force push核遠端，含程式／帳戶變更沿原CI要求如實保存精確source待補；不盲觸發／rerun原CI，不改帳務／付費，不將本地PASS冒充雲端PASS，純接手／敘事可skip ci。STATE／TASK留一致真實回執與停止事實。

本次Agent受理、成果及真正異常回同一Slack任務thread，正常回合精簡，細節只留TASK；僅需上層協調時依現行契約向既有ClawCommander定向交接，不普通回合雙送Jarvis、不喚回其他研究／timer工作。禁止把Slack已送當原生受理；回真實task/request/turn或精確阻塞。使用者只需看決策checkpoint，不需要再逐步do job。
