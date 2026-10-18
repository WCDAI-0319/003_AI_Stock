# CODEX_INPUT — C1 個股風險作用域下的退出確認

task_id: c1-position-exit-confirmation-20261018
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: fd368198b46549cf0910453191a0f75120789867
decision_source_sha: fd368198b46549cf0910453191a0f75120789867
executor: 原 C_AIStock_1 Codex；唯一正式 Writer／共享計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/c1-position-exit-confirmation-20261018/TASK.md
report_path: RESULTS/c1-position-exit-confirmation-20261018/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 既有 C1 主線內隔離個股退出適用範圍，涉及盤前風險語意、持倉、買力與帳務；不另設研究方向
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
owner: U0C8661H88K
project_decision_actor: claw_aistock
predecessor: state-entry-exit-research-20261017
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_completion_sha: 52b9486b8a024bbf75fd84fa82601648155a9970
predecessor_ci_run: 39020644098

## 授權、來源與發布邊界

承接本來源串 OWNER 對「003 既有 C1 已規劃主線接續至現有完成標準」
的授權。本任務由 claw_aistock 決定研究增量；既有發布者僅核對契約、
來源／版本衝突、前案終態與停止證據，計算機械欄位並發布。

來源資料包固定於 decision_source_sha；不是新執行 grant。
base_sha 由發布者填入發布前實際核對的 main，不得假填為發布 commit。
發布者以最新 INPUT／STATE blob 作條件更新；若相較來源版本有新任務、
RUNNING、同範圍衝突或不明受理，保留原檔，交原 Agent 判讀。
不得將本稿合併進已接受的舊 INPUT。

發布後 INPUT 固定。收到正式發布 commit／兩檔 blob 後，原 Agent
另核原 Writer 與同 TASK 受理，才走原 Codex 一次。
PUBLISHED_NOT_ADMITTED／native=false 不代表宿主無執行者。
UNKNOWN 先唯讀核對；不得換 ID、重播或盲重送。

## 選擇理由與精確新差異

前案 REPORT／TASK 已 COMPLETE，20 個新增歷史帳戶均未勝各自 F0。
M／I／MI 入場加價的負結論保持，不重測。
X 在 P3／CAPITAL 有觸發但降低複利；三個 probe 候選因全域
risk_active 在 99.09% 交易日為真，X 未觸發，不能作為個股退出負證據。

本任務承接 ROADMAP：
3 事前市場×個股狀態；
4 條件化持有／退出單機制；
有支持時才進 6 必要穩健性／候選身份。
不因缺少正結果啟動交互矩陣或擴大搜尋。

唯一策略差異：保持原 Controller 風控與所有原目標生成不變，
僅把 X 的額外保守繞過判斷，從「任何股票的全域 risk flag」
改為「該持股的可驗證風險／恢復狀態」。
不得為啟用 X 而解除該股原風控或延後硬風險退出。

## 先做語意與復用核對

讀 README → CURRENT_STATUS → INPUT／STATE → 同 TASK，
策略工作讀 MODEL/LATEST_MODEL；依索引增量讀必要原證據／程式。

先記錄：
1. 前案 F0／X、狀態特徵、原風控來源與 receipt/hash。
2. 該股 blocked／恢復未滿／風險退出是否有盤前可得、可重現的語意。
3. 全域風險、該股風險、目標移除與 UNKNOWN 的區別。
4. 與舊 RISK.2／.5 及前案 X 的規則差異，核對有無精確同配置成果。

若已有精確同配置，復用，不重跑。
若不能可靠辨識該股風控／退出來源，不用名稱或事後價格猜測；
先作最小診斷。無法排除硬風險退出誤延後時，停止新增模擬，
交付具體缺口與可接續位置，交原 Agent 決策。

## 固定歷史設計：X_local

候選只限 RISK_probe、risk_quota6、risk_quota6_original。
P3／CAPITAL 沒有此全域繞過差異，直接引用前案，不重跑。

沿前案 X 的市場 M、個股 I、確認期、UNKNOWN fallback、
非 0050、實際持股及原目標歸零等條件。
只在 M／I 允許、該股已知無風險阻擋／未完成恢復、
且可排除原硬風險退出時，允許第一次連續目標缺席不列 SELL；
第二次照原退出，不保證成交。
UNKNOWN、該股風控或原因無法安全區分時，一律照原退出。
不因其他股票被阻擋而一概繞過 X_local。

保持原選股、權重、入場價、加碼、恢復、parking、配票、
買力與硬風控不變；不為被延後賣單提供買力。
不得沿用原帳戶未來訂單：新持倉／現金需逐日重新決策。

模擬前保存規則、來源、對照與選擇準則的固定身份。
最多三個新增 2017–2025 連續帳戶，每候選一個 X_local。
F0、X_global、F1、0050 和前案 20 帳戶按精確身份引用。
不掃確認期、閾值、價位、年份或任意子群。
本任務不新增入場×退出交互；已有入場因子未勝 F0。

## 共同口徑與判讀

NT$1,000,000；Preopen；2017–2025 連續帳戶。
單邊 35bps 總摩擦含稅費，完整一買一賣 70bps，不重複加稅。
0050 同本金、期間、成本與引擎。
盤前使用當時可得資料一次固定決策；實際 BUY／SELL、
未成、ETF 與整零拆票每日合計 ≤15。
維持原 T+2、預留、資料／公司行動／成交代理與 PIT 限制；
不得預支當日未成交賣款。

