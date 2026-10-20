# CODEX_INPUT — 治理修整工作文件發布

task_id: governance-simplification-20261020
repo: WCDAI-0319/003_AI_Stock
branch: main
status: PUBLISHED_NOT_ADMITTED
publication_status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
base_sha: a5e040f2922e12505933528c62c97af1a49f3ef1
publication_base_sha: a5e040f2922e12505933528c62c97af1a49f3ef1
decision_source_sha: a5e040f2922e12505933528c62c97af1a49f3ef1
executor: 原C_AIStock_1；唯一正式Writer
codex_session: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/governance-simplification-20261020/TASK.md
report_path: RESULTS/governance-simplification-20261020/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 原主Agent維持既有default L3／上級指定；本次僅發布，實作前按文件核最新證據，不變更模型政策。
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
source_thread_id: 01a156fe-0477-7df3-a08e-7d8486dacfd5
publication_reference: project-publication:de36c5d094f29668fbcf8d2b466497468fa2a5e3cb23ba36be586a4443eae441
source_document_sha256: 7bcc36025bcfc34ba4915a298388085824821543c96e1901e5ef5ff7a44030ae
source_document_bytes: 26692
before_input_blob_sha: d6c3cbd4e5b031293cd4bdb64aa01b206f477a63
before_state_blob_sha: bf3ae7a812f7ddc985e5d0ff9ffd30f0bf24bbe5

## 本次發布範圍與停止點

本次僅發布CENTRAL/CODEX_INPUT.md與CENTRAL/CODEX_JOB_STATE.md，沒有受理、治理實作、派工、研究、回測或續跑舊任務；不建立TASK／RUNNING／鎖、Writer、分支、worktree或新Codex工作。既有任務GO按來源文件保留，不由本次發布擴權。

原工作文件在下方完整逐byte嵌入，source_document_sha256與bytes綁定；正文第三節「必要修正對照」的優先序亦原文保留。這是未執行的工作內容，沒有啟用ClawCommander、變更回報路由、模型、全域設定、Gateway或Workboard。

原Writer未來受理須依既有契約核當時最新版本、唯一Writer／未提交修改及接受身分，才開始實作；本次立即停止，不自動受理或續做。已完成前案保持COMPLETE／停止；完整歷史與成果見原TASK／REPORT及固定父提交，不改寫其bytes或驗收事實。

## 原工作文件全文

<!-- SOURCE_DOCUMENT_BEGIN sha256=7bcc36025bcfc34ba4915a298388085824821543c96e1901e5ef5ff7a44030ae bytes=26692 -->
````text
一、目的、執行者與來源
執行者：各原專案 Agent；003 為 AIStock Agent，原 Codex 唯一 Writer 為 01a1318f-191d-71e2-aab7-52a5f0f6d9f2。
目標是修通「真實增量完成→Agent 正確接球並讀 repo→研究／結果判斷→下一個已授權增量或待決策」，同時落實 AIStock 治理文件、工具適配與責任精簡。縮短文書不能刪掉實際護欄或完整執行細節。
repo：WCDAI-0319/003_AI_Stock。
來源：libfile_cd1e340b254081918f9f0bbbb5723806，003_Governance_Review_Simplification_20261019.txt；核對 commit a5e040f2922e12505933528c62c97af1a49f3ef1。附錄保留完整來源原文、具體文件責任、流程、模型、Jev、成本、CI 及固定 commit 證據連結。
來源是 2026-10-19 基於該 commit 的唯讀檢討，不是已部署規則或新執行授權。實作前核最新 repo、分支、狀態與授權，不能把舊觀測當此刻已確定。

