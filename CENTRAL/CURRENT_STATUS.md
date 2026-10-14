# 目前主線

2026-10-14。既有 C1 研究、003 初次移存、文件合併與精簡派工接線均已完成，沒有新搜尋或改參數。

最大複利主線：preopen287.248952倍；settled129.580633倍。局部風控參考：219.652003／108.371222倍。原始FREEZE是MODEL/c1_execution_activation_20261014/FREEZE.json；完整報告與原22帳戶重播receipt在RESULTS/c1_execution_activation_20261014。

2017–2025研究與滾動驗證；2026单年至10/12、186交易日、fresh1m，为已曝光诊断。最大投报按历史选择，未因2026更换winner。15／20／25／30上限已有實測，最後均可沿用實際15票設定；持股數没有15限制。

仍保留的研究／實盤確認問題見 [OPEN_PROBLEMS](OPEN_PROBLEMS.md)；數值與已測原因以主報告為準。

ACTIVE：無正在執行的研究／治理工作。最近完成：[gov-003-lean-dispatch-jev-20261014](../RESULTS/gov-003-lean-dispatch-jev-20261014/TASK.md)，原 Codex 直接 GO 接續，21 項受影響檢查與最小文件檢查通過，實作已 push 且 CI PASS。固定入口：[CODEX_INPUT](CODEX_INPUT.md)／[CODEX_JOB_STATE](CODEX_JOB_STATE.md)；正文發布與實際受理分開。

前次 [文件合併與派工](../RESULTS/project_structure_20261014/TASK.md) 的檢查與凍結身分驗證可复用，策略未變。本次 Jev 指定 smoke 為 CREDENTIALS_UNAVAILABLE，未發出推論 API，不冒稱 live PASS；原上游宿主派工拒絕未宣稱已修復。

派工由 tools/dispatch.py 準備唯一 TASK，再使用宿主 Agent 工具；準備不等於受理。實際宿主模型須另記觀測證據，未觀測就記未知。

NEXT／DEFERRED 的工作顺序由 [ROADMAP](ROADMAP.md) 管。未增加 raw 補齊或治理作完成條件。Jev 缺程序環境金鑰時採確定性 routing，真實連線認證不冒稱已完成。

新repo的本機入口：CODE/run_c1.py；資料來源DATA/SOURCE_MANIFEST.json，執行輸出DATA/local。舊4.8GiB左右研究、原始資料與cache留在原位，回查HISTORY/LOCAL_EVIDENCE_INDEX.json；勿把早期三候選README當目前主線。
