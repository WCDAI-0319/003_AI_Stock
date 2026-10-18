# CODEX_INPUT — C1 X_local 市場／個股狀態條件消融

task_id: c1-xlocal-state-ablation-20261018
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: d12bfe92b5c6b929bd0a59ee12ce8c57cdb050c1
decision_source_sha: d12bfe92b5c6b929bd0a59ee12ce8c57cdb050c1
executor: 原 C_AIStock_1；唯一正式 Writer／共享計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
project_decision_actor: claw_aistock
task_path: RESULTS/c1-xlocal-state-ablation-20261018/TASK.md
report_path: RESULTS/c1-xlocal-state-ablation-20261018/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 已固定的狀態消融設計，涉及退出風險語意、PIT、持倉與完整帳務
runtime_mapping_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
recommended_main_profile: SOL_HIGH
recommended_main_model: gpt-6.1-sol
recommended_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
source_channel_id: C0C866E6LJF
source_thread_ts: 1792297404.966239
owner_decision_at_utc: 2026-10-18T12:19:45Z
predecessor: c1-position-exit-confirmation-20261018
predecessor_completion_sha: 40a35b3be1944c483739bce89d261e431be6fc65
predecessor_status: COMPLETE
predecessor_writer_stopped: true

## 授權與發布邊界

OWNER 已採用原 Agent 提出的 X_local 市場／個股狀態消融，
承接原 003 C1 主線；本任務不是修復 SDK、權限、事件接線或舊 queued。

原 Agent 已依固定成果包驗收前案限定交付。
既有發布者只核契約、前案終態／停止、版本與 scope 衝突，
填機械欄位並作 expected-head、非強制發布及讀回；
不得代選研究或建立初始 TASK／RUNNING。

發布前 main 應核對 base_sha；若 HEAD 或 INPUT／STATE 已變，
先重讀差異。遇新任務、RUNNING、同範圍衝突或受理不明，
保留現況交原 Agent 判斷，不強制覆寫、不自行合併新範圍。

INPUT 發布即固定。正式發布 commit／blob／readback 到位後，
原 Agent 核對原 Writer 與同 TASK 去重，才交原 Codex 一次。
PUBLISHED_NOT_ADMITTED／native=false 不是宿主無執行者的證明。
UNKNOWN 先查原 request status，不換 ID、不重播、不盲重送。

## 前案證據與本輪問題

前案三 probe 的 X_local 歷史均 9/9 勝同成本0050：
RISK_probe 159.875662倍；
risk_quota6 168.739595倍；
risk_quota6_original 164.861510倍。
2026 已曝光單年診斷均較各自F0與0050差，沒有反選。

前案保留 X_local 研究身份，不替換 Champion／FREEZE。
既有分段、前綴及退出／回補診斷已完成，不重做。
尚未隔離的是：額外市場條件、額外個股條件各自是否有增量，
還是改善主要來自安全集合內的一次退出確認。

本輪承接 ROADMAP 第5必要消融／交互判讀及第6候選穩健性。
只回答上述有界問題，不擴張狀態分類器、入場或風控設計。

## 精確復用

沿前案 DECLARATION、HISTORICAL_FREEZE、來源／輸入hash、
原硬guard trace、Controller、Planner、成交及交割引擎。
F0／X_global／完整X_local／0050按精確身份引用；
既有F1、M/I/MI、原研究與前案六個新帳戶保持原身份，不重跑。

接手先列復用清單、receipt/hash與本輪新差異。
查到精確同設定結果就直接引用，不因新task_id重算。
純外生特徵共用一次；新帳戶各自逐日承接持倉與資金。

## 固定消融設計

三候選：
- RISK_probe
- risk_quota6
- risk_quota6_original

完整對照為前案 X_local：安全集合 S ∧ 額外市場M ∧ 額外個股I。
M／I定義、原確認與歷史來源完全沿前案，不重新挑門檻。

僅新增兩種設定：
1. X_local_without_M：S ∧ I，移除額外市場允許條件。
2. X_local_without_I：S ∧ M，移除額外個股允許條件。

每候選各兩個，最多六個新2017–2025連續歷史帳戶。
不新增同時移除M與I的版本，不加混合／交叉矩陣。
不掃確認期、價位、閾值、年份、股票白名單或狀態子群。

「移除條件」只取消該額外允許布林條件，
不移除原Controller、原core／long袖套中的任何市場／個股硬guard，
也不移除原風險恢復條件。
例如移除額外I，不代表解除原ma60、coverage或動能硬保護。