二、已核問題與先行核對
- 來源觀測 STATE 已 COMPLETE 卻仍有 publication_status=PUBLISHED_NOT_ADMITTED／尚未受理敘事；CURRENT_STATUS 留過期「原 Agent 待驗收」。先核最新是否仍存在，再改目前視圖；歷史快照不能改寫成當時已驗收。
- tools/dispatch.py 的 integrate_subtask 曾要求 native followup target 欄位，宿主回傳不符而出現 NATIVE_RESPONSE_IDENTITY_MISMATCH。這是待核的工具適配問題，不能造欄位或每輪重做研究補證。
- 派工／模型／OR／L6規則散在多份文件，INPUT 附錄、導航與結案正文重複。來源 81,151 bytes、INPUT 486 行／約77%附錄等數字只代表該版本文件量，不是 token 實測。
- 既有 BUSY、seq96 生命週期、真分支與是否仍執行必須先核；不清 queue 盲重送，不重跑 COMPLETE，不用空閒作結案依據。
- AIStock round 特規誤套其他專案的共用適配由 01 修改；02 提供專案需要與真事件證據，不雙改共用 plugin。

三、必要修正對照 以本節優先於附錄
1. 原文「不要新增治理總管」及總管僅協助的描述，按恢復既有角色解讀：可恢復既有 ClawCommander，不另造重複角色、registry 或治理框架。專案向上回報時，總管可在既有授權內判斷研究方向、選方案並交回續做，超界才請使用者決策。
2. 原文「新研究方向需相應授權」承認 10/18–19 原 GO：主線內有價值支線可自主研究，不逐輪重問 GO；新增目標或真正超出既有授權才另行決策，不從 COMPLETE 推導無限授權。
3. 分級重點是智慧體外派，主 Agent 保持既有 default L3／上級指定。唯一模型映射是 CENTRAL/AI_RUNTIME_LEVELS.json，L4／L5 按問題類型選擇，不自動調高主模型。既有卡關 debug 升級輪為一次性單一任務，結束回原配置；L6 封印保留。本次不另改模型政策，疑義列決策。
4. 現行核准「可安全並行，OR 子任務配置不同於主 Agent，即外派」，不得以省費否決。原文成本收益改法仍是待決策提案，不可在文字去重時偷換現行規則。
5. 不無故重跑已通過且未受影響的測試／回測，必要驗證保留；不能把精簡解讀成一概禁止合理全測，CI 護欄不關閉，未跑不報 PASS。
6. 專案 round 推進／異常／待決策定向呼叫 ClawCommander，不再 @Jarvis。總管僅將需使用者決策或 Jarvis 獨有能力的事項定向交 Jarvis，普通回合不雙送。ClawCommander 實際 Slack 帳號 ID 尚待核實，不捏造 @ID；原文及 repo 中 Jarvis 字樣保留歷史語境，不採作現行回報路由。
7. 原文問題／數字先核最新再定改動；未重驗不得宣稱現況已確定。原文「必要時最多一位唯讀核對者」不作新硬上限；不設固定第二審批，同範圍單 Writer 保留。
8. Workboard 規格、共用 board／plugin 實作及同步驗收全歸 01；02 只作責任交接，不建立平行帳本或重複修改。
以上是工作文件的適用修正，尚未實際啟用總管、修改路由或執行任務。

四、具體改動與執行步驟
1. 接手與範圍
讀最新分支／HEAD、INPUT 接受身份、STATE、原 Writer／native turn、seq96 與 BUSY 真因、TASK／REPORT、已完成結果和 CI。確認本次新差異與相依項，沿原單 Writer 接續；使用者直接新指示優先，但不能與正在執行者雙派。執行中 INPUT 不覆寫，新格式留下一個合法決策點。

2. 目前狀態與事件
修正目前視圖的 COMPLETE／PUBLISHED_NOT_ADMITTED 矛盾及過期驗收語句，依真實接受／執行／完成／驗收證據更新，不將發布等同受理。機械欄位沿既有消費端保留，不任意改名刪除；歷史發布與交付快照留原任務。完成事件綁 task／input／Writer 身份並去重；retry 操作可減少人工 JSON，但不能刪事件綁定或防重送。

3. 宿主回執適配
依宿主真正提供的呼叫參數、agent 關聯、原生呼叫回執與完成事件建立身份鏈，不強求不存在的 followup target。先確認最新工具實際 schema，再修 tools/dispatch.py integrate_subtask；空回傳、錯身份、缺完成事件與重複事件不能造受理。身份不足明列缺口。共用 plugin 的修正交 01，project repo 適配由原 Writer 改；同檔不可雙 Writer。

