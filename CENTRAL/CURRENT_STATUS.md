# 目前主線

2026-10-14。既有C1研究已完成，本次工作是整理資料/程式結構並放入003_AI_Stock，沒有新搜尋或改參數。

最大複利主線：preopen287.248952倍；settled129.580633倍。局部風控參考：219.652003／108.371222倍。原始FREEZE是MODEL/c1_execution_activation_20261014/FREEZE.json；完整報告與原22帳戶重播receipt在RESULTS/c1_execution_activation_20261014。

2017–2025研究與滾動驗證；2026单年至10/12、186交易日、fresh1m，为已曝光诊断。最大投报按历史选择，未因2026更换winner。15／20／25／30上限已有實測，最後均可沿用實際15票設定；持股數没有15限制。

仍保留的問題：平均帳面現金22.06%未降低；單股最高52.19%；2024全落後0050；2026主線OHLC勝0050但OLHC落後；合成除權單位、缺價carry、零股代理、銀行日內次序與大額容量尚未實盤認證。

NEXT（未啟動）：如使用者繼續研究，可比較盤前預留配置、集中度或少量中長周期訊號。DEFERRED：擴展C2/C3；現行聚焦C1。未增加raw補齊或治理作完成条件。

新repo的本機入口：CODE/run_c1.py；資料來源DATA/SOURCE_MANIFEST.json，執行輸出DATA/local。舊4.8GiB左右研究、原始資料與cache留在原位，回查HISTORY/LOCAL_EVIDENCE_INDEX.json；勿把早期三候選README當目前主線。
