# Codex Input — 保存證據審查
task_id: c2-saved-evidence-review-20261024
repo: WCDAI-0319/003_AI_Stock
branch: main
executor: C_AIStock_2 / Codey
codex_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
research_source_commit: 332ebe985b527800a156263fb1e5b274c1b7d183
validation_source_commit: e025d387fb6be7a3dbb849b3f4a3e3d99a609d57
validation_closure_commit: d52d779dc7b86ebfbcd68a237a5b3424d6399768
roadmap_path: CENTRAL/ROADMAP.md
roadmap_source_commit: d52d779dc7b86ebfbcd68a237a5b3424d6399768
roadmap_blob_sha: 4d89da13c849be8b55ab86d41f90b912c057ea60
predecessor_task_id: c2-local-validation-20261023
research_rounds_limit: 0
historical_wallets_limit: 0
forward_wallets_limit: 0
report_channel_id: C0C866E6LJF
report_thread_ts: 1792583514.025689

## 目標與固定來源

原 Writer 在自己既有合法範圍讀保存研究及驗證成果，完成 PIT 證據界限、六個保存候選／帳戶的機制映射與採否、最小缺口及下一 roadmap 節點推薦。六個帳戶不能說成六個獨立機制。採本 task_id，不用撤下的 c2-pit-select-evidence-review-20261024。

研究只引上述332ebe9版本的保存數值；本地驗證來源e025d38及收尾d52d779分列。Roadmap以此發布前所核d52d779／blob4d89da13c849be8b55ab86d41f90b912c057ea60為真版本；若讀取時已更新，於TASK記實際讀到的commit/blob與相關差異，不擴範圍或自行改INPUT。原Agent與ClawCommander已選定本次證據審查，並非授權另做研究計算。

## 執行與判斷

沿README／DISPATCH_CONTRACT／WORKSPACE_POLICY、固定INPUT／STATE及同TASK接手。核原C2／最新main／工作目錄，保留無關變更，真受理後由原C2記本次接受blob、時間與新native turn；不得移用46、37或其他回執。維持L3／gpt-6.1-sol high，observed runtime無證據仍UNKNOWN。

只讀必要保存成果，列PIT當時可得時間、修訂／vintage已知與UNKNOWN；不倒填可得性。逐候選列固定基準、已保存扣成本績效／勝年數、目標品質、換股淨價值、穩健性、採納／保留／否定／UNKNOWN與具體理由，標清共同機制、控制／路徑變體及不能獨立視為機制的帳戶。缺保存數值就列缺口，不現算或補造。

保留anchor、X漂移、bridge既有否定結論，不改名重掃，不以曝光2026選規則。有單項正證才建議roadmap節點5必要交互；值得保留且確有穩健性缺口才建議節點6。不足就列精確缺口與最小後續，不能為湊下一單強選題或自行啟動計算。

分列研究證據、本地驗證、遠端CI、上層驗收。前單STATE記266 tests／package exit0與是否實際核讀完整回執分開；只讀既存回執，沒讀到就UNKNOWN，不能把摘要當完整核驗或重跑。遠端CI歷史欠項原樣保留，不以本地PASS冒充CI或全專案完成。

## 硬邊界

研究rounds／historical wallets／forward wallets全部0。零重算、零重驗，不跑tests、package、核帳、模擬、回測、選參；不加資料、不作2026診斷、不重試CI或finalize。不升Champion／LIVE，不改宿主、權限、憑證、模型或研究方法；不啟新Writer，不重送舊request。保存原成果、計數、歷史與CI欠項。

不得替受拒讀取者轉交研究原文、完整回執或私人原始資料；對上只交必要結論、限制與來源引用。若自己合法入口被拒，停該動作並記精確缺口，不換入口／身分繞讀。

## 寫入與交付

只寫RESULTS/c2-saved-evidence-review-20261024/TASK.md、REPORT.md及本單必要CENTRAL/CODEX_JOB_STATE.md；不得修改INPUT、CURRENT_STATUS、ROADMAP、研究原文或其他文件，不增治理檔。TASK保存真受理、來源、採用／UNKNOWN和停止；REPORT整理上述決策表、PIT界限、最小缺口與推薦。普通non-force push／完整讀回，沿現有文件-only [skip ci]做法，不觸發付費或補跑CI，不宣稱closure自身CI PASS。

完成後如實填本單終態／來源／writer_stopped並停止。此單不授權下一輪計算；原Agent收結果、向原ClawCommander交必要結論及來源，總管裁定接續。不要以推薦等同已准入下一單。