4. 文件責任與可讀證據
按附錄完整規則逐檔整理，不只縮字：
- AGENTS.md：短護欄與依工作類型讀取的入口。
- README.md：安裝、操作、導航，不累積歷輪成果或複製整份派工規則。
- CENTRAL/DISPATCH_CONTRACT.md：唯一完整派工／受理／執行／完成／去重／必要外派規則。
- CENTRAL/WORKSPACE_POLICY.md：寫入邊界、Git、資料保存及清理，其他責任引用。
- SKILLS/execution-planner/SKILL.md：復用、工作包、責任與配置、執行、回收的短操作清單；外派細節只在真外派讀，故障細節只在故障時讀。
- CENTRAL/AI_RUNTIME_LEVELS.json：唯一 L 級、模型／effort映射及使用界線。
- CENTRAL/SKILL_ROUTING_POLICY.json：工作類型、Skills、Jev觸發，不另建模型階梯。
- CENTRAL/CODEX_INPUT.md：目標、新差異、範圍、判準、主 Agent 建議級別及理由、必要證據／接受身份。
- CENTRAL/CODEX_JOB_STATE.md：task、status、accepted input、原 Writer／native turn、completion SHA、CI、TASK／REPORT入口。
- RESULTS/<task>/TASK.md：唯一執行紀錄，記接受身份、工作包、checkpoint、工具證據、失敗修復及停止交付。
- RESULTS/<task>/REPORT.md：研究問題、方法、結果、比較、限制、採納／淘汰理由。
- CURRENT_STATUS／ROADMAP／RESEARCH_INDEX：現在／未來順序／歷史入口，短結論加連結，不複製 TASK／REPORT 正文。
同一主題只有一份完整正式規則。完整來源留 repo 可讀路徑＋固定 commit／blob，不依賴別端讀不到的宿主暫存路徑。保留原報告、已接受快照、未知欄位與研究證據，不為整齊重編歷史 ID 或重做所有 receipt。

5. 同一窗口追完整流程
同一任務由同一責任窗口追「定義並發布→原 Writer 接受執行→驗證交付→研究判斷及接續」。正式發布是有權工具執行的動作，不新增常駐 publisher；能力缺口精確交已有權限者一次，由原窗口追到結果。
Writer 核接受版本後先同步 RUNNING／初始 TASK，再連續執行已接受範圍；checkpoint留同TASK，不為小步驟反覆push／重分類／核稿。Planner是程序，review是有需要的工作，不設每輪固定第二審批；helper只承接可驗收獨立工作包，由主Agent整合。

6. 模型、Jev與成本
沿附錄 L1–L6 完整映射及第三節修正；每批一次分類與解析快照，不逐 grep／逐檔重 routing，不將最高子任務級別機械套給主 Agent。
Jev 唯一合法配置就跳過，不為展示而呼叫；不替代權限、拆工數或研究 winner 決策，也不新增一層必經模型。主配置變更依既有授權，文字建議不能宣稱已實際切換。
成本看主 Agent、helper、背景重讀、回收、重做整體；無遙測集中記一次 UNKNOWN，不為填欄阻斷研究。少重算或文件變短不能宣稱 LLM 省多少 token，OR收益提案未批准仍不改現行規則。

7. 測試、研究與 CI
必要測試／研究帳務／KPI按影響執行，核成果 SHA 的 CI。保留決策當時資訊、共同成本／成交假設、帳務、PIT及既有核驗；2026 已曝光不可說成全新樣本外，固定當次 INPUT 成本基準，不混用不同 bps 冒稱策略進步。
保留現有 paths-ignore、並行取消、pip cache、10分鐘上限與 required checks。額度／帳務受阻可在已授權獨立 Codex 環境繼續本地實作測試，保存命令、環境、結果及 SHA，雲端 CI 列待補，不報 PASS、不繞檢查；不自動加購、加預算、改 repo 可見性或加 runner。
源碼 CI 已過且純敘事收尾可引用既有證據，沒有缺陷不重做整個研究。研究成果提交與 Champion／FREEZE 正式採用分開。

