# C1賣價、配票、現金與局部風控 Implementation Plan

> For agentic workers: 使用superpowers:executing-plans；主Agent唯一程式執行者，既有Agent查核可復用舊結果與最終review。

Goal：補齊219.64倍賣價版的15/20/25/30實際票單聯合優化，減少無效換手與真實可用閒置，再檢验僅風險時才啟用的保護。只按2017–2025選擇，定案後2026固定診斷。

Architecture：沿用已核對的causal OHLC/OLHC、整股/零股票單、T+2 SettlementBook；在新工作副本加可替換盘前planner及局部風控controller，不改任何舊來源。共用面板、targets與features一次讀取；研究案例並行，單一主程序寫進度及結果索引。

Tech Stack：Python3.12、numpy、pandas、unittest、本機process pool。程序、cache、明細及日誌全在本資料夾或既有research_output/cache/pycache。無Git push、raw資料補齊或治理新增條件。

Spec：使用者Do it批准前一答的1＋2再3；相同NT$1,000,000、2017-01-03..2025-12-31、主10bps每邊/OHLC，199已知應收款資金政策與80已交割政策獨立；所有提交票單（含未成交）≤各15/20/25/30。內部意圖為可優化參數，不是使用者上限；不強迫寬cap多下單。

## Global constraints

- TW_Stock/DATA、WCDAI-0319/002_TW_Stock、Initial_Files、歷史凍結檔唯讀；輸出限定AI選股/research_output，不覆寫本輪以前成果。
- 不使用今天價格／成交／未成交剩餘款重訂盤前委託；不把今日計畫賣款當BUY資金。
- 財報營收沿用原asof；2026舊資料120日到期轉中性，不事後补2026財報快照。
- 探索與定案都按歷史複利排序；回撤、成本、集中度另列，不设额外达标治理。
- 股息除權合成return-units、odd-lot OHLC代理、銀行intraday netting與券商買力未認證，照實保留，不冒稱實盤。
- 2026已曝光；本輪歴史選擇完成及FREEZE寫入後才讀價格。本輪2026只跑一次預先宣告批次，不按結果改參數；未知G不當GREEN。

## Tasks

- [ ] 1. 盤點可復用歷史案例與身份；保存有限參數格與來源hash。回归重現219.64及216.28，不重跑已有完整案例。
- [ ] 2. 新planner seam：預設保持原結果；exit-first僅排序已退出標的；停泊ETF只使用盘前確認買力扣除所有主BUY預留后的剩額，保留兩政策及票單cap。先RED測未成交SELL不能資助停泊、已預留款不能重用、ETF退場不能同日先墊主BUY、拆票不能越cap，再實作GREEN。
- [ ] 3. 階段1 coarse joint格（原SELL1.0與1.02、BUY.99與1.0、balanced/sell_first、原/寬再平衡門檻、8/10/13/ceil(cap/2)/cap唯一意圖数）。每资金版/允許cap獨立排序，并可保留窄操作cap。仅历史前3名做预定义邻域精化，不能用2026挑种子。
- [ ] 4. 階段2在歷史前2名上測exit-only較積極SELL、exit_first、較寬穩定持倉重配門檻、ETF停泊10/20%上限與預留buffer0/2%。不得拿净cash18%當全额可用；记录確認買力、主單預留、可停泊余额、實際使用、fees及換手。
- [ ] 5. 階段3只測少量局部風控：normal使用定案C1原權重；stress才減曝險/逆波動/0050。撤出與回復一組，確認/分批再進場，不等舊NAV高點。真wallet不足21點時relative為unknown、不以0冒充測得；不按特定年份例外。
- [ ] 6. 共同候選池以前期截止的NAV選參數，按年度在單一continuous wallet執行；候選格已用研究期探索，时间因果不等于全新OOS。優化參數的rolling与選股原core既有研究偏差分开说。
- [ ] 7. 保存历史選擇、rules与code hashes，凍結；再跑selected／代表風控及0050的固定2026fresh-wallet診断，到既有2026-10-12，不调參。定案5/25bps/OHLC与10bps/OLHC、完整逐日明細與独立帐务重播。
- [ ] 8. reviewer一次整合查核；報告列2017–2025／2026分開KPI、主要獲利股與集中、閒置分類／可動用cash、風險目標/實際落差與错过反弹。保存直接续跑入口與manifest。

Review focus：盤前資金重用／ticket splitting／future feature lag／rolling入池身份及一年連續狀態／停车ETF未成交与释放／2026冷启动relative unknown／只在风险而非永久替换core。

Ruling：User已授權本設計及自主試錯；不再新增spec批准、worktree/Git治理或資料完整門檻。每階段完成存檔，新研究成功或負結果均交付，不能保證新最高或每年勝0050。
