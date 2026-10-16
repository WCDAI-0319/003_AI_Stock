# CODEX_INPUT — 003治理＋Planner流程規劃／外派routing落實
task_id: governance-routing-handoff-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 7eba4cb4ad3cbb6a788163af8b762d4986c546f0
executor: 原 C_AIStock_1 Codex，唯一正式Writer
authorization: 使用者22:50授權治理落實；23:00明確確認「我還沒派，把這兩段合起來一起派」，授權開工前合併同一task
delivery: 原Codex對話Do job；不走Slack
predecessor: c1-buy-fill-wallet-20261016 COMPLETE／原Writer停止；47cc8614f00b7893a645819b3b18cb9570941b4c／CI38915049036 PASS

## 目的與範圍
一次完成已暴露的治理缺口，保持薄派工、不重建002治理。僅治理/選路工具/必要測試及實際外派核驗，不做新策略研究、不改候選/Champion/FREEZE、不重跑舊帳戶。
增量讀README→CURRENT_STATUS→本INPUT/STATE→同一TASK，必要DISPATCH_CONTRACT/WORKSPACE_POLICY/AGENTS、AI_RUNTIME_LEVELS/SKILL_ROUTING_POLICY、tools/dispatch.py/jev_adapter.py及既有測試。精確引用project_structure_20261014 TASK的原生followup_task審查證據、INTEGRATE的JEV_LIVE.json及本輪前案TASK的STATE衝突紀錄。不要重讀價格面板/整樹。

## A 接手與遠端回執：修時點，不造鎖
1. 本任務就實踐：讀定task/input blob後、實質修改或長時間計算前，原Writer把同一STATE更新為RUNNING、native_codex_started=true、accepted_input_blob_sha/受理時間/同一TASK路徑，單次commit/push（純狀態/初始TASK skip CI）。記錄input hash的是已接受原文，不事後套用新版本；詳細checkpoint留原TASK，不每階段push。
2. push失敗/遠端前進不能宣稱遠端已受理：辨識真實衝突，保留本機進度與已接受input身份，不以他人新增範圍重寫原任務。網路/push不可用則明示「本機受理/遠端未同步」，先解決或回報，不能靠舊STATE當安全證明。不新增服務、ACK/lock、授權鏈、輪詢watcher或反覆審批。
3. 完成/中止時發布一次真實狀態與source SHA/必要CI；成果CI與純文件closure區分。read者不得只看STATE中的過期發布敘事，最新實際受理/完成證據須無歧義；狀態摘要不堆歷史矛盾，不刪原TASK證據。

## B 外部GPT發布後不可原地追加
1. 明文規定外部GPT發布前讀STATE/同task證據；RUNNING/INTERRUPTED/狀態不明或使用者已說正在跑一律不覆寫INPUT/STATE。PUBLISHED_NOT_ADMITTED或native=false也不能當「沒在跑」證據。
2. INPUT一經發布即固定，不因還沒有RUNNING回執而追加或更換範圍。新增需求留對話待決策點，不往執行中的兩檔塞附件/補充。只有原Job實際交付且已停止（或使用者明確取消並有停止證據）後，才發布下一個task及新初始STATE；保留前案TASK/成果指標。明示改派需先停舊Writer，不並行寫同範圍。
3. 發布時使用讀到的blob SHA作樂觀衝突檢查；被拒就重讀核對，不盲目重送/merge新授權。既有工具能低成本加「拒絕覆寫已發布/已受理task、拒絕hash變動」的guard就補最小入口/回歸；不建立新派工平台/鎖。外部GitHub connector可繞過本機guard須如實寫明，不能聲稱JSON能約束所有客戶端。
4. 回顧前案：GPT在本機Job執行時重寫INPUT/STATE屬錯誤；原Writer本機RUNNING至發布時才遠端同步導致盲窗。兩側分別修，不推責或把rebase成功當衝突已預防。

## C Planner工作流程最佳化、切割工作與外派routing
Planner不是只有寫步驟。沿既有SKILLS/execution-planner/SKILL.md與主Agent宿主能力，落實以下流程，不另建自動排程平台：
1. 規劃前列已完成/可精確復用成果、剩餘新差異、必要交付與依賴；只讀完成這次決策需要的來源。
2. 比較單線與可行拆法的實際取捨：資料共享/重複讀取、寫入衝突、計算依賴、轉述與整合成本、預期牆鐘時間及Token。估計與實測分開，未知就未知；不杜撰節省百分比。不為形式拆工或只按步驟數派人。
3. 將工作切成可驗收子任務，定義角色、精確輸入/讀寫範圍、依賴、輸出、完成標準與責任；共用資料/回測唯一計算者、同範圍唯一Writer。可並行與必須順序分開。
4. Planner輸出接既有routing（適任既有agent優先、模型/effort/Skills依任務選），再由主Agent真正呼叫宿主；Jev只按下方用途給建議，不代替工作可拆或權限判斷。
5. 子任務回傳後主Agent核交付/證據/問題，記採納/拒絕理由並整合；失敗僅重做必要差異，不重讀整樹/重跑共享研究。Checkpoint變更可在已授權範圍調整方法，擴大目標或讀寫範圍另回使用者決策。
6. 唯一TASK用一張小表保存「步驟/依賴/角色與agent/範圍/交付/選路理由/實際結果」。本輪那一位治理唯讀helper同時驗證Planner→routing→原生派工→回收整合，不再為展示增第二位helper或第二次重複審查。
交付須證明規劃準則/工具介面/主Agent指令有落實，列可程式強制與依賴主Agent/宿主的邊界；不要把技能文字當自動最佳化引擎已完成。

