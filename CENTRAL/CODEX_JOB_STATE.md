# CODEX_JOB_STATE — 唯一派工狀態

task_id: c1-buy-fill-wallet-20261016
input_path: CENTRAL/CODEX_INPUT.md
input_blob_sha: 20995bb48b3a8062ee4a7d98f40be5d68fd4c88a
dispatch_commit: 0f0c56e8eab2637bb317457954cef6cf050f3183
dispatch_base_main: 39fe5206402fa23ab390365782471f427cb3c9a1
status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
executor: 原 C_AIStock_1 Codex；唯一Writer／價格與帳務計算者；原對話Do job，不走Slack
report_path: RESULTS/c1-buy-fill-wallet-20261016/REPORT.md（受理後由原Codex建立）
task_path: RESULTS/c1-buy-fill-wallet-20261016/TASK.md（受理後建立）
completion_sha: NONE
ci_result: NOT_RUN_FOR_TASK

使用者2026-10-16 21:48「Go 做到下一個決策點」授權本輪完整帳戶研究。五固定Preopen候選，原35bps基準精確復用；新增IDEAL只放寬合格BUY限價未觸、F1首次建倉1.00，按原獲利／出場／風控規則逐日重算同一帳戶。2017–2025歷史最多10新情境；固定方案後2026至10/12相同最多10新情境只診斷。單邊35bps、實際≤15票、9/9勝同成本0050優先再複利。必要新adapter／完整新帳戶／獨立核對／main發布／exact-SHA CI連續完成。
停止點＝完整績效與瓶頸歸因交付，讓使用者決定後續調買法、資金、訊號或出場；不自行跑M/I/MI、牛熊分類、H2、新價位／出場網格、下一研究，不改Champion/FREEZE、不啟動LIVE/FORWARD/C2/C3。原Writer單線；Jev按policy按需。已發布不等於原宿主受理或執行，需原Codex對話Do job。

## 前案完成保留
- c1-roadmap-refresh-20261016 COMPLETE；成果d95e84934b3cc4a11df4289be2289cffa994a80c／CI38907714801 PASS；ROADMAP已為全專案市場狀態驅動策略。實際回執見RESULTS/c1-roadmap-refresh-20261016/TASK.md及本輪派工base提交的舊STATE。本次授權只啟動上述第一研究節點，其他規劃保持PLANNED/DEFERRED。
- c1-buy-fill-rootcause-20261016 COMPLETE；成果7c9e9c083fe9e929fedf40a12d658cb827501588／CI38900926034 PASS；原REPORT/TASK/VERIFIED身份保持。
- c1-preopen-35bps-candidates-20261016 COMPLETE；成果8af323b2ff37cdb7b886579e7e427dd13f40703c／CI38881309260 PASS；五候選8/9，原基準直接復用。
