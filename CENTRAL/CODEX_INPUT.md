# CODEX_INPUT — L級單一映射收斂與低重讀驗收
task_id: level-reference-consolidation-20261017
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 10910195d5d076fc42e2f1de42769847464ef571
executor: 原 C_AIStock_1 Codex；唯一正式Writer
authorization: 使用者2026-10-17 00:09「Read and redispatch」，承接23:46～23:50對L級間接引用/單一映射/Token低重讀的明示要求
fix_priority: 必修
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 等級權限與映射更新相容性；按現行runtime唯一映射解析，不在派工再複製模型名稱
delivery: 原Codex對話Do job，不走Slack
predecessor: cost-aware-agent-routing-20261016 COMPLETE／writer_stopped=true；成果ef6b60c32ae235bd6bd4e91894d30a46fda027e0／CI38928567433 PASS，TASK/STATE已核

## 增量範圍與先受理
先README/CURRENT/INPUT/STATE/同TASK，必要DISPATCH_CONTRACT、AI_RUNTIME_LEVELS/SKILL_ROUTING_POLICY、execution-planner、dispatch與精確相關tests；接受原INPUT blob後，依現行規範先push RUNNING/初始TASK，再實質修改。本INPUT發布後固定。
前案已交付唯一映射/priority與class/OR外派/依賴與scope保護，148tests、1新Luna＋1舊Sol真回收整合、source CI PASS。不重做上述研究/原生smoke，不推翻正結果。前案profile/model/effort與root/helper tokens UNKNOWN的觀測限制保持，不假稱本輪能靠JSON認證宿主。
只做最後討論增量；無策略研究/回測/候選/Champion/FREEZE/002修改，無新模型benchmark或Jev API。

## 1 先核已有能力，只修真缺口
目前AI_RUNTIME_LEVELS schema2已具work_classes L1～L6→profile→model/effort、governance_impacts→L級；SKILL_ROUTING_POLICY kind只選Skills。這部分通過Read，不重新設計或另建levels registry。
原003等級映射與002原LEVEL_n間接設計精神一致，但不搬002鎖/ACK/權限鏈/來源口徑；002至多參考已知設計，本輪無需整樹讀002。
檢查治理規則、Planner與route guard是否仍以具體模型/profile名稱作工作分級/封印/授權判斷，還是僅歷史快照/輸出欄位。快照不可當錯誤清除。用最小引用清單及依賴定位，無差異者列已滿足，不為湊成果改格式。

## 2 規則引用L，模型對照只有一處
- 現行規範/Skills/工作類型/主與子建議引用L1～L6；AI_RUNTIME_LEVELS為唯一維護來源，允許既有profile層，不要求為JSON形狀重構。普通治理文件不重複可變模型表；必要可讀展示標「由當前映射解析/交付時快照」，不另作authority。
- 維持使用者已定稿的映射/5自動＋L6封印，不改目前模型/effort值或自動權限。L6封印綁等級語意，不能散落ASTRA_XHIGH字串讓未來換模型失效；其他legacy/manual Max/Pro舊邊界保持。user同意須具體task/subtask/scope與當時解析配置，改映射不可繼承成無限授權；不新增永久解封flag/審批平台。
- 主建議recommended_main_work_class與child work_class為主要意圖；requested profile/model/effort是解析產物/實際請求證據，observed獨立。不為「文件只用L」刪除必要原生呼叫參數或歷史快照。
- 改映射後不能重解歷史TASK/receipt成新配置；歷史accepted INPUT/程式/結果/profile語意原位保留。新派工/恢復既有工作要區別沿已接受快照續作與另有授權的新映射工作，不在執行中自動換配置。

## 3 一次規劃／版本復用，避免過度routing
- Planner對同一批已定義工作一次分類、同級零碎工作合成可驗收包；不每個grep/檔案/小步驟再問模型或Jev。只有任務性質變、證據要求升級/降級或新任務採新映射時才重分類，記原因；INPUT不追改。
- 派工使用一份可辨識的runtime映射快照/指紋，解析主與子級別。必要在同TASK/既有packet留mapping digest與解析結果，使用現有身份欄位最小擴充；不建跨任務快取服務/另一份資料庫。
- 相同任務與相同指紋重用已解析結果；新規則/映射改變必須對新派工失效重解。不要做永不失效的全程序cache。Python多讀一次JSON不是LLM Token本身，除非有證據影響，不為微小磁碟讀取重寫框架或聲稱節省Token。
- 現存agent復用需看當時配置快照與狀態/範圍，不只同L字面；即使L相同但新映射解析配置變了，也不能假稱舊agent已換模型。無更配能力則依原規定處理，不憑請求metadata認證effective。
- 保持可安全並行OR不同所需配置的外派政策、未完成依賴順序/單Writer/唯一計算者；級別意圖與解析後請求的差異清楚留證。不因節省Token另加隱藏否決外派；用批次/最小背景/delta回收控成本。
- Token/成本/cached命中無遙測仍UNKNOWN，不宣稱已省X%。唯一route Jev skip，復用原API證據，不展示呼叫。

## 4 最小證據及交付
驗收以真正可維護性為主：
a. 單一來源fixture只修改某L級映射，新派工主建議/child packet解析皆更新，工作規則不必改；舊快照保持原值。
b. 相同指紋可復用；映射改後新工作不可用舊解析/舊agent假冒新配置；已接受執行快照不暗換。
c. L6在改模型映射後仍封印，無本scope明示同意不自動啟動；legacy/manual不因相容別名被放行。
d. 治理語意只引用L級，實際原生請求/歷史快照仍含足夠model/effort與來源身份；主/子requested與observed不混。
e. 一批工作只分類/準備必要工作包、不逐小動作派工；既有OR/依賴與scope回歸不破壞。
先擴既有適用測試再最小修補，不寫只鏡像程式的多餘測試。若某項已符合，以現有測試/來源證據引用而非再重測整鏈；不重跑148舊項或另派新原生smoke只為展示。必要套件相容門檻按既有規範一次，source一次CI、敘事closure skip、billing阻擋如實記/不加購/不重試。

寫入僅必要CENTRAL/runtime/skill/dispatch/workspace/AGENTS/README/既有execution-planner等治理文件、tools/dispatch及直接相依的小接口/相關tests、新RESULTS/level-reference-consolidation-20261017/唯一TASK/REPORT/compact證據、STATE/CURRENT/ROADMAP/INDEX導航。舊研究/程式/模型凍結及002遞迴唯讀。維持原結構，不新增supervisor/服務/lock/ACK/平行Plan。
原Writer依前案Planner自己切割：預期最多1位適任既有L1唯讀helper批次定位少量可變profile引用，若有安全可並行工作或級別不同則依OR外派；不另做第二輪全治理審查，不重讀面板。主Agent只核必要證據、唯一正式Writer整合；實際helper可用性/模型配置不可更改就依現行規範記真實限制。
REPORT精簡列已滿足項/實際缺口/修改/映射變更fixture證據/歷史快照與封印回歸/剩餘UNKNOWN。本輪做到可Read交付停止；之後回到策略研究的「市場/個股狀態×入場品質×後續退出」仍未啟動，不自行擴成新研究。
