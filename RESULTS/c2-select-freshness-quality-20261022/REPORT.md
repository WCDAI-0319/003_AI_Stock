# C2 SELECT 財務可得性與目標品質：保存成果收尾

本單已保存兩輪／六個新增歷史帳戶／零個新增2026帳戶。研究停止於原定2輪、6帳戶硬上限；本次限定收尾只讀取既有產物並整理文件，沒有重跑策略、核帳、診斷或測試。正式任務仍BLOCKED，completion_sha=null，不能以原生回合結束當作正式完成。提交及精確source CI以同TASK與CI_STATUS為準。

固定task：c2-select-freshness-quality-20261022；原唯一Writer為C_AIStock_2／Codey，原chat 01a15f28-0a1d-7ef2-9f40-6cbc374a5746。原研究turn為01a16465-6be4-79a3-8e2e-4805609b727e；受理commit b6c8104e0d18b0fd6a2daa8fdbc9c4afe3e522e9。INPUT blob e1872a0e9d0b68089ecba7a1b773ee63381266fb保持不變；本次未更換方法、champion、FREEZE、Writer，未更動歷史任務或鎖。

## 財務來源與PIT限制

[SOURCE_AUDIT](SOURCE_AUDIT.json)記錄194,254個來源列皆為PIT_PROXY_RESEARCH_ONLY；月資料使用M_PLUS_1_DAY_10_AFTER_CLOSE_THEN_NEXT_TW_OPEN模型時鐘，最晚available_at為2025-12-11。3,882,615個已知cache格精確重接、公司／可得時鐘重複為0，僅證明模型時鐘與cache一致。原始公告時間、首次公告版本、修訂歷史仍UNKNOWN，不代表真實首次可得PIT認證，也沒有補入新vintage。

既有三個F0歷史帳戶的BUY cohort均屬fresh confirmed／other；原生有效target平均confirmed約84.8574%、other約7.2039%，stale／no-record／incomplete權重皆0。此證據不支持任意更換120天門檻，也未做財務年齡閘門試驗。缺資料保持UNKNOWN，不當作負面財務。

[DIAGNOSIS](DIAGNOSIS.json)與[quality_cross](quality_cross.csv)只提供篩選線索：原生已知價格WEAK BUY為25張成交票、15個股日、13檔、跨6個有樣本年度；20日超額參考扣70bps在各有樣本年為負。樣本稀少且相依，不能宣稱統計顯著、可實現alpha或財務更新因果。

## 固定方法與六個既有帳戶

[首輪事前宣告](ROUND1_DECLARATION.json)固定原生F0與既有漂移＋deadband兩情境：只在原分類器已知WEAK時，將正BUY目標差額歸零，在原funding／priority／parking／lot計算前生效。負SELL差額、UNKNOWN、ETF、原target、價格、風控及資金時序保持原邏輯。這是價格品質資格規則，並非財務資料更新。

[第二輪事前宣告](ROUND2_DECLARATION.json)固定兩個同規則OLHC對照及兩個僅擋首次建倉的OHLC消融，未掃描門檻、年度或個股。以下直接摘錄保存的[比較表](EXPERIMENT_COMPARISON.csv)，2017–2025、每邊35bps。

| 輪／情境 | 規則／路徑 | 原父項倍數 | 新倍數 | 年勝0050 |
|---|---|---:|---:|---:|
| 1 原生F0 | 所有已知WEAK BUY／OHLC | 144.210275 | 149.284283 | 8/9 |
| 1 漂移＋deadband | 同上／OHLC | 159.654531 | 166.306636 | 8/9 |
| 2 原生F0 | 同上／OLHC | 142.872049 | 148.612010 | 8/9 |
| 2 漂移＋deadband | 同上／OLHC | 158.440164 | 163.323382 | 8/9 |
| 2 原生F0 | 僅首次建倉／OHLC | 144.210275 | 150.042578 | 8/9 |
| 2 漂移＋deadband | 僅首次建倉／OHLC | 159.654531 | 166.658125 | 8/9 |

