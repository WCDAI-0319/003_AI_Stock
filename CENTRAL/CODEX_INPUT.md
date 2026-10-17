# CODEX_INPUT — 狀態 × 入場品質 × 退出研究
task_id: state-entry-exit-research-20261017
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: ab131570d58fa09fc9993d73b34e2279557cd93c
executor: 原 C_AIStock_1 Codex；唯一正式Writer
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 方向已定，既有框架內的實作、因果診斷與驗證；不得默默升級
runtime_mapping_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
recommended_main_profile: SOL_HIGH
recommended_main_model: gpt-6.1-sol
recommended_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
delivery: 原Slack研究串承接，正式送入原Codex一次；僅native receipt證明啟動
source_channel_id: C0C866E6LJF
source_thread_ts: 1792198501.564309
source_supplement_ts: 1792221496.115919
predecessor: level-reference-consolidation-20261017 COMPLETE／writer_stopped=true；成果ec6052cefcd3aed9ba793d2f99c353ec0966f71b／CI38932130368 PASS；原TASK及STATE停止證據一致

## 發布及受理邊界

本INPUT合併原研究來源與發布前既有Actions補充，不新增研究範圍。以上profile/model/effort為本次映射快照解析的建議，非宿主已觀測配置。原Writer承接前仍須核對最新遠端、同範圍任務及原native狀態；若已有受理、RUNNING、同檔衝突或狀態不明，不覆寫／不重送／不另開Writer。PUBLISHED_NOT_ADMITTED與native=false不是無執行者的證明。

依CENTRAL/DISPATCH_CONTRACT.md：發布後內容固定；原Codex接受原INPUT blob，讀README→CURRENT_STATUS→INPUT／STATE→同TASK，實質修改／長計算前單次commit/push RUNNING／native_codex_started=true與初始TASK並核遠端head。接受SHA、時間、受理commit與原生receipt由實際受理者記錄，不預填。共用治理若需變更留後續增量，不擴張本任務。

## 原研究來源全文
Slack channel C0C866E6LJF，message/thread 1792198501.564309；作者 WCDAI（U0C8661H88K）。

<@U0C96D2Q1PE|Agent_AIStock> *GO｜003 下一輪研究：狀態 × 入場品質 × 退出*
TASK：`state-entry-exit-research-20261017`。使用者已授權本次研究並要求改回 Slack 直接派工；本訊息為任務來源。僅限 `WCDAI-0319/003_AI_Stock`，交原 `C_AIStock_1`／Codex thread `01a1318f-191d-71e2-aab7-52a5f0f6d9f2` 單一 Writer 承接。

*主 Agent 建議 L3（目前 GPT-6.1 Sol High）*：方向已定，本輪主要為既有框架內的實作、因果診斷與驗證，不因研究題目大而用 L5。使用者正在檢討自動選級，本次先按 L3 承接；遇需改變主 Agent 配置，先回報具體原因，本次不得默默升級。L6封印不變。

先核對最新遠端 CURRENT_STATUS／CODEX_INPUT／STATE／研究交付與原 native 狀態，確認前案 level-reference-consolidation-20261017 已結束及 Writer 閒置。若已有同範圍任務就沿用，勿另建重複研究；若 RUNNING 或同檔衝突，保留原 INPUT 並排隊，不覆寫。依既有 DISPATCH_CONTRACT 將本訊息承接成正式任務，再正式送入原 Codex 一次；只以 native receipt 證明啟動，結果不明不重送。

