# 待研究問題

完整原因與已測結果在 [C1 主報告](../RESULTS/c1_execution_activation_20261014/REPORT.md) 及 [研究索引](../RESULTS/RESEARCH_INDEX.md)。本檔僅列尚未解決的問題；當前真正卡點另見 CURRENT_STATUS。

| 問題 | 值得新增測試的差異 | 目前處置 |
|---|---|---|
| 平均帳面現金未降低 | 分開預留／未預留買力；P1排序已測但現金／追蹤未解 | [ROADMAP](ROADMAP.md) C1-CAPITAL本輪有限研究COMPLETE但現金仍未解；整合待後續指示 |
| 單股／前三集中仍高 | 有限分散／選股新差異，量化投報代價，非新增使用者硬限制 | RISK.4／SELECT.3有限對照COMPLETE，集中仍高；不事後排除獲利股 |
| 2024已因版本而異；2026失分仍未改善 | 原Champion／P3原滾動2024落後，P3固定／P4前綴已勝；族回看偏誤仍在 | FORWARD.1／SELECT本輪COMPLETE，原族偏誤仍在；2026至10/12已曝光且新RISK更弱，不追參數 |
| 缺價carry、合成公司行動單位 | 既有可用證據下確認實際差異 | C1-LIVE.1，DEFERRED；保留假設，資料齊全非研究門檻 |
| 券商預約單、交割日內可用、容量 | 具體券商功能／實作驗證 | C1-LIVE.3／.4，DEFERRED；不代替研究結論或阻斷歷史研究 |
| Jev 跨重啟／服務帳戶可用性 | 已正常入口 autoload live SUCCESS；新 Python 程序可讀本機設定 | 桌面 App／OS 重啟尚未測；來源／權限不可用採 fallback，非研究卡點 |

本輪PIT來源負結論見[查核](../RESULTS/c1-forward-risk-capital-select-20261016/PIT_AUDIT.md)：註冊cache無逐股freshness／vintage，未測新財務有效期；價格新增均無超越P3，不以補raw中斷或假稱已更新2026營收。