主規則兩種路徑均較各自父項改善，屬局部歷史正證；主要漂移情境OHLC為166.306636倍、MDD53.0779%、平均閒置現金21.5924%、7,894筆成交。其父項MDD53.3335%、現金21.4410%，因此不能宣稱解決現金空窗。最大單股權重60.7993%、最大前三股84.7612%，集中風險仍高；主規則原生情境MDD46.5623%、現金22.7302%。[KPI](KPI.csv)、[年度](ANNUAL_RETURNS.csv)、[資金](CASH_SUMMARY.csv)、[貢獻](STOCK_CONTRIBUTION.csv)保留完整數字。

僅首次建倉消融166.658125倍略高，但沒有自己的OLHC檢驗，且MDD53.5668%；按原宣告只作解釋，不能事後替換為已穩健驗證主候選。各帳戶仍8/9，未同時達成專案全部目標。新政策2026表現UNKNOWN，本單沒有任何新2026診斷，不外推未驗證績效，不更新Champion。

## 保存證據與未完成驗證

[LEDGER_INDEX](LEDGER_INDEX.json)列六個新歷史帳戶與五個原父項／0050引用，原帳戶沒有策略重播。[EXPORT_CHECK](EXPORT_CHECK.json)保存exact bytes、0舊策略模擬、0新帳戶重跑、0新2026。

[ACCOUNTING_VALIDATION](ACCOUNTING_VALIDATION.json)原已保存六份PASS：保存成交核帳、因果成交／交割／上限／歸因等檢查。此次只核對該回執所列全部帳戶檔案SHA256及INPUT_MANIFEST綁定，均吻合，沒有重跑核帳。這是沿用原核帳證據，不能稱本次重新測試PASS。[INPUT_MANIFEST](INPUT_MANIFEST.json)保留原歷史來源與t-1分類格驗證紀錄；[PRODUCER_SOURCE](PRODUCER_SOURCE)保留當時計算來源版本。

本次沒有找到可核對的本單完整測試套件／package完成回執，狀態UNKNOWN；不以先前任務PASS或局部口述代替。本單正式綁定helper完成整合回執也未保存，狀態UNKNOWN，不補造認證。新source CI須在正常提交後獨立唯讀觀察；舊任務帳務阻擋CI不能當本單CI結果，不重試舊CI。[CLOSURE_EVIDENCE](CLOSURE_EVIDENCE.json)記錄本次核對範圍。

## 停止與交接

真正研究停止原因：已達固定2/2輪及6/6歷史帳戶硬上限；零新增2026為範圍限制。原研究回合已停止，本次僅文件收尾，完成後原Writer停止。正式任務BLOCKED／completion_sha=null：本單完整tests／package證據欠缺，精確source CI依CI_STATUS的實際觀察；財務首次版本缺口也未解除。沒有將這些限制改稱成功。

原Agent_AIStock接回本報告、TASK、STATE及來源commit，再沿原channel C0C866E6LJF／thread1792583514.025689回報ClawCommander。此環境未代發Slack，不宣稱送達／已讀／上層接受。保留主規則為條件式歷史候選；後續若要驗證公告版本、首次建倉穩健性或新期間表現，須由原Agent／ClawCommander在有效範圍內另作具體決定，本次不啟動任何追加研究。

## 實際發布與CI

成果source [d10f119](https://github.com/WCDAI-0319/003_AI_Stock/commit/d10f119e2531d7e3978c5a3861049db969010396)已正常push main，遠端head回讀一致。[CI39946714777](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/39946714777)／job120391040818結論failure，帳務／額度使工作未啟動、0steps；本次只有唯讀觀察，沒有重試。詳[CI_STATUS](CI_STATUS.json)。本次文件收尾結束，writer_status=STOPPED／writer_stopped=true，停止時間2026-10-23T19:32:42.982922+08:00。正式狀態BLOCKED／completion_sha=null，未完成項為精確source CI PASS、本單完整tests／package可保存證據及上層正式核收；PIT首次公告版本仍UNKNOWN。純敘事closure引用source，不宣稱自身CI PASS。