*研究範圍*
1. 復用003最新已驗證 baseline、candidate、成交與現金診斷，先列既有證據與未解缺口，避免重跑已完成研究。
2. 研究「市場／個股狀態 × 入場品質 × 後續退出」交互作用；優先釐清掛單未成交、現金閒置、追價成本與退出機制如何共同影響各 candidate。區分訊號未入選、資金／配額限制、委託未成交與主動留現，勿把全部現金視為拖累。
3. 沿用003現有候選與成本口徑，先做必要單因素對照，再做有限交叉矩陣；每個candidate可有不同執行策略，須附可驗證依據，不以提高成交率直接推論提高報酬。若需比較成本情境，清楚標示單邊／來回及是否含稅，勿重複計入。
4. 2017–2025作研究，2026僅保留驗證／診斷，不用來反覆選參；遵守既有PIT、盤前決策、持倉與每日委託／action限制，不做年份特例。正式Champion／FREEZE依既有規則，未獲相應授權不替換。
*Planner與交付*
按現行L級映射與已驗收Planner規則一次切成可驗收工作包；共享資料／計算只做一次，同檔不並行修改。建議最多2位適任既有helper，僅在可獨立驗收且能降低總成本時使用，coordinator統整交叉結果；不為展示外派或跑模型比較另增計算。
交付：原因拆解與交叉矩陣、各candidate策略及2017–2025逐年／總複利／CAGR／MDD／成交率／平均現金／換手與成本比較、2026獨立結果、建議採納或保留理由、必要驗證與SHA／CI。無法取得的遙測標UNKNOWN，不虛報Token節省。
沿用既有工具與治理，不修改OpenClaw／Workboard接線、不重做治理。連續完成至驗證、commit、push及回收。Slack本串僅回已啟動／已結束／卡關＋必要摘要；細節留同一TASK。

## 發布前既有Actions補充全文
同Slack thread，message 1792221496.115919；作者 WCDAI（U0C8661H88K）。

<@U0C96D2Q1PE|Agent_AIStock> *GO next｜接續原任務，納入 GitHub Actions 額度風險*
使用者本次再次授權透過Slack接續派工。沿用 `state-entry-exit-research-20261017`、003 repo與原Codex單一Writer；主Agent仍建議L3，不默默升級。原串最後回報DESKTOP_UNAVAILABLE，尚未正式派工；現在先查一次目前宿主／Writer／native receipt。若已受理則接續同一任務，未受理且Writer閒置才正式送出一次；若仍不可達，回精確阻塞，不盲目重送、不另開Writer。原研究範圍與驗收要求沿用。

*本次新增的Actions風險處理，併入同一TASK執行計畫與交付：*
1. 先利用可取得的帳務資訊或實際workflow錯誤，區分運算分鐘、artifact／cache儲存、預算／付款與一般測試失敗；無權讀額度就明列未知，不把失敗一律當額度不足。
2. 雲端Actions因額度／帳務受阻時，原Codex獨立環境可繼續研究、實作及可在本地重現的既有測試／package驗證。保存精確命令、環境、退出碼、結果與對應commit SHA；標示本地與雲端驗證範圍差異。本地失敗照常修正，不以額度為由略過。
3. 交付分開記錄「實作／研究完成」「本地驗證結果」「雲端CI狀態」。CI未跑就記額度阻擋／待補，不報PASS；依賴雲端CI的整體驗收不報完成。既有required checks／Champion／FREEZE／部署門檻照守，不繞過。
4. 可在既有權限及分支規則允許下commit／push保存成果。額度阻擋不循環rerun；避免為單一小步驟反覆push或重跑完整研究，同一交付批次做必要驗證。不要自行新增skip-ci、停用workflow或修改required checks。
5. 額度恢復後，對最後交付SHA補必要雲端CI，核對通過後才補齊驗收；原環境無法重現的雲端檢查明列待補，不重跑已保存且有效的研究計算。
6. 不自動加購、提高預算、升級GitHub方案、變更repo可見性或新增self-hosted runner；需要付費時，提出最小選項與費用再交使用者決策。
本補充是原任務的執行／驗證方式，不擴張策略研究。若原INPUT已受理或RUNNING，保留原內容與接受快照，依現行合法補充承接方式記錄；不要覆寫執行中INPUT或另建重複任務。若必須修改共用治理文件，列後續增量，避免與現行治理Writer衝突。
請在本串回「已啟動／已接續／卡關」及實際native證據；Slack送達不等於Codex啟動。
