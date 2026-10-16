# CODEX_INPUT — 成本導向唯一等級與Planner外派落實
task_id: cost-aware-agent-routing-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 1a0afe996411643425417c315bff6bd02c6bf0e2
executor: 原 C_AIStock_1 Codex，唯一正式Writer
authorization: 使用者23:21要求納入Token成本、工作唯一對應等級、未來派工附主Agent等級建議；Planner拆工後可無衝突並行或子工作等級不同於主Agent時外派，優先復用既有智慧體
delivery: 原Codex對話Do job；不走Slack
predecessor: governance-routing-handoff-20261016 COMPLETE／writer_stopped=true；source0bb3b670adaa2eed924e5e8e556716559444fef9／CI38922814709 PASS

## 目標與啟動
承接剛完成治理，不覆寫前案INPUT/TASK或重新驗整條已成功鏈路。先依新規讀定本INPUT，實質修改前push同TASK/RUNNING/accepted_input_blob_sha/時間，之後本INPUT固定；正式工作只沿唯一TASK。
本輪落實唯一工作等級表、主Agent建議與成本/依賴導向外派。不是換主Agent熱切模型，不做策略研究/回測或改Candidate/Champion/FREEZE/002。增量讀README/CURRENT/INPUT/STATE/本TASK，必要原REPORT、DISPATCH_CONTRACT、runtime/skill policy、execution-planner、dispatch/packet/相關tests。

## 唯一對應：採六個常態級別，固定模型與effort，不用A或B範圍
以下是針對003成本的任務分類，不是宣稱官方Power六檔的效能排名；Sol保留本repo已使用且宿主可用的gpt-6.1-sol，不退回gpt-6-sol。
L1／LUNA_HIGH：gpt-6-luna high。明確抽取/定位/格式/對照/敘事整理，無新邏輯判斷的工作。
L2／SOL_LOW：gpt-6.1-sol low。已診斷原因與解法、範圍小、低影響的程式/工具修改。
L3／SOL_MEDIUM：gpt-6.1-sol medium。一般獨立實作/測試/有固定方法的分析與成果整理。
L4／SOL_HIGH：gpt-6.1-sol high。PIT/成交/交割/買力/帳務正確性、複雜跨模組debug及重大研究實作/驗證。
L5／ASTRA_MEDIUM：gpt-6-astra medium。歧義高的新架構/研究設計、多來源衝突及高影響取捨。
L6／ASTRA_XHIGH：gpt-6-astra xhigh。既有方法無法解決的最難跨層推理/多假說根因；需具體升級理由。
每個分類恰好一profile；同一task kind可由影響/歧義/已診斷程度細分到唯一級別，不要保留research必定High、code必定High這種粗分法。若資訊不足須先由Planner釐清，不隨機挑模型；既有固定級別明示覆寫須記理由與已授權邊界。舊profile/歷史receipt保持身份，必要相容別名不暗改語意；非六級不列日常自動候選，Max/Pro不新增。
L1～L4自動選用；Astra/受限檔維持既有需使用者決策的權限，不因表格自行擴權。派工須建議L5/L6時記needs_user_decision，不能假稱已啟動或偷偷降級。此次先做L1～L4所需工具與測試，若某一子任務確需受限檔才回報具體決策，不以假設風險中斷一般治理工作。

## 每次派工同時給主Agent等級建議
INPUT/同TASK既有schema最小補recommended_main_profile/model/effort、原因與任務分類；主Agent角色是協調/規劃/整合，與各子任務等級分開。主Agent建議取決於需要親自處理的判斷，不按全部子任務最高級機械套用；高難子任務可給適任外派agent處理，主Agent核驗整合仍需勝任。
本任務建議主Agent L3 SOL_MEDIUM（常規routing/schema/測試治理）；若現行主Agent實際固定SOL_HIGH，記此為已觀測請求/宿主限制，不要求重啟換人或熱切，原Writer續做。新的建議不等於當前宿主已切換，observed仍需證據。
新派工記root recommendation、current requested/observed、每個subtask target profile，格式精簡；不另建registry/看板/多份Plan。

