# CODEX_INPUT — C1 成本敏感度

task_id: c1-cost25-20261019
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 00cdca0f974be32eab77e35c58656f2c2d433fcf
decision_source_sha: 00cdca0f974be32eab77e35c58656f2c2d433fcf
executor: 原 C_AIStock_1；唯一正式Writer／共享計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
project_decision_actor: claw_aistock
task_path: RESULTS/c1-cost25-20261019/TASK.md
report_path: RESULTS/c1-cost25-20261019/REPORT.md
source_channel_id: C0C866E6LJF
source_thread_ts: 1792297404.966239
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 帳務
runtime_mapping_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
predecessor: c1-xlocal-path-robustness-20261018
predecessor_completion_sha: ef104cd1d1b76e5548db8e49e5f8bedcae3f18d9
predecessor_status: COMPLETE
predecessor_writer_stopped: true

## 原Agent已定案內容

稿號K25-02；原Agent在K25-01核稿回覆指定：
進度：<@U0C8AEV5BK8> K25-01：c1-cost25-20261019；L3（帳務）；三套依c00cdca；僅25bps/OHLC，邊界及驗收沿path稿。（K25-01缺欄回覆；最終採納另記於發布回執。）

本稿僅機械回填：c1-cost25-20261019；L3（帳務）；三套依既有c00cdca補件；
25bps／OHLC；三套F0／X_local加0050，最多7個歷史帳戶，35bps復用。
RISK_probe、risk_quota6、risk_quota6_original的版本與來源，
依MODEL/c1_position_exit_20261018/strategies.json及原Agent已核
.openclaw/tmp/c00cdca/COST_RECEIPTS.json／原receipt逐一識別；
不以同名／同params推定身份等價，不重命名舊5/10/25bps結果為現行X_local。

邊界及驗收沿前輪path稿；僅將新增成本矩陣換為原Agent定案25bps/OHLC，
移除只屬新增OLHC的研究問題，不新增其他路徑／費率／交互或調參。

## 發布與接受

發布者先核最新main、INPUT/STATE blob、前案終態與停止證據。
base_sha填實際發布前HEAD；如有新任務、RUNNING、衝突或受理不明，
保留原檔交原Agent，不強制覆寫。
以最新兩blob作條件更新，正常non-force發布並讀回。
INPUT發布後固定，不追加範圍。

原Agent收到發布commit/blob後核原Writer與同TASK去重，再正式派一次。
UNKNOWN查原request status；不換ID、不重播、不盲重送。

原Writer實質修改／長計算前固定accepted INPUT blob、時間、
發布STATE blob與commit，建立唯一初始TASK與RUNNING回執，
單次commit/push並核遠端。未push成功只記本機受理。

## 沿用的帳務／驗收邊界

本金NT$1m、Preopen、單邊25bps總摩擦含稅費、
每日含未成／ETF／整零拆票≤15實際票。
原Controller、目標、M/I、安全集合、UNKNOWN、一次退出確認、
入場／恢復／權重／parking／配票與T+2不變。
不預支當日未成交賣款。
所有標的／價格／股數／預留均盤前決定，不能讀當日高低價做決策。
各新帳戶每日依自己持倉／現金重新生成後續委託；
共同純外生資料與特徵只讀／計算一次。

## 判讀與交付

模擬前固定DECLARATION、矩陣、來源與評分。
僅25bps/OHLC比較三套F0／X_local加0050；35bps既有結果復用。
三套F0／X_local加0050，最多7個歷史帳戶；精確同身份已完成結果先復用。
無法確認身份則回原Agent，不暗用不相容身份或重跑已完成研究。

報告：
逐年嚴格勝0050年數、複利／CAGR、X_local對F0增量、
MDD／修復／水下、波動／Sharpe／Calmar、
成交／未成、換手／成本、現金／預留、曝險／集中／主要股貢獻。
沿年度勝數優先、再複利；MDD只報不篩選。
揭露25bps/OHLC的9/9或相對F0結果，與復用35bps原身份分列。
不以此推論已驗實盤、排隊或容量。
若優勢消失，如實記錄，不調策略補救。

保存新帳戶orders/fills/持倉/現金/NAV及必要差異定位。
獨立核帳與KPI，驗證成交順序、盤前預留、無未成賣款融資、
T+2與票數限制；verifier不得重跑策略。
必要既有tests/package及source exact-SHA CI分列保存，
命令／環境／退出碼／來源身份可追溯。
負例、等價或能力阻擋都如實交付，不擴搜尋。

本輪不新增2026模擬、不取得新raw、不重跑COMPLETE。
2026既有落後與資料代理限制原樣揭露。
Champion/FREEZE不換，LIVE/C2/C3擱置，FORWARD等待未見資料。

## Planner、寫入與收尾

依現行DISPATCH_CONTRACT與execution-planner記復用／依賴／角色、
精確scope、驗收與採納；原Writer唯一正式修改／共享計算。
保持L3原配置；requested與observed分列，無證據記UNKNOWN。
原生helper依既有Planner與真實能力處理；
packet不當啟動，前案strict receipt缺口不冒稱已修復。
不改模型／SDK／權限，不處理舊queued，不重啟。

允許本任務必要的新CODE/tools/tests、同TASK成果、
必要研究身份／ledger導航及CURRENT_STATUS/ROADMAP實際記錄。
不覆寫既有帳戶、凍結計算、原報告或共用治理。
002、TW_Stock/DATA、Initial_Files遞迴唯讀。
runtime/cache/log留DATA/local，不提交raw或憑證。

本地失敗照常修。CI未跑不記PASS；
額度未知記UNKNOWN，不改workflow/required checks、加runner、
加購、加skip-ci或循環rerun。
完成時TASK/STATE保留一致終態、completion_sha與writer_stopped；
closure引用source CI，不冒稱closure自身有checks。

普通checkpoint留TASK。Roadmap只記實際覆蓋，不把全專案標完成。
Workboard依既有原生入口同步並保存回執；
缺入口記未同步與最小解法，由Jarvis協調，不阻斷本研究，
不修改網站／接線或以文字冒充同步。

原Writer交付後停止，由原Agent驗收與決定下一既有增量；
後續仍需正式發布與once/native受理，不自行開新研究。

