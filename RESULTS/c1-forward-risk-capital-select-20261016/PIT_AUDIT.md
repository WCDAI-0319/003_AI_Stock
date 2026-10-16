# SELECT.1：現有PIT可識別性

唯讀helper審003少量來源，無陣列／帳戶載入、無回測、無修改。主Writer整合如下；這是來源結論，不冒稱新財務實驗。

- HISTORY/code_snapshots/research_70x/revenue_asof.py:15–40依available_at排序去重，以searchsorted right取決策日以前最後紀錄；age為日曆天。76–78說明可用日期為模型化發布clock／可能供應商事後修訂的PIT proxy，沒有認證第一版公告vintage或日內時間。
- CODE/research_70x/signals70.py:90–94以有限age0..120日為available；confirmed另需本期／前期YoY有限、本期>0且本期>前期。
- CODE/c1_independent_cash/signals_cash.py:76–82，i1_i2 factors為confirmed 1.4**1.3*1.25、fresh未確認0.5**1.3*0.75、missing/stale為1。因此失效同時解除正確認與負證據，並非自動退出；只有confirmed70有強制資格門檻。103–109的20日價格fallback另屬secondary refill，不能混成營收fallback。
- HISTORY/code_snapshots/c1_independent_cash/revenue_cache_adapter.py:15–40／50–59只延用歷史末YoY及可用日期並重算age，不讀當年新公告。舊SOURCE_RULE_REVIEW.md:62–66記最後可用日2025-12-11、2026-04-11起全stale；這是既有文件證據，本輪未重新計算這些日期／數量。
- 正式DATA/SOURCE_MANIFEST.json綁定的historical_features/forward_features由CODE/c1_risk_2341_20261014/risk_rules.py:9–25輸出價格／shadow／MA／波動；不含逐股revenue age、YoY、available_at或confirmation。CODE/repository_runtime.py:90–100消費固定target與風險cache；target不可反解財務vintage。

負結論：本輪註冊輸入不足以忠實隔離「120→其他營收有效期」或「多一天公告lag」的財務效果；不偽造欄位或要求新增raw才繼續。SELECT.1按既有目標保留PIT／缺口結案，其餘SELECT新實驗為價格／量可重現差異，不能稱已更新2026財報／營收。以後真有獨立綁定vintage才值得重測此缺口。
