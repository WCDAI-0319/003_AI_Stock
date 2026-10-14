# 四個獨立C1策略：研究結果與持續更新入口

每日買賣合計上限15／20／25／30筆，各自最大化2017–2025淨財富並研究閒置現金活化；可採不同訊號、持倉、權重、持有週期與資金配置規則。原144不是使用者限制，只作已完成控制／種子；本輪廣家族粗探索後，各cap獨立自適應與cash機制搜尋，保存新高／收斂與有限探索界線，不稱全球最佳。

## 交付入口

- REPORT.md、historical_full_kpi.csv：四主策略與0050完整KPI及期間分開比較。
- historical_comparison.csv、cash_comparison.csv：期末財富、較旧控制增加、平均／中位／期末閒置及實際委託使用。
- cost_comparison.csv、annual_comparison.csv、top_profit_contributors.csv：5／10／25bps成本、年度報酬與主要獲利來源。
- forward_full_kpi.csv：2026四策略及0050、兩種起始方式、三成本共30組完整KPI。
- selected.json／FREEZE.json：四組定案完整規則及程式／資料SHA。
- PLAN、各wave事前宣告、trial registry／摘要及搜尋完成紀錄：族群覆蓋、每cap獨立優化、精確舊控制重用與停止理由。
- history/Cap*/cost_*bps：12組逐日固定訂單、模擬成交、持倉、現金、淨值、歸因、年度／回撤與期末state。
- history/rolling：前段選擇與逐年連續wallet，24段驗證及開盤狀態，不把全期最佳倒填。
- forward/fresh_1000000與forward/continuation：本版本定案後一次2026批次，三成本各用自己的2025期末state。
- SEAL／UNSEAL／HISTORICAL_VERIFIED／VERIFIED／METHOD_REVIEW／review：期間時序、帳務與獨立審核證據。

## 重現及新增觀測

在AI選股目錄執行；快取統一留研究輸出。以下只重現已凍結規則，不重跑廣搜尋：

```powershell
$env:PYTHONPYCACHEPREFIX=Join-Path (Get-Location) 'research_output\cache\pycache'
python research_output/c1_independent_cash/replay_frozen_actions.py --period history --cap all --cost-bps 10 --output research_output/c1_independent_cash/replay_history
```

输出必須是research_output下的新空白目錄，拒絕覆寫。首次本版本2026驗證完成後，另有重現／新增觀測需求可用：

```powershell
python research_output/c1_independent_cash/replay_frozen_actions.py --period forward --mode continuation --cap 20 --cost-bps 10 --panel <完整新版normalized_panel.npz> --output research_output/c1_independent_cash/update_cap20
```

舊2017–2025全部array必須精確相同；新觀測可延伸日期。營收只能從可證明的真實可用日期後使用，10/13快照不得回填10/12以前。這是後續已接觸期間更新，不会變成全新樣本外。已有輸出／搜索cache按完整身份續用，不能盲目另起相同執行者或重跑完成搜尋。

```powershell
python research_output/c1_independent_cash/audit_actions.py
python research_output/c1_independent_cash/report_actions.py
python research_output/c1_independent_cash/delivery_supplement.py
```

以上核對／彙整完成台帳，不搜尋策略或重做2026模擬。forward_actions要求同一freeze、historicalPASS及reviewREADY，完成batch後直接保留原輸出；不完整attempt保存並拒絕盲目重試。看過本版本2026後若再改規則，須另存版本且揭露，不能冒稱同一次驗證。

## 現金、分散與假設

閒置資金為每日收盤現金占NAV，不是起始本金限制；主策略與現金配置、未觸發的預先設定意圖一起計入action上限。priorcash共用盤前已有現金；contingent盤前固定完整股票／wholeqty／限價／順序與資金門檻，只有實際模型現金達固定限價含費門檻才執行原BUY，不足整單不成交，不借未成交賣款、不在盤中重新選股或改量。每筆門檻不是全部買单的同時預留金額；超過規劃資金池的意圖仍須遵守實際現金門檻。declared_sequence_touch按盤前固定順序處理日內觸價，可含買賣交錯；日OHLC無法證明該時間路徑或成交款立即可用。open_only及原現金控制作執行敏感度，券商實盤支持待確認。提高配置不必然增加收益，須看實際完整財富。原單股15%為舊研究自訂值，非本輪硬資格；仍按全部單股集中度及正／淨獲利貢獻檢驗不能靠極少妖股。

共同本金100萬元，成本每邊5／10／25bps，沒有槓桿或注資。分數股數、OHLC觸價全額成交、合成權益及PIT代理來源為研究简化。沒有校準真實稅費／最低費／交割／零股／tick／排隊／容量，不為補齊資料中斷研究；模擬資產成長不代表該資金量實盤能照價成交。

本輪歷史研究重新封存2026；但research_70x與c1_action_limits早已查看，這次改版屬此前結果已接觸後的研究。定案後只驗證本版一次，不稱全新樣本外；2026資料缺同時期營收vintage，歷史營收120天失效，新10/13snapshot不回填。

所有新檔案僅在本研究输出或研究cache；Initial_Files、TW_Stock/DATA、WCDAI-0319/002_TW_Stock及子目錄唯讀，舊src/research_70x/c1_action_limits不修改，不push旧repository。

## 營收快取接續介面的修復

本版2026首次啟動因歷史快取只有2017–2025、與延伸日曆長度不符，在任何成交與績效模擬前停止。SOURCE_INTERFACE_REPAIR.json保留失敗及修復證據；原FREEZE、全部策略程式、選參與歷史台帳都沒有修改。新增revenue_cache_adapter只延續原快取最後已知的營收與原公開日期，按新日期計算資料年齡、保留缺值；原120天時效規則照常失效，不回填新營收。8項小型測試與獨立介面審核保留於review。

resume_forward_validation在相同批次身份下修復接續，沒有已執行的2026case被重跑；完成後保留原結果。上面的replay_frozen_actions亦使用已核對介面呼叫原凍結重現程式，以修復新日曆的載入，不改策略。
