# C1 自主主線接續：換檔淨價值、資金與有效曝險

task_id: c1-autonomous-roadmap-20261021
repo: WCDAI-0319/003_AI_Stock
target_branch: main
status: PUBLISHED_NOT_ADMITTED
base_sha: 0fd6a1acd0d17593af213f184a910d50476cdc37
decision_source_sha: 0fd6a1acd0d17593af213f184a910d50476cdc37
roadmap_blob_sha: 107ced25afed430a4e6b0062a92a42f626213858
executor: 原C_AIStock_1（Codey）；唯一正式Writer／共享資料計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
project_agent_slack_id: U0C96D2Q1PE
research_escalation_slack_id: U0C86KG8N5R
task_path: RESULTS/c1-autonomous-roadmap-20261021/TASK.md
report_path: RESULTS/c1-autonomous-roadmap-20261021/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 既有C1框架內資料／PIT／帳務、換股與資金機制研究及有限實作，非重建架構。
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
before_input_blob_sha: b90a0d46e3799e928499366020af6e33c9a9325a
before_state_blob_sha: b0b269aa844d0a0bbd346126e33bed224e3af8f9

## 使用者授權與真正決策點

使用者本輪明確要求「請走Slack派工到下一個決策點；這次不值得停，我也只能說繼續，請自主判斷或交上一層確定」。本INPUT授權沿同一C1 Roadmap使命，在本TASK內跨一般研究輪次自主接續；不是再查一個小假說就停止。採修復基準、否決無效方案、選範圍內下一機制、一般實作／測試／保存及CI待補都是執行／研究判斷，不能再要求使用者回GO。

Codey負責實作、證據與局部選路，原Agent_AIStock負責專案研究接續。Codey無法選路時，原Agent先判斷；實質研究分歧或需跨環節優先級由既有ClawCommander在本INPUT／SPEC內裁定後交回同一Writer。不常態每步請上層ACK、不得另造總管／Writer，也不以使用者沒說繼續當停點。上層不能偽造受理、解封L6、改目標／硬假設或無限擴張；研究授權不授權熱載／重啟／timer維修。

僅以下事項需使用者真正決策：改SPEC目標／排序、交易／資金／公司權利或PIT硬假設；正式Champion／LIVE；付費／憑證／權限／服務重啟；不可恢復來源衝突或重大資料問題使比較無效；本批研究預算用完且上層以證據判定有必要新增具體成本／研究範圍。報已試方式、選項／代價／推薦，不只問是否繼續。若目標及必要驗證已達成，可正常交付；若在授權內已無值得驗證的假說，須先交原Agent／總管作保留／淘汰或下一路徑決策，不直接把普通負結果丟回使用者。

## 前案、入口與交付回路

前案c1-capital-utilization-20261021科學checkpoint已交付、Writer停止；source2b352bcbb9e21c2409e79a73c02fb1b0bda2faa9，TASK blob61fdbd38e098469b3ef02af2e9f6675575d47af7／STATE blobb0b269aa844d0a0bbd346126e33bed224e3af8f9核實。仍BLOCKED／completion_sha=null，CI39573870478帳務未啟動，不能偽稱COMPLETE／PASS。舊INPUT／TASK／成果／CI在本base與原commit保留。依契約「已實際交付並停止」及新使用者授權發布，本機publication-check只允許COMPLETE/CANCELLED之缺口不宣稱PASS，不改guard或前案終態。

使用者恢復Slack正式派工。原Agent核新task／commit／兩blob、原Writer最新狀態與去重後，沿既有合法入口只交原thread一次。先前00000015唯讀維護／舊研究不是新任務，本次新GO不是重送其拒絕。若權威或工具拒絕，保存實際原因交既有ClawCommander協調；不改actor／權限／request繞過或要求使用者反覆do job。
原Writer真接手先同步RUNNING／accepted_input_blob_sha／原生turn及同TASK並回讀。Slack已送不算native受理。入口通知將提供確切channel與本次thread_ts；原Agent將這兩個既有識別值完整帶給原Writer，在本TASK保存回報位置。若Writer宿主不能發Slack，完成事件由原Agent讀同TASK／source接球並回同thread，不能因缺發訊工具而消失，不能借身份代發或捏造送達。普通內部輪次在TASK記錄即可。

## 首輪：換股與權重更新的淨經濟價值

復用前案18帳戶守恆與24帳戶引用／240測試：2026代表F0收盤cash22.89%，同盤前NAV分母現金組成為當日新賣款11.29%、未成BUY預留9.05%、未預留2.68%、價差節餘0.0715%、額外不可用約0。此為當前Preopen抽象，不是券商買力認證；不可加上原target cash當互斥第六項。
從原核心目標換檔／權重更新出發，共享讀取修復後保存目標／訂單／成交／持倉／資金／費用，區分進出池、核心／long袖套權重變動、持續持股調整、風控退出與額外確認。查哪些更新在事前可辨識且有足夠收益支付單邊35bps／往返70bps、帶來何種現金空窗與再進場代價。不得把所有賣款當浪費、所有費用當可省，也不能用之後贏家／事後峰谷定義交易規則。目標差／機會報酬是描述，不冒稱可追回alpha；因果效果需同一完整新帳戶驗證。

