# TW Stock 三候選研究

最終入口：[REPORT.md](REPORT.md)、[FINAL_VERSION.json](FINAL_VERSION.json)。最終數字以`history_corrected`及`forward_corrected`為準；原`history`、`forward`及115日不完整試算保留為資料修正前版本。

資料對齊修正後，Candidate2從120日低波動改為60日低波動。2026結果在修正前已被查看，因此修正版是已接觸驗證，不宣稱全新樣本外。詳見`history_corrected/selection_comparison.json`、`POST_FREEZE_DATA_REPAIR.json`。

本研究為研究成交/公司行動近似，不是實盤績效或可直接送券商的整股委託。Initial_Files、TW_Stock/DATA與WCDAI-0319/002_TW_Stock含子目錄僅讀取，全部新增內容限此research_output。

## 執行環境

Python 3.12、numpy 2.5.3、pandas 3.0.6（此次實測）。HTTP只使用標準庫urllib，無新外部套件或憑證。所有命令從`C:\Users\User\Desktop\OPEN_AI\AI選股`執行。

```powershell
$env:PYTHONPYCACHEPREFIX='C:\Users\User\Desktop\OPEN_AI\AI選股\research_output\cache\pycache'
python -m unittest discover -s research_output/tests -v
python research_output/verification/align_history_events.py
python research_output/verification/recompute_corrected_history.py
python research_output/verification/validate_corrected_forward.py --cutoff 2026-10-12
python research_output/verification/verify_calendar.py
python research_output/verification/verify_delivery.py --final
python research_output/verification/final_report.py
```

歷史命令按面板/代碼/參數指紋復用完成的trial與台帳，不重做原始ZIP讀取。沒有必要重跑上述已完成研究；命令留作重現與中斷接續。forward會重用官方原始回應，只有新截止日才需補取新行情；相同策略重算屬驗證，不是新增樣本。若更新超過現有官方月成交日曆截止，需更新月FMTQIK觀測日曆以確認日期覆蓋，未確認前coverage會如實標示。

原`src/run_research.py`、`src/forward_validation.py`與`src/report.py`是修正前流程，保留作追溯；最終請用上述verification工作副本。原FREEZE保持不變，core engine/signals hash未變；資料接收修正另記錄，不擴大舊專案權限。

## 預約單預覽與更新

```powershell
python research_output/verification/final_daily_orders.py --candidate Candidate3 --date 2026-10-13
```

只生成未送出的預開盤研究委託CSV與allocation.json，含前一完成交易日、固定股數/限價、現金預留與目標配置。使用最終Candidate2及修正後各自10bps state，結果在`next_orders_final`；原`next_orders`為前版。不得以研究合成/小數股數直接送實盤。更新時使用`validate_corrected_forward.py --cutoff YYYY-MM-DD`，與原資料/參數完整追溯；不要為更新行情修改策略。最初2026期間已接觸，未來調參不得把此段冒稱新OOS。

## 檔案導覽

- `history_corrected/kpi_comparison.csv`、`annual_returns.csv`、`cost_sensitivity.csv`、`robustness.csv`、`rolling_validation.csv`：最終歷史主比較。
- `history_corrected/trials`：全部36組有限試驗、訓練截止前歸因資格、指紋與逐日帳，保留所有參數。
- `history_corrected/Candidate1..3`與`history_corrected/0050`：各成本完整台帳。
- `forward_corrected/fresh_1000000`：2026同本金已接觸驗證。
- `forward_corrected/continuation`：接續2025持倉、現金的2026驗證。
- `raw_2026`：官方原始回應、來源manifest與覆盖/缺口；`cache`為面板與唯讀源清單。
- `prior_research`：已完成研究與卡點精准盤點、分類契約、獨立來源審查。
- `engine_progress.md`、`engine_review.md`：共享帳務與獨立審查。

`daily_account.csv`為每日cash、NAV、曝險、集中度、持倉數、訂單/成交數、成本、gross換手、報酬及回撤；`orders.csv.gz`保留所有提交/未成交/事件拒絕的研究委託；`fills.csv.gz`為實際模擬成交。`holdings.csv.gz`每日每筆非零持股；空持倉日由daily_account的holding_count=0完整表示。