8. 完成、接球與回報
原 Writer 交 TASK／REPORT／STATE及成果SHA後停止，由原專案Agent讀repo驗收與決定已授權接續。需向上回報定向呼叫 ClawCommander，由總管在授權內選研究方案並交回續做；真正超界才決策。
普通內部往返不通知；round推進／異常／待決策聊天 ≤100字／3行，附結果、阻礙及下一步，完整文件不受此字數限制。回報身份未核實時列缺口，不猜Slack ID、不改送Jarvis、不雙送。總管僅升交需使用者決策或Jarvis獨有能力的事項。

五、驗收標準
實際結果待執行，不用文件已改代表流程已通。
- 最新狀態只呈現真實現況，發布／受理／執行／完成／驗收可分辨；歷史快照不被改寫，機械消費端相容。
- 宿主回執正向可接受真身份；反向錯身份、空回傳、缺事件、重複事件不造證據、不盲重送，結果可回溯至原 task／input／Writer。
- 一主題一正式規則；完整來源與commit可讀，INPUT／導航無重複大段，必留護欄未被去重刪掉。
- 主 Agent／外派配置沿既有授權，必要debug結束回原配置、L6仍封印；OR收益提案未被偷改成規則；無假model/token/CI證據。
- 用下一次自然真增量驗「完成→正確Agent接球讀repo→判斷→下一輪或待決策」，ClawCommander正確接收上報且普通回合不雙送Jarvis；不重跑COMPLETE製造閉環。沒有真增量就分列隔離測試已驗與自然端到端待驗。
- Workboard只交接01所需事件／版本，不在02重做看板實作或另列平行權威。

六、失敗處理與交付
發現缺陷只重做受影響範圍與必要驗證；按既有retry／debug處理，不無限重試。新目標、權限、身份、模型政策或OR條件待決策時，附證據、已試方法、選項及推薦，暫停相依項；已授權且無衝突工作續做。缺權限不得換actor繞過。
交付最新核對分支／SHA、逐檔修改及唯一責任對照、狀態修正前後、宿主身份／正反測試、TASK／REPORT／STATE及CI、模型與研究必要證據、ClawCommander回報路徑、下一步或待決策選項。明列已驗、待真增量、待授權、未完成，不寫假測試結果。

附錄 來源原文全文
來源 Library：libfile_cd1e340b254081918f9f0bbbb5723806
來源檔名：003_Governance_Review_Simplification_20261019.txt
來源原文；基於 a5e040f2922e12505933528c62c97af1a49f3ef1 版本，前述必要修正對照優先，非已部署。
下方保留原文件全文；其中 Jarvis、治理總管、授權、模型、外派及測試描述，均按前方修正適用，不當成新現行路由或已部署成果。

【來源原文開始】
003_AI_Stock 整體治理檢討與精簡方案
日期：2026-10-19（台灣時間）
範圍：WCDAI-0319/003_AI_Stock
核對版本：a5e040f2922e12505933528c62c97af1a49f3ef1
文件性質：唯讀檢討及建議方案，供討論與後續實作。
本文件不是新治理入口、執行授權或已部署規則；不取代現有契約，不修改執行中INPUT。
本次沒有修改Repo、派送新任務或更動模型配置。

一、結論：文字、責任切割與執行架構都有膨脹

003仍有值得保留的護欄，但「精簡派工」已逐輪加入細節，造成：
1. 相同規則散寫於多份文件，每次接手要重新閱讀、比對。
2. 同一任務拆成製稿、核稿、最終採用、發布、受理、執行、驗收及收尾；部分事實需要分辨，卻不需要各自成為人工交接關卡。
3. 發布者、協調者、Project Agent、主Agent、helper與驗收者的名稱交錯。能力差異被當成角色分層，導致工作反覆轉交。
4. 狀態、核稿歷史、執行紀錄、研究結論在多處重述，既浪費閱讀，也容易留下相互矛盾的現況。
5. routing及回執證明越來越細，但實際模型、Token與費用仍UNKNOWN；增加欄位不等於增加可靠性。

判斷原則：保留能防止真實錯誤的檢查；合併重複表達、交接及查核。不能只把文字縮短，卻保留同樣繁複的流程。

二、已確認的問題及優先級

