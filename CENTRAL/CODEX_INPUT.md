# CODEX_INPUT — 成本導向唯一等級與Planner外派落實
task_id: cost-aware-agent-routing-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 1a0afe996411643425417c315bff6bd02c6bf0e2
executor: 原 C_AIStock_1 Codex，唯一正式Writer
authorization: 使用者23:21授權成本選路/主Agent建議/Planner外派；23:36定稿5自動＋Astra XH需Codex建議及user同意；23:40明確確認本Job未啟動，授權同task合併替換後一起派；23:43要求將治理修復優先級與模型對應補入同一份尚未啟動派工
delivery: 原Codex對話Do job；不走Slack
predecessor: governance-routing-handoff-20261016 COMPLETE／writer_stopped=true；source0bb3b670adaa2eed924e5e8e556716559444fef9／CI38922814709 PASS

## 目標與啟動
承接剛完成治理，不覆寫前案INPUT/TASK或重新驗整條已成功鏈路。先依新規讀定本INPUT，實質修改前push同TASK/RUNNING/accepted_input_blob_sha/時間，之後本INPUT固定；正式工作只沿唯一TASK。
本輪落實唯一工作等級表、主Agent建議與成本/依賴導向外派。不是換主Agent熱切模型，不做策略研究/回測或改Candidate/Champion/FREEZE/002。增量讀README/CURRENT/INPUT/STATE/本TASK，必要原REPORT、DISPATCH_CONTRACT、runtime/skill policy、execution-planner、dispatch/packet/相關tests。

## 最終唯一對應：5個自動配置＋1個封印配置
本節為使用者23:36最終定稿，完整取代先前Sol Low及Astra Medium受限的草案。分類是工作適配而非跨模型能力排名；Sol固定gpt-6.1-sol，不退回gpt-6-sol。
| 工作分類 | 唯一profile | 模型/effort | 使用權限 |
|---|---|---|---|
| L1 明確抽取/定位/格式整理/逐項對照，無新邏輯判斷 | LUNA_HIGH | gpt-6-luna / high | automatic=true |
| L2 一般實作/測試/固定方法分析/小範圍修補 | SOL_MEDIUM | gpt-6.1-sol / medium | automatic=true |
| L3 帳務/PIT/成交/交割/買力、重要研究實作與驗證 | SOL_HIGH | gpt-6.1-sol / high | automatic=true |
| L4 範圍已定位、既有一般方法不足、需要深入技術推理的複雜debug | SOL_XHIGH | gpt-6.1-sol / xhigh | automatic=true，記升級理由 |
| L5 模糊需求/新架構或研究設計/衝突證據及重大取捨 | ASTRA_MEDIUM | gpt-6-astra / medium | automatic=true，記選用理由 |
| L6 最高難度、其他適配方案仍不足的跨層問題 | ASTRA_XHIGH | gpt-6-astra / xhigh | automatic=false，封印 |
每個子任務恰好一個分類/profile，不保留A或B範圍，不因task kind標research/code就全套High。L4重點是已定位的深入技術問題；L5重點是未定義清楚的方向與取捨，不能混成單一直線高低順位。有混合責任先按可驗收邊界拆工作；無法拆則主Agent依主要未解風險選唯一分類並記理由，不偷偷啟動多模型同算。
ASTRA_MEDIUM本次已由使用者明確同意自動使用，更新原Astra一律受限的矛盾條文，但只限本表授權；ASTRA_XHIGH仍嚴格封印。Codex欲用XH須先給具體問題、已嘗試方案/不足、預期交付及可得成本資訊，由使用者明確同意本次具體scope才解封；Jev、profile override、工具、helper或曾經的其他同意不得自行解封/擴scope/永久放行。未同意前只保留建議，不能先派後報，亦不得假報已用XH。延用最小現有user-choice機制，不建立新審批鏈。
SOL_LOW取消常態路由，Luna Low/Medium、Astra High、Max/Pro等亦不列新任務常態eligible；舊profile/歷史receipt保留原模型/effort語意，必要相容讀取不能將舊profile暗轉成新配置。受限項仍受原授權規則約束，不加Max/Pro。請求與實際觀測分開。
本輪採用5自動＋1封印的規範/工具/相關測試，不作六模型live benchmark；日後依實測品質/成本判斷是否另提適配修正，不在執行中追改本INPUT。

## 治理修正：優先級與模型配置分開，兩者都必填
治理按行為影響而非副檔名判斷；改文件若改了授權/狀態/外派規則，仍屬重要行為變更。每個治理工作包附fix_priority、work_class/profile及理由，同一TASK保存，不另建分級平台。
| fix_priority | 判斷 | 執行範圍 |
|---|---|---|
| 必修 | 可能誤寫/越權/重複執行/遺失成果/虛報狀態，或本輪使用者明示要落實的規則 | 本輪授權內優先完成 |
| 順手修 | 同一修改範圍內確能減Token/CI或提升可讀/維護，無新增策略/授權語意 | 必修後最小順帶完成 |
| 暫不修 | 純形式整齊或無具體收益的重構/新平台 | 只列理由，不為本輪擴scope |
| 治理工作分類 | 唯一配置 |
|---|---|
| 錯字/連結/格式，完全不改規則語意 | L1 LUNA_HIGH |
| 已核准規則的局部落實、一般工具與測試修改，不涉及高影響邊界 | L2 SOL_MEDIUM |
| INPUT保護/接手狀態/授權/寫入權責/外派邊界/相容性 | L3 SOL_HIGH |
| 範圍已定位但難解的競態/狀態錯亂/跨層故障 | L4 SOL_XHIGH，記升級理由 |
| 治理架構需重新設計、規則矛盾或重大取捨尚未定案 | L5 ASTRA_MEDIUM，記選用理由 |
| 前述適配方案仍不足的最高難度治理問題 | L6 ASTRA_XHIGH，先建議、user同意該scope才解封 |
優先級不等於模型難度：必修錯字仍可L1；高影響規則不能因文書形式降L1；架構重構即使L5能力適合，未授權/無收益也不自行做。
本輪核心涉及模型自動權限與外派判斷邊界，定為「必修／L3 SOL_HIGH主Agent」，取代前稿主Agent L2建議；整理/定位與局部已定案修改可分別外派L1/L2，遵守既定OR觸發/安全依賴/唯一Writer。不要把清楚已核准映射的實作自動升到Astra重設架構。
驗收至少有具體例子確認優先級與profile獨立、文件規則變更不誤判為格式、受限ASTRA_XHIGH仍不可自動派出；優先沿用既有分類/packet測試作最小擴充，不增加鏡像測試或全模型live。

## 每次派工同時給主Agent等級建議
INPUT/同TASK既有schema最小補recommended_main_profile/model/effort、原因與任務分類；主Agent角色是協調/規劃/整合，與各子任務等級分開。主Agent建議取決於需要親自處理的判斷，不按全部子任務最高級機械套用；高難子任務可給適任外派agent處理，主Agent核驗整合仍需勝任。
本任務建議主Agent L3 SOL_HIGH（本輪涉及模型權限、INPUT/狀態與外派邊界的治理相容性）；若現行主Agent實際固定SOL_HIGH，記此為已觀測請求/宿主限制，不要求重啟換人或熱切，原Writer續做。新的建議不等於當前宿主已切換，observed仍需證據。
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