## Planner拆工與外派規則（依使用者OR條件）
每次先復用成果，切成可驗收子任務，標依賴/共享讀取/唯一計算者與write scopes，再給每子工作唯一profile：
- 存在可真正並行、互不衝突的工作，OR子工作建議profile與當前主Agent配置不同，就啟動宿主原生外派；等級不同但有依賴時順序外派，不把必須順序的工作硬並行。
- 同一寫入範圍唯一Writer、共用面板/帳戶唯一計算者；不可為滿足外派條件重複讀取/回測或讓兩agent改同檔。先安排安全的子任務邊界；無法隔離就記原因/重切，不無聲宣稱外派已做。
- 有適任現存agent優先followup活用；確認已閒置/前工作已保存、先前上下文適用、無同範圍修改。若現存agent無法採所需profile，清楚記能否reconfigure；不能拿不符級別agent冒充目標等級。必要才新spawn。
- 同級零碎工作批次成一份scope packet，最小必要背景/精確檔案與預期輸出，回傳摘要＋證據，避免把全歷史fork給每個helper。主Agent不再次完成helper同一工作，只核必要證據。依賴/原生派出/回收/採納沿前案已驗接口。
- 維持預設最多2–3個helper＋coordinator，超過4個總角色須具體理由；本任務預計1位、最多2位獨立唯讀helper即可，不因新表做六檔全live benchmark。不得無視使用者OR條件，另設未授權的「覺得不省就全部自己做」隱藏否決；用合理切割/批次/復用控制開銷。安全/權限/宿主不可用時記具體阻擋而非虛構外派。

## Token成本與唯一選路/Jev交互
優化的是整體成本，不是只看token總數或某模型較便宜：估計root/child輸入（含重讀上下文與可核cache）、輸出/推理、回收/重試成本；不同模型費率/訂閱credits不相同，無資料記UNKNOWN，不拿API價格直接當使用者訂閱實付。若需要數字只讀現行官方來源、綁日期/產品，不抓key/花錢做benchmark。
同TASK比較單線/批次外派的預期讀取量、整合負擔、牆鐘與價格/credit假設；估計與實測分開。推理effort提高不等於品質必然較好；較便宜模型反覆重做亦可能更貴。實際root/helper model/effort/token缺遙測則UNKNOWN，不能宣稱已節省X%。
唯一對應後，同一已分類子任務runtime只有1個合法預設，Jev通常UNIQUE_ROUTE跳過屬預期；不能為了展示Jev重新製造多選項或額外API。保留既有API證據/loader/fallback/不擴權，候選研究仍不由Jev挑。Jev研究建議/其他用途需另授權，本輪不擴用途。
若分類調整是證據支持升級，記原分類/失敗風險/新唯一級別，不讓Jev任意破壞固定映射。宿主agent有效設定（含agent config優先序）須與packet比對，無法讀到只能註明未認證。

## 修改與驗收
可寫CENTRAL/AI_RUNTIME_LEVELS.json、SKILL_ROUTING_POLICY.json、DISPATCH_CONTRACT/WORKSPACE_POLICY必要段、SKILLS/execution-planner/SKILL.md及必要既有routing技能、AGENTS/README必要導航、既有tools/dispatch/packet/helper接口的最小修改和相關tests、本RESULTS/cost-aware-agent-routing-20261016/唯一TASK/REPORT/compact evidence與STATE/CURRENT/ROADMAP/INDEX必要導航。舊策略/來源/帳戶/凍結及研究結果不動，不新增服務/排程/鎖/ACK/審批平台。
必要測試先核：每分類唯一profile/模型/effort、task kind不再粗分、未知/衝突分類不默認高檔、既有受限檔權限、主建議與subtarget分離、兩個OR觸發/有依賴時順序、復用不符profile不冒充、同scope衝突不並行、同級批次減重讀、request/observed分開、唯一route Jev skip。
原生外派只為本任務有價值工作：例如L1唯讀定位/受影響引用清單與L4風險審查在各自安全時點完成；各scope不同，不重做前案整鏈smoke。原Writer單獨改正式檔，helper只讀，派出/回收/採納證據保留。已完成137測試/前案native回收事實直接引用，不重跑研究；只測新影響及必要套件門檻。
沿用先push受理、合理批次提交、本機必要驗證、一次成果source CI，純文件closure skip；帳單阻擋如實記、不加購/重試。REPORT給唯一對應表、主/子建議例、OR觸發/復用實證、預期成本與UNKNOWN、相容舊receipt與剩餘限制。完成治理至可Read決策點停止，不開下一研究。不得將本次「建議main L3」當成已觀測或強制現行主Agent模型。