【必修：狀態容易誤讀】
最新STATE已COMPLETE，仍保留publication_status=PUBLISHED_NOT_ADMITTED及「尚未受理」發布敘事。程式部分以header讀取，但人及LLM仍要解釋衝突。
CURRENT_STATUS也保留多輪「原Agent待驗收」；後案控制檔卻已引用前案採納。
建議：目前視圖只呈現目前狀態；歷史發布／交付快照保留於原任務，不為修現況改寫歷史證據。

【必修：原生回執適配不符】
tools/dispatch.py的integrate_subtask要求followup回傳含target；近期多輪工具回傳為空，持續出現NATIVE_RESPONSE_IDENTITY_MISMATCH。
主Agent雖有收到helper最終發現，仍須自行補足來源核對。
建議：依宿主真正提供的呼叫參數、agent關聯及完成事件建立證據；不要求宿主不存在的回傳欄位。身份無法確認仍明列缺口，不造值、不刪防重送保護。
這是工具適配缺口，不是每輪都應重做的研究步驟；本輪只提出修正方向，尚未驗證實作。

【高優先順手修：規則多份重述】
發布固定、先RUNNING、OR外派、映射快照及L6封印，重複出現在AGENTS、README、WORKSPACE_POLICY、DISPATCH_CONTRACT與Planner。
建議：每個主題只有一份完整規則，其他文件只留短摘要或引用。不要新增「治理總管」或另一份中央registry解決重複問題。

【高優先順手修：必讀入口及核稿附錄過重】
核對的README、AGENTS、CURRENT_STATUS、INPUT、STATE、DISPATCH_CONTRACT、WORKSPACE_POLICY及Planner合計81,151 bytes，尚未包含同TASK內容。
最新INPUT有486行；以字元計約77%位於發布身份／來源／採用附錄區。
核稿附錄包含：原Agent決定、採用版本、來源hash、舊程式片段與診斷摘要。本來是為了解決跨工具無法讀來源，後來變成常態大包背景。
建議：INPUT只留任務正文及必要接受身份；完整來源留既有任務證據區，使用Repo內可讀路徑＋固定commit／blob引用，不再依賴另一端讀不到的宿主暫存路徑。
上述數字是文件量，不是Token實測，也不是可保證節省比例。

【高優先順手修：導航與結案副本】
CURRENT_STATUS與ROADMAP有3段完全相同長摘要；RESEARCH_INDEX又記KPI、CI與限制，TASK／REPORT再各自重述。
建議：完整結論及證據各寫一次；導航只保留一句結論與連結，避免每輪人工同步五份結案正文。

【需決策：外派OR條件】
目前規則是「可安全並行，OR子任務所需配置不同於主Agent，即外派」，且禁止以省費否決。
這符合先前使用者核定，但與降低總Token存在取捨：能並行不代表工作量足以抵銷背景與回收成本。
建議討論是否改為：先合成可驗收工作包，再評估外派的品質、時間或成本收益；不同配置的小步驟先合包，避免逐項派送。
此項屬政策修改，不能混入文字去重偷偷更改。

【暫不修】
不為整齊重編全部歷史ID、重做所有receipt、重建研究框架，或為展示Jev／AI routing新增模型競賽及回測。
CI已有paths-ignore、並行取消、pip cache與10分鐘上限，現階段不是優先重構對象。

三、架構收斂：三種責任，避免多層接球

建議的責任，而非要求新增三個Agent：

1. 決策責任
使用者決定目標、重大取捨與L6授權；GPT或Project Agent可在既有授權內分析、提出建議。不是每個小任務都必須經GPT重新核稿。

2. 協調責任
同一任務指定一個窗口，負責內容確認、正式發布、派給正確原Codex、追蹤、驗收及接續。
Project Agent掌握本專案判斷；Jarvis／總管只在能力缺口或跨專案協調時協助，不與Project Agent各維護另一份任務。
正式發布是「有權工具執行的動作」，不必永久新增一個發布者角色。若當前Agent沒有能力，精確交給已有權限者一次，由原窗口追到底，避免「請正式發布者處理」卻沒有人承接。
本文件不假定Jarvis或其他角色現有權限已改變。