保留共同資料可用性、日期對齊及UNKNOWN安全處理：
被移除因子為已知但不允許時，該額外否決可被取消；
缺資料、非有限值、風險語意不明、設定不符或原guard UNKNOWN，
仍按原安全fallback退出，不把UNKNOWN當成解除風險。
兩種消融共用與完整X_local一致的有效資料安全邊界。
報告必須明說這是在相同安全／可觀測集合內的條件消融，
不能冒稱測到所有缺資料期間取消濾網的效果。

安全集合沿前案：
該股blocked=false、restore=1且已知；
繼承真正全域risk已知false；
core與240D長袖套原pre-ranking硬guard均通過。
持股無袖套標籤，仍保留原雙袖套保守AND。
原Controller／targets／restore不改；沿原單次decide與trace一致性。
不能為讓消融產生交易而放寬此安全集合。

沿原非0050、實際持股、原目標歸零與首次連續缺席判定。
只保留第一次缺席的一次盤前SELL資格延後；
第二次照原退出，不保證成交。
確認次數、計數重置、硬風險退出優先與UNKNOWN處理均不改。
不把未成賣單當買力，不增加倉位以維持原權重。

若實作無法隔離額外M/I與原硬guard，先最小排錯；
不可消除的混淆則停止該模擬並報精確缺口，不用近似條件代替。

## 歷史固定、選擇與因果界線

新模擬前保存本輪DECLARATION：
兩種規則、有效資料安全集合、來源／對照身份、帳戶上限、
年度評分與停止條件；先固定再計算，不看績效後改定義。

主問題是完整X_local相對消融版的條件增量。
逐候選同時列F0／X_global／完整X_local／兩消融。
採近期既有評分：嚴格勝同成本0050的年度數優先，再比較複利；
平手保留完整X_local，MDD只報不篩選／懲罰／排序。
9/9偏好、70倍目標、限定研究完成分開報告。

只有消融版按上述評分同時優於各自完整X_local及F0，
才可建議保留為新研究候選；否則保留完整X_local，
或如實記錄狀態條件價值未獲支持。
三候選均完整呈現，不要求每套找到不同winner。

完整帳戶差額是固定規則的總效果；
不能將逐單收益或現金流加回原NAV當成獨立因果收益。
不把低現金、高成交率、少SELL直接等同較佳策略。
不聲稱識別純停利／排名退出的經濟原因。

## 共同口徑

本金NT$1,000,000，2017–2025連續帳戶，Preopen。
單邊35bps含稅費總摩擦，一買一賣70bps，不額外疊稅。
0050沿同期間、成本與引擎身份。
盤前只用當時已知資料，一次決定標的／股數／價格／預留。
每日實際BUY／SELL、未成、ETF及整零拆票合計≤15；
不是持倉檔數上限，原內部意圖／quota不改。

入場、加碼、恢復、權重、parking、配票與資金政策保持原樣。
新持倉／現金每日重新生成後續決策，不套用舊未來訂單。
T+2、confirmed買力、已交割現金、應收應付、預留與經濟現金分列；
不預支當日未成交賣款。
PIT、公司行動、缺價、OHLC／venue及容量代理限制沿原身份揭露。

## 交付與驗收

交付：
- 規則／來源／帳戶receipt與復用清單。
- 五種對照的全期及逐年KPI、年度勝數、複利／CAGR、
  MDD／水下與修復、波動／Sharpe／Calmar、
  成交／換手／成本、曝險／現金／集中／主要股票貢獻。
- 額外M/I各自已知允許／已知不允許／UNKNOWN分母；
  實際新增延後、原硬guard與UNKNOWN bypass、第二次缺席、
  SELL未成及後續資金／再進場變化。
- 稀疏／重疊事件、樣本集中與資料有效集合限制。
- 必要分段僅分析已保存新帳戶，不拼接各年最佳；
  原完整X_local已完成的分段／前綴不重算。

每個新帳戶保存逐日orders、fills、持倉、現金、NAV、成本與績效。
新增行為以合成回歸驗證：
只移除指定額外條件、另一條件仍生效、
硬guard／UNKNOWN／第二次缺席不被放寬、
單次Controller狀態、盤前預留與票數限制。
獨立重建股數／公司行動、grossT+2、買力／預留、NAV、
費用、逐年與KPI；verifier不得重跑策略。

