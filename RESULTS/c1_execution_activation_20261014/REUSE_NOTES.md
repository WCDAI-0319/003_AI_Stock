# 歷史案例復用索引

只查指定歷史案例 metadata、指紋、日表標頭與既有驗證紀錄；沒有回測、沒有讀大型面板／2026價格，沒有修改原程式或結果。

共59原始記錄，去重後55個可復用設定與1個reference_only；3筆重複別名保留來源。42 search baseline、3 published baseline、9 sensitivity baseline、2 corrected main baseline、3 historical probe。非baseline overlays一律排除，不以cfg碰巧相同視為等價。

SELL1.0錨點：219.64492279621692倍；cap15、action_budget8、BUY.99、SELL1.0、balanced、buy_min_error.02、sell_min_error.01；preopen／OHLC／10bps／整股含零股。設定逐欄由原COMPLETE.fingerprint核對，target SHA 547ef0cdbcdf6b26ce8c565bef84ca6444d0d5ad6c147122825980c6e836c59e、history panel SHA fd13ecfe169ed981d644279511af6ceeaeb6e7c88f2046b505579553f9d903a1與凍結來源一致。原VERIFIED紀錄顯示2194日、20901orders、14813fills、162904holdings，accounting／causal fills／due dates／caps／attribution全通過。本輪僅核對既有receipt及CASE／metrics小檔SHA，沒有重讀大明細做第二次驗證。

來源：`c1_diagnosis_20261013/cases/sell_at_prior_close_history_preopen_OHLC/COMPLETE.json`的fingerprint.config、fingerprint.target_sha256、fingerprint.sources，以及該案metrics.json；驗證receipt來自`c1_diagnosis_20261013/VERIFIED.json`同名歷史列。

去重signature去掉cfg.id，保留所有其餘交易／signal政策，另外包含funding、path、bps、integer／odd_lots、overlay family、target blend、targets及panel SHA。完整orders／fills／holdings／settlements優先；search和sensitivity僅compact CSV不能假裝完整明細。若新引擎更動了交易語義，即使signature相同仍不可無條件重用。

search／sensitivity日表持倉數欄為`count`；published／corrected／probe為`holding_count`，後者另有daily_return、drawdown。catalog逐案列完整標頭與映射需求。重複performance按asset_multiple／CAGR／MDD／orders／fills／turnover核對一致；部分診斷欄如unknown_g_days可能不同，逐別名保留差异，不要求所有metadata逐位相同。

fixed25pct0050歷史probe：blend0050=.25，target SHA不同，reference_only，不能與原targets baseline復用。舊G／market／portfolio等overlay，即使基本cfg相同，也不列入可復用entries。原cfg action_budget8是歷史實作設定，不是新輪使用者限制；四cap [15,20,25,30]均由來源實際cfg給出，不能把已存在小cap結果冒稱更大cap聯合最佳解。

所有source metadata路徑、COMPLETE SHA、完整cfg、KPI、daily欄、來源target／panel證據在REUSE_CATALOG.json；僅為精確相同條件的歷史復用索引，未做新最佳化。