## 後續自主輪次：沿SELECT×CAPITAL×RISK×INTEGRATE

依首輪結果，自行選同Roadmap可驗的核心配置／權重與入池替換、資金需求／預留／成交、持有與再進場等新機制；按當時已知市場×個股／財務新鮮度×目標／資金原因交叉，不只單點調參。普通一輪無效即保留否定結果，選有證下一條；不每輪結案等GO、不硬做無證交互、不把舊方案改名重掃。
先查索引復用高買價H1/F1／M/I/MI、恢復H2、X確認／消融、cash_bridge、deadband、funding_veto、capital_safe_trim_hold等正負例。新假說必須說明與舊案真正差異、有來源支持，於任何新simulation前在同TASK留固定規則／參數與歷史選優法；不要求使用者審每個設計。

本批最多3個內部研究輪次，全部新增歷史策略與必要穩健性帳戶合計最多18個；每輪最多3個單機制／6個歷史帳戶，必要交互／穩健性也計入18。上限不是必跑數，否定無證方案不耗計算。每輪科學checkpoint只保存成果、原Agent自主判斷接續；不得為修metadata、驗證缺檔或producer hash變化重跑同一科學身份。預算將盡時先由原Agent／總管作價值審查，能用保存證據／已計結果回答就不加算；不可私加上限，確須新增成本或範圍才提具體決策。
歷史選定的新候選合計最多4個各一次既存2026 fresh診斷，選定與freeze在診斷前完成；無歷史正證不為湊數跑2026。2026截至10/12已曝光，不據它挑門檻／反選或稱新OOS。修復後原六歷史與2026基準精確復用，必要新版本依賴要先核來源身份，不混用舊錯誤cache。
固定2017–2025連續本金1m、35bps單邊含總摩擦、Preopen／原OHLC／整零股與公司行動抽象、盤前一次決策／15實際票／T+2／無未成交賣款信用／不重複預留／PIT。原財務陳舊可於SELECT中核對；允許唯讀追既存來源，若需公開免費官方歷史財務／公告補證，限既有研究期間與已曝光截止、另版本manifest、核實available_at及修訂限制，不倒填vintage、不取新2026價格或延長截止。不確定當時可得性就UNKNOWN，需改PIT假設由上層評估是否保留原方法或交真正決策，其他可做項繼續。
所有比較按SPEC歷史逐年嚴格勝0050年數優先、再複利，MDD／集中／cash／換手完整揭露；至少70倍與2026嚴格勝0050分列。只降低cash／費用不等於成功，牛熊／恢復代價與交互非線性如實報；不按年份換策略、不設贏家白名單、不強行滿倉、不改Champion。

## 執行與驗證

原主L3／Sol High不默默升級，按既有execution-planner一次規劃並在同TASK續批；子L4/L5需具體理由、L6仍須使用者明示。共享raw／features／帳戶一位資料計算者，最多2位適任既有helper負責可獨立的程式／方法或保存產物核對，避免重讀／同檔衝突，coordinator採納統整。Jev唯一配置略過，runtime／tokens缺證UNKNOWN。
寫入僅003新工作版本／必要工具與測試／本RESULTS／新manifest／ignored DATA/local及當前STATE／CURRENT_STATUS／RESEARCH_INDEX／Roadmap進度；原raw、002與Initial_Files遞迴唯讀，舊SOURCE_MANIFEST、帳戶／報告、凍結計算模組、Champion／FREEZE、CI紀錄不改，不重建治理／外掛或動Gateway／Workboard。

每次研究啟動先查既有case、STARTED／completed-science與fingerprint；即使VERIFIED缺失也fail closed，對命令退出碼逐次檢查，禁止錯誤後順序啟動下一策略。保存完整經濟帳本與必要trace／source producer，修manifest／cache／驗證用讀保存產物復原，不為文書重跑。合理受影響測試／來源／PIT／獨立保存成交核帳與package一次，未受影響240測試復用，不每個小步全測。
正常non-force push與必要source綁定；雲端Actions帳務仍受阻時研究照做，CI單獨待補，不假PASS、不盲重試／付款／改workflow。原已完成科學結果不得因雲端欠驗重算。內部checkpoint不假稱整包已COMPLETE；原Writer安全交接／研究達成／真正決策時保存真實TASK／STATE及停止，原Agent接球。

使用者只收實質成果、必要選項與真正阻塞；普通下一步由Codey→原Agent→必要時ClawCommander裁定並接續。原Agent須回本次Slack thread實際task／native受理與主要決策結果，不能只回「待使用者繼續」。
