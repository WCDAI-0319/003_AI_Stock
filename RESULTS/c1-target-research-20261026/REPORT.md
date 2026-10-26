# C1達標研究 — checkpoint 2，繼續研究

**RUNNING，尚未達標。** 依歷史選定 `confirmed_regime_quality_strong_recycle`：2017–2025為159.081958倍、9/9勝；同版既有2026截至10/12一次診斷為+69.045717%，低於同口徑0050 +76.291563%，差距7.245846百分點。不是COMPLETE或Champion／LIVE。

## 固定來源與驗收

同task `c1-target-research-20261026`，INPUT blob774d4e8da14d5b77e9cdf26c4c21a41039dc893c，發布bb3f2ea／受理a6a05c5／checkpoint1 b04636a；原C2唯一共享資料計算者／Writer，主L3／SolHigh，observed model/effort/tokens/cost UNKNOWN。原受理native turn01a176e2-fc56-7ac0-babd-8ce76d5da115曾因host model capacity中斷；現人類?回合實際續作，不拿舊turn稱現回合仍跑。沒有新Task／lock／Writer／GO。

同一策略需歷史每年嚴格勝同期同引擎0050（9/9）、連續1m本金至少70倍並追求更高複利、同版已曝光2026截至2026-10-12同起訖／本金／35bps嚴格勝0050，以及必要來源／PIT限制／因果性／核帳／局部檢查／穩健性。MDD只揭露，不作額外否決或排序。

## 累積帳戶與採否

| 版本 | 期間 | 勝年 | 倍數 | 淨報酬 | CAGR | MDD signed | 平均現金 |
|---|---|---:|---:|---:|---:|---:|---:|
| original_A | 2026 | N/A | 1.674641 | +67.464108% | 93.630331% | -36.894910% | 21.436843% |
| shrink50 | historical | 9 | 144.547548 | +14354.754756% | 73.875627% | -53.125858% | 21.539322% |
| shrink50_quality | historical | 9 | 144.241322 | +14324.132229% | 73.834619% | -51.764924% | 21.667585% |
| shrink50 | 2026 | N/A | 1.468346 | +46.834623% | 63.607744% | -42.496819% | 21.971470% |
| confirmed_regime_quality | historical | 9 | 146.803351 | +14580.335107% | 74.175352% | -51.247562% | 21.897179% |
| confirmed_regime_quality | 2026 | N/A | 1.719050 | +71.904971% | 100.235329% | -38.952727% | 21.331224% |
| confirmed_regime_quality_buy_wait | historical | 9 | 122.732900 | +12173.290034% | 70.740473% | -53.065359% | 21.896221% |
| confirmed_regime | historical | 9 | 137.248127 | +13624.812706% | 72.876418% | -51.849222% | 21.763251% |
| confirmed_strong_quality | historical | 9 | 145.368013 | +14436.801338% | 73.985119% | -52.317215% | 21.843748% |
| confirmed_regime_quality_strong_recycle | historical | 9 | 159.081958 | +15808.195767% | 75.738388% | -52.262669% | 21.074220% |
| confirmed_regime_quality_strong_recycle | 2026 | N/A | 1.690457 | +69.045717% | 95.977109% | -38.949539% | 20.542849% |
| original_A_strong_recycle | historical | 8 | 193.090923 | +19209.092257% | 79.566321% | -54.045354% | 20.768748% |
| confirmed_regime_quality_qualified_recycle | historical | 9 | 157.208278 | +15620.827771% | 75.506962% | -52.590632% | 21.056617% |

BATCH000：復用原A歷史a6a751acb76aa81e048802d0，166.306636倍／8勝，只做工單明定一次A2026診斷；不挪用父項。BATCH001：讀A新診斷前預宣告50/50原生／漂移核心權重；144.547548倍／9勝，quality交互144.241322較差，依歷史只選基礎版做一次2026。BATCH002：原2UP market_allowed確認才用全漂移，其餘native，保留原Q；146.803351倍／9勝，先凍結再一次2026。前三個forward皆未達標。

BATCH003：先用保存歷史帳戶及NAV-independent原probe/cash外部目標，禁用engine／Planner，逐日曝險完全相同／priorNAV最大相對差1.28e-16。保守票滿檢查17筆、沒有連續排擠；原結果完整保留。預宣告一股成本擴查後共116筆確因票滿或confirmed primary餘額不足買一股而完全未能委託，僅2檔各連續兩天。submitted未成交仍算已委託，不計等待。僅試一版前日排擠等待序；122.732900倍／9勝，低於原版而淘汰，沒有2026。