3. 執行責任
原Codex負責程式、研究、必要測試及成果提交；同範圍一位正式Writer，共用資料一位計算者。
Planner是主Agent的規劃程序，不必是一個額外常駐Agent；reviewer是需要時的工作，不是每輪必經角色。
helper只對可驗收的獨立工作包負責，結果由主Agent整合，不另開治理或重複讀完整歷史。

需要分辨但不需各自設關卡的事實：
「已發布、已受理、在執行、已完成、已驗收」不能混稱。
這些可作同一任務的簡短欄位／事件，不必每一項都多一份文件、一次人工核准或一輪Slack來回。

四、文件責任：每種內容只維護一份

AGENTS.md
只放不可違反的短護欄及按工作類型讀取的入口，不重述完整契約。

README.md
安裝、操作與導航；不累積歷輪成果，也不複製完整派工規則。

CENTRAL/DISPATCH_CONTRACT.md
唯一完整派工規則：發布／受理／執行／完成／去重／必要外派關係。

CENTRAL/WORKSPACE_POLICY.md
只管寫入邊界、Git、資料保存與清理。派工、runtime及故障流程引用其責任文件，不重述。

SKILLS/execution-planner/SKILL.md
短操作清單：復用→工作包→責任與配置→執行→回收。不重新定義發布權、模型授權或全部宿主schema。
只有真正外派才讀外派適配細節；只有故障才讀故障情境。

CENTRAL/AI_RUNTIME_LEVELS.json
唯一L級至模型／effort映射及使用界線。

CENTRAL/SKILL_ROUTING_POLICY.json
工作類型至Skills及Jev觸發；不建立另一套模型能力階梯。

CENTRAL/CODEX_INPUT.md
固定任務正文：目標、新差異、範圍、完成判準、主Agent建議級別及理由、必要證據引用。
不內嵌整包舊報告、程式摘錄與全部核稿對話。

CENTRAL/CODEX_JOB_STATE.md
目前任務的短指標：task、status、accepted input身份、原Writer／native turn、completion SHA、CI及TASK／REPORT入口。
當前欄位不能同時聲稱未受理與已完成。機械欄位依既有消費端保留，不任意改名刪除。

RESULTS/<task>/TASK.md
唯一執行紀錄：接受身份、小型工作包表、目前checkpoint、必要工具證據／驗證位置、最終停止與交付。
只記變更、失敗及修復差異；不反覆抄寫全部禁止事項或整段CI JSON。

RESULTS/<task>/REPORT.md
研究問題、方法、結果、比較、限制及採納／淘汰理由。讀者不必讀工具流水帳才能理解結論。

CURRENT_STATUS／ROADMAP／RESEARCH_INDEX
分別只管現在／未來順序／歷史入口。不複製TASK或REPORT正文。
後案已取得的前案驗收資訊應由目前視圖正確引用；保留原交付當時快照，不回寫假冒當時已驗收。

五、最小派工與收尾流程

常態只需三段工作，不新增審批鏈：

A. 定義並發布
核已有結果、差異、授權、Writer狀態與去重；固定一份INPUT，版本保護發布。
決策確認與正式發布可由同一責任窗口完成；只有需求或權限真的未定才另問使用者。

B. 接受並執行
原Writer核對接受版本，先同步RUNNING／初始TASK，再依範圍連續執行。
中途checkpoint留同TASK，不為小步驟不斷push／重新分類／核稿。
不更動已接受範圍；新增目標留下一決策點。

C. 驗證並交付
執行必要測試與研究帳務／KPI核對；核成果SHA的CI。
TASK保存交付證據，STATE更新目前狀態，REPORT呈現結果；導航只更新短引用。
原Agent驗收的是交付是否符合範圍，不應預設再跑一遍所有測試或回測。發現實際缺陷才重做受影響部分。
Writer停止後，在已授權範圍內由原窗口決定接續；新研究方向仍需相應授權，不由COMPLETE自動推導。

建議刪掉的常態文書：
逐輪宣告所有「沒有做什麼」；重複貼model／token UNKNOWN長段；多份文件複製CI整包JSON；重述每個故障的全套處理歷史。
改為一次列明適用限制；後續只記差異、例外或新增證據。

六、AI routing、Jev及成本