全部六個完成或逐項給出可查的具體阻擋才交付。
負例同樣結案；不加第七個歷史帳戶或擴網格找正結果。

## 2026、未見資料與禁止事項

本輪只研究2017–2025，不新增2026模擬。
前案2026只以原身份列為已曝光限制，
不按其結果選擇條件、年份、股票或閾值。
若未來需對新身份新增診斷，由原Agent另作明確增量決策，
不在本任務臨時追加。

不取得新raw、不重跑COMPLETE、不更換Champion／FREEZE；
不恢復LIVE／C2／C3，不啟券商或真資金操作。
FORWARD.2～.5無真正未見資料維持WAITING。
不處理舊驗收queued，不修改OpenClaw／SDK／權限／網站／workflow。

## Planner與模型／原生證據

沿現行DISPATCH_CONTRACT及execution-planner。
在唯一TASK保存復用、新差異、依賴、角色、
精確讀寫範圍、交付／驗收、選路、成本估計與採納理由。
本批維持L3／SOL_HIGH請求，不默默升級或改原配置。
保存task-local runtime_plan／mapping digest及完整請求快照。
requested與observed分列；無宿主證據的模型／推理／token／成本／cache
保持UNKNOWN，不能用映射值冒充觀測值。

原C_AIStock_1唯一正式Writer及共享計算者。
可隔離的唯讀規則／因果核對依Planner安全並行OR配置差異規則，
有依賴則順序；適任既有helper先核配置與狀態再復用。
helper不得寫正式檔或重算帳戶，不為展示多開角色。
packet不是啟動；原生tool／agent／call／receipt／回傳身份需實證。
缺欄位或能力如實記BLOCKED_NATIVE／UNKNOWN，不偽造target，
不把前案helper證據缺口重報為已修復。
原Writer仍須獨立核採納內容，不以helper完成自動判PASS。
Jev不為展示呼叫；L6封印及現有受限配置不變。

## 接手、寫入、Git與CI

原Writer讀README→CURRENT_STATUS→INPUT／STATE→同TASK，
策略工作按需讀MODEL及指定原證據。
核最新遠端、接受固定INPUT blob與發布STATE blob／commit、
原Writer與同task未重複；不接受後加範圍。

實質修改／長計算前，記accepted_at／INPUT身分，
建立唯一初始TASK及STATE RUNNING／native_codex_started=true，
單次commit/push並核遠端head。
push失敗記本機受理／遠端未同步，不報正式遠端受理。

允許本任務必要的新CODE／tools／tests、
RESULTS/c1-xlocal-state-ablation-20261018、
新研究版本身份及必要ledger/index導航、
CURRENT_STATUS／ROADMAP實際進度。
不改共用治理，不覆寫原帳戶／報告／凍結計算；
002、TW_Stock/DATA、Initial_Files遞迴唯讀。
本機輸出／cache／log留DATA/local，raw／憑證不提交。
單線沿既有授權直接main，正常non-force push，不另造治理。

實作／研究、本地驗證、雲端CI分列。
保存精確命令、環境、退出碼、檔案身份與source SHA。
本地失敗照常修；雲端未跑不報PASS。
有實際錯誤才區分minutes／storage／billing／一般測試；
額度無證據記UNKNOWN，不加購、不改required checks／workflow／runner、
不加skip-ci、不循環rerun。
必要既有tests／package與source exact-SHA CI通過才完成相關驗收。
純敘事closure引用source CI，不冒稱closure本身有checks。

完成或中止時TASK／STATE保存一致終態、completion_sha及停止事實。
原Writer停止；本任務不授權自行開下一研究。

## 原Agent驗收、Roadmap與回報

同TASK保留中間決策、requested／observed配置、
實際request／receipt／turn、自然完成及原Agent待驗收邊界。
原Writer不得冒充claw_aistock已採納結果或已決定下一輪。

ROADMAP僅更新本輪消融的實際覆蓋與剩餘限制，
舊COMPLETE不重標未做，也不把整個主線標全完成。
Workboard原生同步仍DEFERRED；保存未同步與原因，
既有TASK／Roadmap文字不冒充原生同步，不修改網站接線。
不新增watcher／registry／假事件或冒充actor。

普通checkpoint留TASK，不逐次通知使用者。
Roadmap推進、真正異常或需取捨時定向Jarvis，回同來源串。
成果完成後交原Agent驗收及決定下一步；
任何後續研究仍須前案停止、新正式發布及原once/native受理流程。