BATCH004：必要消融confirmed配置的Q，137.248127倍／9勝，低於146.803351，不採用／無2026。BATCH005：只讓STRONG成員在marketconfirmed時保留漂移、其他native後保原曝險正規化，145.368013倍／9勝，亦淘汰／無2026；沒有續掃狀態／閾值。

BATCH006：原probe釋出的目標曝險，僅在原2UP確認時按存活STRONG目標比例重新配置；不買回被封鎖為零股票、不超過probe前原曝險、不把實際帳戶現金全當可用。159.081958倍／9勝，依歷史選定／凍結，才做本版一次2026：+69.045717%，仍未過。這是歷史正例與forward負例，同時保留。

BATCH007：同機制單次轉到原完整漂移A：193.090923倍但8/9（2019落後），歷史失敗，無2026；不是因倍數高就忽略逐年條件。BATCH008：必要接收品質消融，從STRONG改成原Q接受的非WEAK存活目標（UNKNOWN沿原Q不否決），157.208278倍／9勝，低於159.081958，保留STRONG版、無2026。下一路不繼續掃接收狀態或配置比例。

9個有限批次（含BATCH000基線診斷），9新歷史＋4新已曝光2026＝13成功模擬；0失敗模擬、0已完成身份重跑、0新行情下載。每批規則／對照／選法／帳戶上限／估時在各BATCH，實耗在receipt；沒有自行新增總帳戶／輪次硬上限。

## 核帳、因果性與保留限制

13個新帳戶既有獨立保存成交validator全部PASS，文件／檔案hash綁定ACCOUNTING_VALIDATION。19項受影響測試PASS：shrink與confirmed、等待序非綁定逐筆相同／次日生效／現金與ETF／SELL、stock配置曝險與prefix、實際原probe的blocked-zero／市場未確認保現金／futurefeatures不改prefix，以及接收品質。新功能先RED後GREEN。原package再次PASS：726來源、17未改凍結計算檔、4profiles等；不重跑全套舊測試。

2026與歷史核心prefix原shrink與confirmed逐元素相同證據保留；新recycle只使用原probe和t-1分類／market_allowed，沿同個confirmed核心cache，不讀未來報酬。原frozen CODE／MODEL／FREEZE／raw／前案TASK／REPORT／帳戶／manifest未改，新版本與每次producer來源另存本task。所有已STARTED或完成策略身份fail closed，不因文書／sourcehash變更重開。

完整KPI、逐年、成本／換手、集中度／前三股／HHI、全股貢獻、逐日現金／持倉／委託／成交／交割在LEDGER_INDEX的13個新保存帳戶，未因摘要省略改寫。歷史0050精確復用f0456eb562b3aedcd364d7d2（4.856906倍）；2026復用e26e1dc8757125320ff74376（+76.291563%），已核原35bps/OHLC/preopen/1m及benchmark專用buyhold口徑，core修復不影響其尾段。

財務仍PIT_PROXY_RESEARCH_ONLY；首次timestamp／vintage／修訂史UNKNOWN，代理時鐘不是真PIT。ordinary OHLC零股、公司行動合成單位、自然缺價carry、T+2／買力／銀行10點等原研究假設保留，未認證實盤。歷史與2026皆已曝光，不稱新OOS；跨4個forward診斷有選擇偏誤。每版規則／歷史選定先固定、本版2026最多一次，下一路不得按其股票／日期／弱年追參；不延長10/12截止。

CI依INPUT禁止，所有commit [skip ci]，雲端NOT_RUN非PASS；原CI39946714777帳務0steps未PASS原位保留。本地PASS不冒稱雲端或實盤PASS。沒有Slack代發／Root收件或ACK的推定。

## 同task接續

第一只讀方法helper提等待序，已完成CALL_BOUND整合，root歷史核證後僅一試，現在以負結果淘汰。工單允許的第二個獨立helper `history-structural-review` 只讀本task歷史摘要及3個原signals程式，要求至多一個不同的結構假說或最小歷史證據檢查；不得讀2026／raw／cache、不得計算／寫入／Git／派工。requested L5／AstraMedium按原runtimeplan，主L3不變，observed UNKNOWN；真spawn返回/root/history_structural_review，完成仍待回報。

原C2繼續歷史研究與必要核證；普通checkpoint／負結果不標COMPLETE。沒有假稱背景常駐、自動續作工具或新的批准關卡。若遇真宿主／資料／權限／方法阻塞，保存具體原因與可續位置；目前方法助手在做獨立選路，原計算者仍可繼續。

第二只讀helper已完成並以CALL_BOUND整合；只條件採納「個股beta扣市場共同動能」為新訊號假說。主計算者先核實際signals_cash／財務權重接點與原調整指數因果性，做歷史60配對報酬完整性／排序作用檢查，尚未新增帳戶；不直接把helper未讀的分支當已核。兩helper皆完成，主仍續研。
