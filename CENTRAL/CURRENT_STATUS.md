# 目前主線

2026-10-15。C1 P1 盤前買力順位／配票有限研究已完成並發布，成果SHA06b43de、CI PASS。新研究候選preopen378.862398倍、settled164.316636倍；原Champion未替換。詳[新報告](../RESULTS/c1-p1-capital-order-20261015/REPORT.md)。

現行Champion（保持不變）：preopen287.248952倍；settled129.580633倍。局部風控參考：219.652003／108.371222倍。原始FREEZE是MODEL/c1_execution_activation_20261014/FREEZE.json；完整報告與原22帳戶重播receipt在RESULTS/c1_execution_activation_20261014。

2017–2025研究與滾動驗證；2026单年至10/12、186交易日、fresh1m，为已曝光诊断。最大投报按历史选择，未因2026更换winner。15／20／25／30上限已有實測，最後均可沿用實際15票設定；持股數没有15限制。

仍保留的研究／實盤確認問題見 [OPEN_PROBLEMS](OPEN_PROBLEMS.md)；數值與已測原因以主報告為準。

ACTIVE：無；[c1-p1-capital-order-20261015](../RESULTS/c1-p1-capital-order-20261015/TASK.md) COMPLETE，61項檢查與exact-SHA CI PASS，24新帳戶核對通過。歷史平均現金只小幅下降、追蹤誤差與回撤／集中度增加；2024 preopen未改善。2026已曝光診斷新preopen+90.65%、settled+14.21%，兩者不混用，沒有按2026改規則。固定入口：[CODEX_INPUT](CODEX_INPUT.md)／[CODEX_JOB_STATE](CODEX_JOB_STATE.md)。

前次治理完成證據保持原檔。Jev 原先缺程序環境 key；現按忽略的本機設定自動唯讀載入既有 TW_Stock/.env，無手動注入，正常入口驗收成功。新 Python 程序可重新讀取設定；桌面 App／OS 重啟及其他服務帳戶尚未實測。上游宿主派工拒絕仍未宣稱已修復。

派工由 tools/dispatch.py 準備唯一 TASK，再使用宿主 Agent 工具；準備不等於受理。實際宿主模型須另記觀測證據，未觀測就記未知。

NEXT／DEFERRED 的工作顺序由 [ROADMAP](ROADMAP.md) 管。未增加 raw 補齊或治理作完成條件。Jev 無可用環境 key 或授權本機來源時採確定性 routing；CI 無本機設定正常 fallback。

新repo的本機入口：CODE/run_c1.py；資料來源DATA/SOURCE_MANIFEST.json，執行輸出DATA/local。舊4.8GiB左右研究、原始資料與cache留在原位，回查HISTORY/LOCAL_EVIDENCE_INDEX.json；勿把早期三候選README當目前主線。
