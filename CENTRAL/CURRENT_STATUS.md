# 目前主線

2026-10-16。FORWARD.1→RISK→CAPITAL→SELECT共16階段已完成本地交付，待Push與exact-SHA CI。[本輪報告](../RESULTS/c1-forward-risk-capital-select-20261016/REPORT.md)：RISK漸進再進場492.827168×／243.049974×各9/9，較P3+6.11%／+6.95%；CAPITAL僅盤前480.836293×有增益，SELECT無增益。2026 RISK+64.36%／+6.01%反低於P3，不認定真OOS改善。原Champion／FREEZE保持，未跨Job整合。

現行Champion（保持不變）：preopen287.248952倍；settled129.580633倍。局部風控參考：219.652003／108.371222倍。原始FREEZE是MODEL/c1_execution_activation_20261014/FREEZE.json；完整報告與原22帳戶重播receipt在RESULTS/c1_execution_activation_20261014。

2017–2025研究與滾動驗證；2026单年至10/12、186交易日、fresh1m，为已曝光诊断。最大投报按历史选择，未因2026更换winner。15／20／25／30上限已有實測，最後均可沿用實際15票設定；持股數没有15限制。

仍保留的研究／實盤確認問題見 [OPEN_PROBLEMS](OPEN_PROBLEMS.md)；數值與已測原因以主報告為準。

ACTIVE：[c1-forward-risk-capital-select-20261016](../RESULTS/c1-forward-risk-capital-select-20261016/TASK.md) DELIVERY_PENDING_CI；95測試、74新帳戶／150,308日列與package PASS。16階段checkpoint已存；INTEGRATE、FORWARD.2～.5、LIVE、C2/C3保持未執行，無下一派工。

既有研究[c1-p4-walkforward-20261016](../RESULTS/c1-p4-walkforward-20261016/TASK.md) COMPLETE；82項測試、14新帳戶（10完整／4compact）、26,700日列及package PASS。4有限協定×2買力，未重跑舊網格；歷史凍結後5/25bps均9/9，2026不調參，沒有改善2026失分。P1/P2/P3與原FREEZE全部保持，固定入口：[CODEX_INPUT](CODEX_INPUT.md)／[CODEX_JOB_STATE](CODEX_JOB_STATE.md)。

前次治理完成證據保持原檔。Jev 原先缺程序環境 key；現按忽略的本機設定自動唯讀載入既有 TW_Stock/.env，無手動注入，正常入口驗收成功。新 Python 程序可重新讀取設定；桌面 App／OS 重啟及其他服務帳戶尚未實測。上游宿主派工拒絕仍未宣稱已修復。

派工由 tools/dispatch.py 準備唯一 TASK，再使用宿主 Agent 工具；準備不等於受理。實際宿主模型須另記觀測證據，未觀測就記未知。

NEXT／DEFERRED 的工作顺序由 [ROADMAP](ROADMAP.md) 管。未增加 raw 補齊或治理作完成條件。Jev 無可用環境 key 或授權本機來源時採確定性 routing；CI 無本機設定正常 fallback。

新repo的本機入口：CODE/run_c1.py；資料來源DATA/SOURCE_MANIFEST.json，執行輸出DATA/local。舊4.8GiB左右研究、原始資料與cache留在原位，回查HISTORY/LOCAL_EVIDENCE_INDEX.json；勿把早期三候選README當目前主線。
