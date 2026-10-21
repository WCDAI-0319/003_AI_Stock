# 歷史缺價估值與拒單核對

task_id: c1-stale-valuation-audit-20261021
repo: WCDAI-0319/003_AI_Stock
status: PUBLISHED_NOT_ADMITTED
base_sha: 6047fddf76ad3edf5e287214b357cd91b44a5341
decision_source_sha: 6047fddf76ad3edf5e287214b357cd91b44a5341
executor: 原C_AIStock_1；唯一正式Writer／共享資料讀取者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/c1-stale-valuation-audit-20261021/TASK.md
report_path: RESULTS/c1-stale-valuation-audit-20261021/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 固定保存帳本下的估值、報價與拒單核對，涉及帳務和盤前執行；不做新設計或策略搜尋。
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
before_input_blob_sha: a138bdbe669d2c00b1ba5904f610a2cc10c17be4
before_state_blob_sha: d3c011dae528a53f5cbe456d39a30a79f14c7fa8

## 授權與接手

使用者已同意查清歷史缺價影響，並於本對話明確指示「請走回派工 -> 我去 do job 這種模式」。本包由外部GPT發布到GitHub，等待使用者在原Codex輸入do job；不透過Slack、不自行呼叫宿主派工或另開Writer。

前案c1-dual-target-gap-20261021研究已交付且writer_stopped=true，TASK blob26ba16914cb0eb7e597fd1a58cc8e0c1b18d5b68、STATE blobd3c011dae528a53f5cbe456d39a30a79f14c7fa8相符；成果4a310332875fc30e76de20b9d91bb89be08fb6ae，本機221項PASS。前案仍BLOCKED／completion_sha=null：CI39526830534因帳務／額度未啟動，前案TASK／CI_STATUS／原接受INPUT在原發布commit33b449f及本包base保持可追溯，不宣稱已完成或CI通過。

本包是獨立保存檔診斷，無前案雲端CI執行依賴。發布依據為DISPATCH_CONTRACT的「前案已實際交付並停止」；已核固定SHA及停止證據，採non-force conditional publication。本機publication-check目前僅接受COMPLETE/CANCELLED，與上述已交付但CI待補情況有適配缺口；未執行或宣稱該guard PASS，也不授權改guard、偽造前案終態或繞過仍在執行的Writer。若接手時出現新受理／執行或身份衝突，保留證據並停止本包，不重送。

接手僅按README→CURRENT_STATUS→本INPUT／STATE→同TASK核對。使用者do job後由原Writer確認自身與最新版本、同task去重，先同步真實接受INPUT blob、RUNNING及TASK（純接手可skip ci），再做診斷；不要退回只檢查前案CI。

## 固定範圍：一次讀取、三個相依步驟

1. 定位原保存資料並核身份。從RESEARCH_INDEX與既有35bps／X_local ledger index、receipt及DATA/local/paths.json定位2017–2025三F0／三X_local與0050；只讀既存行情panel、holdings、orders、daily_account、必要Controller／Planner紀錄。原始資料及002遞迴唯讀，無檔即回精確缺口，不抓新價、不重建cache。
2. 一位處理者共用讀取，先核risk_quota6/F0（151.591241倍）兩日：2023-05-25 carry/NAV93.2703688%、50持倉皆stale、8票0成交；2025-02-06 carry/NAV46.6149838%。逐股列市值／權重、最後有效報價日、連續缺價觀察數／自然日、恢復日與價格、當日及恢復後首個觀察日委託status與拒單理由，對照0050及日曆metadata。不能只由日級stale歸零認定全部股票報價已恢復，須逐股核。補七帳戶全期stale日數、峰值及日期、>20%／>50%日數、最長持續、期末殘留與缺價相關拒單簡表，已有統計直接引用。對少數高占比事件區分市場休市／標的停牌或公司行動／來源缺漏／其他，無證即UNKNOWN。原92.1649%來自10bps舊整合候選，與本包35bps峰值分列。
3. 根據保存價值流與程式讀碼，區分估值延後反映、實際有證據的拒單／後續交易路徑改變，以及無反事實帳戶就無法識別的收益影響。核最後舊價與恢復價如何入NAV；不將carry占比當損失比例、不把期末無殘留當零影響，也不因同引擎0050同日缺價就宣稱公平或無偏。沒有重播則不能量化「修正後倍數」，保持原KPI並寫清結論界線。

單一相依資料流程，預設原Writer單線完成；不按檔案／候選拆多位讀者。既有Planner規則仍適用；只有出現可獨立驗收、無重複原帳本讀取的實質子工作才評估原生外派，不為展示增加helper或固定第二審批。主Agent維持L3，不默默升級；唯一配置Jev略過，未知實際runtime／tokens記UNKNOWN。

## 產物、驗證與停止

允許寫入僅本TASK／REPORT與必要精簡證據表，以及本包STATE／CURRENT_STATUS／RESEARCH_INDEX當前導航。一次性抽取程式／日誌放忽略DATA/local；不新增正式引擎或可重用功能。不覆寫舊帳戶、原行情、FREEZE、舊TASK／報告、前案CI紀錄及已發布INPUT，不改SPEC、ROADMAP、治理、workflow、權限、帳務或外部服務。

交付一份短REPORT、候選×缺價／恢復／拒單簡表及必要逐股事件證據；綁來源path/hash與核對方式。只驗來源身份、逐股→日級carry金額／NAV比例、日期／status及彙總一致性；復用未受影響驗證，不重跑221項全測。新診斷為保存檔的描述性核對，不認證舊引擎或實盤績效。

零策略simulation／account replay／feature build／新2026資料／補價／參數掃描；不刪缺價日算美化KPI，不開反事實實驗，不改策略／Champion。不觸發或重試Actions；純文件交付可skip ci，本次保存產物本地核對與前案雲端CI待補分開，不冒稱雲端PASS。若必須修改正式程式、重播或補raw才能答，交精確缺口及最小建議後停止。

原Writer完成來源／一致性核對後正常non-force commit/push、保存同TASK真實終態與停止事實，只回使用者本對話：結論、主要證據、尚未知、成果SHA。若缺資料則BLOCKED並保留已完成核對。不通知Slack、不自開下一研究。