### 外派鏈路與證據
原設計是主Agent判斷工作/選既有適任agent→工具依任務選profile/Skills並準備範圍→宿主原生spawn/followup→實際回執/成果→主Agent整合。保留這一架構；dispatch.py只準備不能啟動屬正確邊界，補主Agent操作承接，不重寫自動supervisor。
- 清楚區分：是否值得外派/角色與讀寫範圍、模型/effort建議、真正宿主啟動、執行成果/觀測模型；route execution_allowed不等於任務權限或已啟動。主Agent/子agent模型與token分開，不要求routing改主Agent模型。
- 外派按依賴/寫入衝突/共享資料/轉述成本評估，不為每任務派人。預設單Writer；可獨立審查才用唯讀helper，復用適任既有agent優先。研究共用帳戶唯一計算者，不分人重算。
- 既有routing輸出若缺role/input scope/output/選路理由/原生agent_id/派出與回收證據，以同TASK或最小既有schema補齊，避免兩份平行registry。請求profile/requested_model與實際observed_model/effort、證據來源分開；native_call成功不代表模型已驗。無法觀測就UNKNOWN，不能用請求值回填實際值。
- 本輪最多1位原生唯讀helper，真正做有價值的獨立審查：主Writer修A/B後，helper核「發布後INPUT保護／遠端狀態盲窗／CI是否誤觸」的指定小diff，不讀面板、不寫Repo、不重算。用實際route配置接到宿主spawn/followup，保存實際API/agent_id/task邊界/返回結論/修正採納及主Agent整合。若復用agent無法改模型，記實際限制，不假稱已切profile。
- 宿主無原生agent功能/拒絕時記BLOCKED_NATIVE及具體缺口；合成測試只能證明準備層，不假造agent_id或本機Python輸出當外派。完成可做部分與清楚能力矩陣，到真實能力決策點回報，不能宣稱整鏈PASS。

## D Jev用途與選路不得混淆
1. 現有真實證據JEV_LIVE是runtime advisory：選SOL_HIGH/ SOL_XHIGH，不是Candidate選擇/智慧體啟動。明示profile跳過是合理的覆寫語意，不粗暴刪除；普通read/status/唯一選項/既有精確結果仍skip。
2. 本輪不要先把所有子任務profile寫死再宣稱Jev有空間；依既有eligible、任務下限與成本/獨立性決定。Jev可協助多個合法外派runtime選項，但agent數/權限/任務可拆由主Agent負責。不是整個主Agent模型熱切換。
3. 若對本輪具體外派runtime仍有真實選路需求，允許一次正常入口Jev live，最多1次/15秒/不重試，摘要不送key/raw/完整帳戶；如固定/唯一/缺key則記原因，復用已成功API證據，不為展示再呼叫。保留合法回覆採用/拒絕、fallback與不擴權測試。
4. 研究Candidate/假說輔助與runtime advisory是不同用途。明文列目前candidate仍由歷史規則/回測程式選，Jev無此已驗證能力；如補研究建議的使用契約，只能在已授權/可證據支持的有限假說內提供可拒絕建議，不能替代回測/選優、憑2026挑winner。本治理任務不啟動這類研究API或候選重選。
5. 報告能力矩陣：確定性route/skills、Jev API、外派決策/原生啟動、回收整合、子agent實際model/effort，各自列PASS/合成證據/UNKNOWN/BLOCKED，禁止用其中一項包裝全鏈已驗證。

## E 最小驗證、寫入與交付
寫入：SKILLS/execution-planner/SKILL.md及必要既有routing技能，CENTRAL/DISPATCH_CONTRACT.md、WORKSPACE_POLICY.md、AI_RUNTIME_LEVELS/SKILL_ROUTING_POLICY必要欄位、AGENTS.md/README必要導航、既有tools/dispatch/jev必要最小修補及相關tests、新RESULTS/governance-routing-handoff-20261016/唯一TASK/REPORT/compact evidence、CURRENT_STATUS/ROADMAP/INDEX/STATE必要導航。不得改策略/engine/舊研究/FREEZE/002。不新增平行知識庫、排程、服務、lock/ACK/approval/preflight鏈，不把治理擴成大平台。
先故障情境再最小修補：發布後未受理也拒改、正在跑/使用者通知優先、hash不符/遠端未同步、已終止前案才能換task、原回執不可覆寫、明示profile/合法adviser/fallback、native已啟動與觀測模型分離。只做針對行為有意義的合成/回歸；文書一致性一次、原生唯讀review一次、Jev按需最多一次，不反覆重測舊API/舊研究。
CI節流成果沿用47cc8614規則，接手與closure純文件skip；本機必要檢查後一次成果source CI，純文件closure不另跑。billing拒跑記真實狀態、不加購/不重試；不為可修文字新增多輪CI。
一份REPORT用「原規定→已修改行為→測試/原生證據→剩餘限制」交付；TASK保留實際時間/已接受INPUT SHA/主要及helper角色/請求與可觀測模型/根與helper token未知分開。提出最少固定接手/發布操作，證明不是只改文字。原Writer直接main完成，合理批次commit/push，交付後停止等Read；不啟動下一策略研究。