近期選優先按嚴格勝同成本 0050 的年度數，再比較複利；
9/9 才可稱符合近期逐年全勝偏好，8/9 不冒稱達標。
MDD 只報，不納入 C1 篩選／懲罰／排序。
不提高成交率或降低現金就推論提高收益。

逐候選比較 F0／X_global／X_local：
全期與逐年、複利／CAGR、勝出年數、MDD／修復／水下時間、
波動／Sharpe／Calmar、委託／成交、換手／成本、現金／預留、
曝險／集中與主要股貢獻。
另列可延後事件分母、實際觸發、風險／UNKNOWN bypass、
退出未成、再進場與資金排擠。
無可靠原因欄位，不稱獲利回吐或排名退出的獨立因果估計。

若沒有候選勝各自 F0，保留 F0 與否定結果並結案；
未觸發記 NOT_ACTIVATED，不記策略有效／無效。

若有支持，僅對值得保留者做必要分段、既有前綴及退出／恢復
配對診斷，優先用已保存帳戶，不拼接各年冠軍。
只有存在具體成本或成交路徑疑慮時，才預先記理由並補最小
敏感度；不得藉敏感度展開搜尋。

## 2026 與未見資料

歷史選擇先固定並保存身份，再做 2026 已曝光單年診斷。
原 F0 獲選則直接引用原結果；新 X_local 被保留才計算對應新帳戶。
fresh1m、截至原資料 2026-10-12、與同成本 0050 分列。
不得用 2026 改規則、挑 winner 或稱真正新 OOS。
不自行取得新資料、恢復 LIVE／C2／C3。

## Planner、配置與唯一 Writer

依 execution-planner 在同 TASK 保存復用／新差異／依賴、
精確讀寫範圍、角色、交付、驗收、選路及採納理由。
原 Writer 唯一寫正式檔、唯一產生共享資料與新帳戶。

同批固定 task-local runtime_plan、mapping digest、
解析請求快照。requested／observed 分開；
未取得宿主配置、token、費用或 cache 證據均記 UNKNOWN。
L3 不默默升級，L6 封印及既有限制不變。

對安全可並行 OR 所需解析配置不同的可驗收子工作，
依契約走原生 packet／spawn 或適任既有 followup；
依賴未完成則等待，不創第二 Writer。
本輪可隔離的唯讀審查為風險語意／因果邊界，不重算帳戶。
缺原生能力記 BLOCKED_NATIVE，不把 packet 或合成結果當外派成功。
Jev 不為展示呼叫，普通唯一選路略過。

## 接手、寫入與交付

實質修改／長計算前，原 Writer 固定 accepted INPUT blob、
時間、發布 commit／STATE blob，在 STATE 記 RUNNING、
native_codex_started=true，建立唯一 TASK，單次 commit/push；
核遠端成功才稱遠端受理。失敗保存本機／遠端差異。

可寫：本任務必要的新 CODE／tools／tests、新研究版本身份、
RESULTS/c1-position-exit-confirmation-20261018、
必要 ledger/index 導航與 CENTRAL 現況／Roadmap 記錄。
既有計算與 FREEZE bytes、原報告／帳戶不改寫。
不修改共用治理、OpenClaw、網站、看板接線或 workflow。
002、TW_Stock/DATA、Initial_Files 遞迴唯讀；
本機輸出留 DATA/local，憑證／raw 不提交。

交付規則與來源身份、完整帳戶、比較與判讀、必要合成回歸、
獨立帳務／KPI 核對、package、source SHA 與必要 exact-SHA CI。
保存精確命令、環境、退出碼與本地／雲端差異。
本地失敗照常修；額度未知記 UNKNOWN，CI 未跑不記 PASS。
不加 skip-ci、停 workflow、改 required checks、加購或循環 rerun。
不為文件重跑研究或反覆完整 audit。

STATE 與 TASK 保存一致 COMPLETE／停止事實／completion_sha。
純敘事 closure 引用 source CI，不冒稱 closure 自身有 checks。

## 主線決策、自然事件與停止點

在既有 TASK／ROADMAP round 記：
本輪選擇理由、已完成／新差異、實際模型／推理或 UNKNOWN、
原 request／native receipt／turn、結果與原 Agent 採納／拒絕、
自然完成事件後的判斷與下一步。
不建立假事件、不冒充 actor、不新增 registry／watcher。

Roadmap 只增量記本輪實際覆蓋，不能把舊 COMPLETE 改成未做，
也不能把所有狀態／退出假說一概標 COMPLETE。
Workboard 原生同步目前 DEFERRED：記未同步與原因，
沿既有可用回報留證，不以文字紀錄冒稱平台已同步，不修改網站。

本任務完成後原 Writer 停止，回原 Agent 驗收。
原 Agent 依本串持續授權判斷下一個既有規劃增量；
須經前案停止、正式新 INPUT／STATE 與 once/native 受理流程，
不由 Writer 自行啟動新研究。

C1 有界研究可以負例、保留原版結案，不需跑遍矩陣。
有支持才做必要交互／整合／穩健性及固定候選身份。
SPEC 70倍目標、近期9/9偏好、研究交付完成分開報告；
未達目標如實記錄，不無限搜尋。
FORWARD.2～.5 無真正未見資料列等待，不冒稱完成；
LIVE／C2／C3 維持 DEFERRED，Champion／FREEZE 不替換。

普通內部 checkpoint 不逐次通知使用者。
Roadmap 推進、真正異常或需取捨才向 Jarvis 定向回報；
所有同任務結果回來源串。超範圍附證據、已試方法與建議方案。
