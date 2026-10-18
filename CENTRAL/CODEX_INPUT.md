# CODEX_INPUT — C1 X_local 成交路徑穩健性

task_id: c1-xlocal-path-robustness-20261018
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 55ca9b975823e935f371e8ae4c1896f314a6994a
decision_source_sha: 55ca9b975823e935f371e8ae4c1896f314a6994a
executor: 原 C_AIStock_1；唯一正式Writer／共享計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
project_decision_actor: claw_aistock
task_path: RESULTS/c1-xlocal-path-robustness-20261018/TASK.md
report_path: RESULTS/c1-xlocal-path-robustness-20261018/REPORT.md
source_channel_id: C0C866E6LJF
source_thread_ts: 1792297404.966239
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 固定候選的成交順序／預留／交割敏感度，不新增策略設計
runtime_mapping_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
predecessor: c1-xlocal-state-ablation-20261018
predecessor_completion_sha: 99767b9e34a46042182d7f48789d2bab88b6049a
predecessor_status: COMPLETE
predecessor_writer_stopped: true

## 授權與決策

承接原串既有C1自主研究授權與使用者要求持續研究。
原Agent已驗收前案六消融；保留完整X_local，不擴消融網格。
FORWARD等待真正未見資料，不能據此停止其他可執行的既有C1增量。

本任務承接ROADMAP第6：候選成交路徑穩健性。
原研究以OHLC簡化成交；尚需核實新X_local相對F0的優勢，
是否依賴高低價先後順序。這是執行代理敏感度，不是新選股目標，
也不以2026結果調整退出規則。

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

## 復用與先行核實

復用三probe的F0、完整X_local、同成本0050，
以及原來源、DECLARATION、原硬guard與帳務證據。
前案消融、原OHLC帳戶、既有成本／路徑成果不得重算。

先核：
1. 已發布候選與帳戶的真實path身份，不只看參數名稱。
2. 既有引擎是否支持OLHC，以及path如何影響實際成交／資金時序。
3. 是否已有精確同來源、設定、成本、策略與path的結果。
4. 策略是否在現有執行假設下對path實際不敏感。

精確已有則引用。
若可由原程式語意與針對性合成案例證明兩path等價，
交付等價範圍／限制，不為湊六帳戶重算。
若引擎不能忠實表達OLHC，不把改label當模擬；
交具體能力缺口，由原Agent判斷，不擴建新引擎。

## 固定矩陣與不變條件

三候選：
RISK_probe、risk_quota6、risk_quota6_original。

每候選固定F0與完整X_local兩個策略。
OHLC精確引用；僅對尚無精確成果的OLHC新增歷史帳戶，
最多3×2＝6個2017–2025連續帳戶。

唯一情境差異為既有引擎的日內OHLC／OLHC路徑。
不按日或股票選較佳路徑，不把較佳path採納為可交易策略。
不掃價格、確認期、閾值、成本或年份，不新增消融／交互。

本金NT$1m、Preopen、單邊35bps總摩擦含稅費、
每日含未成／ETF／整零拆票≤15實際票。
原Controller、目標、M/I、安全集合、UNKNOWN、一次退出確認、
入場／恢復／權重／parking／配票與T+2不變。
不預支當日未成交賣款。
所有標的／價格／股數／預留均盤前決定，不能讀當日高低價做決策。
各新帳戶每日依自己持倉／現金重新生成後續委託；
共同純外生資料與特徵只讀／計算一次。

## 判讀與交付

模擬前固定DECLARATION、矩陣、來源與評分。
同path比較X_local對F0；跨path比較固定策略敏感度。
同成本0050如具精確path等價證據則引用，不另造第七帳戶；
否則先回報基準缺口，不暗用不相容身份。

報告：
逐年嚴格勝0050年數、複利／CAGR、X_local對F0增量、
MDD／修復／水下、波動／Sharpe／Calmar、
成交／未成、換手／成本、現金／預留、曝險／集中／主要股貢獻。
沿年度勝數優先、再複利；MDD只報不篩選。
揭露9/9或相對F0優勢是否跨兩path保留，
不以兩情境都成功推論已驗實盤、排隊或容量。
若優勢消失，如實標示路徑敏感，不調策略補救。

保存新帳戶orders/fills/持倉/現金/NAV及必要差異定位。
獨立核帳與KPI，驗證成交順序、盤前預留、無未成賣款融資、
T+2與票數限制；verifier不得重跑策略。
合成測試需真的區分path影響，不能只測path字串。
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