保留已定稿唯一映射：
L1＝GPT-6 Luna High：明確抽取、定位、整理、逐項對照。
L2＝GPT-6.1 Sol Medium：一般實作、測試、固定方法分析。
L3＝GPT-6.1 Sol High：帳務、PIT、成交／交割、買力、重要邊界。
L4＝GPT-6.1 Sol Extra High：問題已定位，一般方法不足的深入技術除錯，記具體理由。
L5＝GPT-6 Astra Medium：方向不明、新架構、衝突證據與重大取捨，記具體理由。
L6＝GPT-6 Astra Extra High：封印；Codex提出理由後，經使用者同意該範圍及配置才啟用。

L4／L5是問題類型，不是任務一大就逐級升高。主Agent不機械取所有子工作的最高級。
每批一次分類、保留解析快照；不逐grep、逐檔案重新routing。
主配置變更按既有任務限制處理；不以文字建議冒稱已實際切換。

Jev：唯一合法配置就跳過，不為展示呼叫。不承擔權限、拆工數或研究winner決策；若要擴角色，應先討論收益，不新增一層必經模型。

Token節省看整體：主Agent＋helper＋背景重讀＋回收＋重做。
資料／回測復用能證明少重算，不能直接宣稱LLM省多少Token。
宿主沒有用量或模型遙測時，集中記一次UNKNOWN；不要每份導航文件再長篇解釋，也不要為填滿遙測欄位阻斷研究。

七、必留護欄與GitHub Actions風險

必留：
單一Writer、可追溯的接受版本、執行中不覆寫INPUT、同任務不盲重送、已完成成果精確復用、L6封印、不造受理／模型／CI證據。
研究仍保留決策當時資訊、共同成本／成交假設、帳務與KPI核驗；2026已曝光不能冒充全新樣本外。
研究成果提交與正式Champion／FREEZE採用分開。

Actions：
沿現有文件略過規則；成果程式／模型／帳戶證據仍作必要CI，不以治理瘦身之名停用。
額度／帳務受阻，獨立Codex環境可繼續實作及本地測試，保存命令、環境、結果與SHA；雲端CI列待補，不能報PASS或繞過required checks。
不自動加購、提高預算、改Repo可見性或新增runner。
源碼CI已通過，純敘事收尾引用該證據即可，不再為同一結論重跑研究。
成本基準由當次INPUT固定；不得把不同bps結果混作策略進步。

八、落實順序與驗收，不再疊新治理

先做不改語意的精簡：
合併規則責任、縮短必讀入口、把附錄改為固定來源引用、收斂目前狀態、停止導航複製正文。
舊INPUT、已接受快照、原報告及研究證據不覆寫；新格式用於下一個合法決策點。

再處理有行為影響的兩項：
1. 宿主回執適配：修真正缺口並做針對性正反測試。
2. OR外派條件：先由使用者決定是否納入工作包收益判斷，未決定前沿現行規則。

驗收只看實際行為：
同一任務無重複Writer／重算／重送；能找到唯一現況與完整證據；相同欄位不互相矛盾；下一次真任務可完整承接交付。
不得為證明瘦身新增專用registry、watcher、全面審查或大批回測。Token無遙測就只報文件量及流程步驟差，不能虛報節省率。

分工建議：
本次文件檢討採單線。後續精簡也優先原Writer單線，因修改多份共用治理文件、彼此高度耦合，拆多個Writer容易產生權責衝突與重複閱讀。必要時最多一位唯讀核對者，針對實際權責或相容性疑點，不設固定第二次審批。

證據入口（均固定於本次核對版本）
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/AGENTS.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/CENTRAL/DISPATCH_CONTRACT.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/CENTRAL/WORKSPACE_POLICY.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/SKILLS/execution-planner/SKILL.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/CENTRAL/CODEX_INPUT.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/CENTRAL/CODEX_JOB_STATE.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/CENTRAL/CURRENT_STATUS.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/CENTRAL/ROADMAP.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/RESULTS/RESEARCH_INDEX.md
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/tools/dispatch.py#L463-L507
https://github.com/WCDAI-0319/003_AI_Stock/blob/a5e040f2922e12505933528c62c97af1a49f3ef1/.github/workflows/checks.yml
````
<!-- SOURCE_DOCUMENT_END -->
