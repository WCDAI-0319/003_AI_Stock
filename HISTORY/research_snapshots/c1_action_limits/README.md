# C1委託上限比較：結果、重現與接續

本輪只以最大複利投報為目標，比較每日買賣合計15／20／25／30筆上限各自優化。四組共同144候選設定，不把增加cap本身當作一定有利。歷史用2017–2025；封存2026至四組定案、歷史驗證及獨立審查後，在同一批次做一次24組成本／期初模式帳務。2026以前曾被查看，不能稱為全新樣本外。

576歷史搜尋完成後、2026尚未解封時，選擇政策改為各cap全144池最大10bps投報，不再用使用者未指定的AI自訂15%單股峰值排除46.30倍規則。集中度及獲利來源完整揭露；原37.91倍strict選擇與12成本台帳保留對照。這是看過歷史結果後的政策修订，詳見SELECTION_POLICY_REVISION.json，不稱完全事前固定；16rolling池不變、各prefix同步改最大wealth，已有計算重用、不重跑搜尋。

## 結果入口

- REPORT.md：歷史、2026單年reset、2026接續與延伸2017–2026分開比較，含成本、集中度、實際cap使用、年度收益及資料缺口。
- historical_comparison.csv、cost_comparison.csv、annual_comparison.csv、combined_observation.csv：可比較數值。
- trial_metrics.csv、frontier.json：四組完整576紀錄、最高合格及未合格結果與原因；不隱藏未通過者。
- selected.json、FREEZE.json：四組定案規則及來源／程式指紋。
- CONTROL_CHECK.json：相同舊C1只改cap的控制。原規則最多14單，預期四cap完整台帳相同；這與各cap各自優化不同。
- history/Cap*/cost_*bps：12組完整訂單、模擬成交、持倉、現金、NAV、歸因、年度報酬、回撤和state。
- history/rolling：事前16規則訓練池，2020共同100萬元開始，往後每cap保持連續wallet的24分段驗證與chain結果，與主表固定最終規則2017–2025不同。
- forward/fresh_1000000與forward/continuation：定案後一次2026驗證，各成本自己的2025狀態接續，不能跨成本共用。
- SEAL.json、UNSEAL.json、HISTORICAL_VERIFIED.json、VERIFIED.json、METHOD_REVIEW.md：期間界線、資料一致與帳務／獨立方法驗證。

## 程式與重現

在C:\Users\User\Desktop\OPEN_AI\AI選股執行，所有Python快取也存研究輸出：

```powershell
$env:PYTHONPYCACHEPREFIX=Join-Path (Get-Location) 'research_output\cache\pycache'
python research_output/c1_action_limits/reproduce_actions.py --period history --cap all --cost-bps 10 --output research_output/replay_c1_actions_history
```

只重現已定案四規則，不重跑576搜尋。輸出必須在research_output的新空白目錄，拒絕覆寫。已完成驗證後，若使用者另有重現／新增觀測更新需求，可執行：

```powershell
python research_output/c1_action_limits/reproduce_actions.py --period forward --mode continuation --cap 30 --cost-bps 25 --output research_output/replay_c1_actions_forward
```

本輪不另外執行上述2026重現，以保留一次驗證的範圍；後續重現仍是已接觸期間，不會變成全新樣本外。`--panel <完整新版normalized-panel.npz>`可接新增日期，舊2017–2025全部array須精確相同。營收新快照只能從真實觀測日後使用，不回填8／9月報告或10/12以前已完成觀測。

```powershell
python research_output/c1_action_limits/audit_actions.py
python research_output/c1_action_limits/report_actions.py
```

這兩項核對／彙整既有台帳，不執行策略搜尋或2026回測。`forward_actions.py`會先核對同一歷史freeze／驗證／審查及sealed panel，已完成每組按fingerprint讀取，未完成的attempt保留並拒絕盲目重試。搜尋接續使用`search.py --stage search`；完成並解封後不再對本版本重跑delivery或改freeze，如需新策略研究保存新版本。

## 固定假設與解讀

engine_cap.py是原engine只擴充兩處委託上限guard的工作副本，cap_adapter.py只路由前收盤固定價格／數量與調整門檻；fill／settle／權益／會計不變。買款只預留原現金，不用同日賣款重新下單。持股可以超過cap。主成本每邊10bps，5／25bps敏感度；分數股數、合成權益、OHLC觸價全額成交均屬共同研究簡化，非券商實際成交。

原strict分散資格（平均股票部位至少50%、單股NAV峰值最多15%、正獲利Top1／Top3最多25%／50%、至少30正貢獻股票）僅保留作診斷及對照，主結果取全144最大wealth。這是研究自訂設定，不宣稱使用者明訂；主規則峰值15.1855%、Top1／Top3正獲利份額4.5251%／10.0553%、349正貢獻。營收PIT代理、資料修訂／生命週期、公司行動經濟權益、下市缺價、真實稅費／交割／tick／零股及排隊／容量限制仍需明列，不以補齊所有raw data作研究門檻。

成本敏感度固定10bps選定的參數，5／25bps不重新選參。成本會影響預留現金可買股數、次日現金與NAV、調整偏差是否越過門檻，因此後續委託路徑也會改變；5bps與10bps訂單不同，投報不保證單調，不能把差值解讀為單純費用扣除。這是引擎機制及台帳差異支持的解釋，不宣稱已逐項完成因果歸因。

所有新寫入僅在AI選股/research_output/c1_action_limits及既有研究快取；Initial_Files、TW_Stock/DATA與WCDAI-0319/002_TW_Stock及其子目錄唯讀，原src／research_70x保持不變，不push舊repository。
