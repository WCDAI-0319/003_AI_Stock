# 待研究問題

完整原因與已測結果在 [C1 主報告](../RESULTS/c1_execution_activation_20261014/REPORT.md) 及 [研究索引](../RESULTS/RESEARCH_INDEX.md)。本檔僅列尚未解決的問題；當前真正卡點另見 CURRENT_STATUS。

| 問題 | 值得新增測試的差異 | 目前處置 |
|---|---|---|
| 平均帳面現金未降低 | 分開預留／未預留買力；P1排序已測但現金／追蹤未解 | [ROADMAP](ROADMAP.md) C1-CAPITAL本輪有限研究COMPLETE但現金仍未解；INTEGRATE已完成514.44×；現金22.05%仍高於P3，不宣稱活化已達成 |
| 單股／前三集中仍高 | 有限分散／選股新差異，量化投報代價，非新增使用者硬限制 | RISK.4／SELECT.3有限對照COMPLETE，集中仍高；整合最高單股62.66%、前三淨利42.33%，仍未解；不事後排除獲利股 |
| 2024已因版本而異；2026失分仍未改善 | 原Champion／P3原滾動2024落後，P3固定／P4前綴已勝；族回看偏誤仍在 | FORWARD.1／SELECT本輪COMPLETE，原族偏誤仍在；INTEGRATE最佳2026+64.58%仍輸P3／0050，已曝光不追參數 |
| 缺價carry、合成公司行動單位 | 共同carry代理最高單日約92%NAV（2023-05-25），最佳>20%共2日；需實際差異證據 | C1-LIVE.1，DEFERRED；保留假設，資料齊全非研究門檻 |
| 券商預約單、交割日內可用、容量 | 區分已成交T+2淨額、未交割應收可否盤前作買力、銀行10點時序；未成交賣款不預支 | C1-LIVE.3／.4，DEFERRED；不代替研究結論或阻斷歷史研究 |
| Jev 跨重啟／服務帳戶可用性 | 正常入口autoload與本輪policy自動觸發live SUCCESS，一次請求；無重寫loader | 桌面 App／OS 重啟尚未測；來源／權限不可用採 fallback，非研究卡點 |

本輪PIT來源負結論見[查核](../RESULTS/c1-forward-risk-capital-select-20261016/PIT_AUDIT.md)：註冊cache無逐股freshness／vintage，未測新財務有效期；價格新增均無超越P3，不以補raw中斷或假稱已更新2026營收。
