# C1 狀態切換後退出／再進場：時序歸因

本輪支持存在狀態切換後的需求／委託／成交時差，但不足以把差額識別成可由縮短確認期追回的策略收益。退出的可觀察新目標歸零大多同日；恢復樣本混合需求形成、選股／原門檻、資金／lot及限價執行。沒有支持現在普遍提早退出、加速恢復或改選策略；本輪不提出新的規則變更。這是限定機制歸因完成，不是策略優化或整體Roadmap完成。

## 固定來源與去重

2017-01-03～2025-12-31、2194盤前觀察、原2040代碼固定面板，三個原probe候選各F0／X_local／H2，共九個既存35bps/OHLC/Preopen帳戶。原state、j=t-1與market_allowed兩UP確認、實際15票／PIT／T+2／買力政策均未改。0050作原市場代理，但不當股票事件；不是全市場／可交易宇宙或新的牛熊真值。完全不載入2026，不改Champion／FREEZE，不建特徵／目標／帳戶或回測。

[SOURCE_INDEX](SOURCE_INDEX.json)綁來源receipt／檔案hash，[DECLARATION](DECLARATION.json)在新事件結果前固定定義。原X/H2負正結果與panel覆蓋直接[引用原報告](../RESEARCH_INDEX.md)，不重算KPI、舊ticket／市場統計。

原旗標536,404合併為523,935事件；同日同股同方向的市場／個股切換合成一次。1,496同日方向衝突另層，主層522,439；跨帳戶相同code/date/direction只有62,196鍵。九份帳戶高度相關，不把523,935當獨立試驗，不用普通樣本數推顯著性。

| 候選 | 版本 | 原股票SELL日 | 去重股票循環 | 原旗標 | 合併事件 | 同日買賣股日 |
|---|---|---|---|---|---|---|
| RISK_probe | F0 | 3982 | 1812 | 59365 | 57991 | 0 |
| risk_quota6 | F0 | 3987 | 1816 | 60073 | 58681 | 0 |
| risk_quota6_original | F0 | 3991 | 1815 | 59415 | 58034 | 0 |
| RISK_probe | X_local | 3930 | 1785 | 59421 | 58036 | 0 |
| risk_quota6 | X_local | 3961 | 1803 | 59588 | 58196 | 0 |
| risk_quota6_original | X_local | 3931 | 1786 | 59578 | 58189 | 0 |
| RISK_probe | H2 | 3976 | 1817 | 59344 | 57963 | 0 |
| risk_quota6 | H2 | 4016 | 1832 | 60127 | 58733 | 0 |
| risk_quota6_original | H2 | 3983 | 1821 | 59493 | 58112 | 0 |

SELL循環從上一BUY後第一個SELL開始，重複SELL只屬同一循環，直到下一不同日BUY；部分減碼也算，**不是已清倉再進場**。同日同股BUY+SELL會斷開並明列費用排除，真實九帳戶此類股日為0，合成案例覆蓋此情境。0050循環另有parking標記，不混股票去重分母。實際費用用[fee_coverage](fee_coverage.csv)區分CYCLE_OWNED與NO_SELL_CYCLE，包含初次建倉／加碼等無開啟SELL循環BUY；每個實際fill ticket落一個費用類別，與原fills票數／費用一致，不把排除票消失或費用加回NAV。

## 事件與可識別鏈

EXIT只看原已知相鄰stock轉WEAK或market轉DOWN，且前日持股>=1；這是股數門檻，不保證已達原最小成交名目門檻，殘餘小持倉可長期重複觀察，不能把事件數當經濟損失權重。ENTRY只看轉STRONG或UP且處於實際SELL循環等待內。這不是策略本身的買賣條件，曾經賣過卻長期沒有再買的代碼也會產生描述性ENTRY事件，不能叫成全部可下單恢復機會。循環結局只作事後缺口診斷，不拿未來是否買回篩選原事件：

| 候選 | 版本 | 循環結局（事後描述） | ENTRY事件 | 距首SELL平均session | 最大session |
|---|---|---|---|---|---|
| risk_quota6_original | H2 | BUY | 21081 | 423.8 | 2016 |
| risk_quota6_original | H2 | PERIOD_END | 34683 | 587.4 | 2111 |
| risk_quota6 | H2 | BUY | 21199 | 425.5 | 2016 |
| risk_quota6 | H2 | PERIOD_END | 34765 | 588.3 | 2111 |
| risk_quota6 | X_local | BUY | 21067 | 431.3 | 2016 |
| risk_quota6 | X_local | PERIOD_END | 34728 | 589.0 | 2111 |
| risk_quota6 | F0 | BUY | 21177 | 427.9 | 2016 |
| risk_quota6 | F0 | PERIOD_END | 34780 | 588.4 | 2111 |
| RISK_probe | H2 | BUY | 21246 | 425.5 | 2016 |
| RISK_probe | H2 | PERIOD_END | 34691 | 587.7 | 2111 |
| risk_quota6_original | F0 | BUY | 21135 | 425.1 | 2016 |
| risk_quota6_original | F0 | PERIOD_END | 34692 | 587.6 | 2111 |
| RISK_probe | F0 | BUY | 21192 | 425.9 | 2016 |
| RISK_probe | F0 | PERIOD_END | 34694 | 587.6 | 2111 |
| risk_quota6_original | X_local | BUY | 20862 | 428.7 | 2016 |
| risk_quota6_original | X_local | PERIOD_END | 34816 | 588.9 | 2111 |
| RISK_probe | X_local | BUY | 20870 | 428.6 | 2016 |
| RISK_probe | X_local | PERIOD_END | 34791 | 589.2 | 2111 |

每個窗口最多20個原觀察session，在下一任何市場／個股狀態變化、UNKNOWN或原日曆位置缺口前截斷；期末設限分列。九段原日曆缺口是先前已證明的settlement-only差異，不冒稱遺失行情。這是歸因保守窗口，不新增策略交易門檻。窗口不跨UNKNOWN找最後已知狀態，主層同帳戶／code不重疊。

新trace欄表示第一個可觀察正需求／目標0觀察，並非完整原Controller內部確認時刻；原始風險恢復三次條件／target0禁買全母體未完整保存，不能由價格轉強倒推已解除風險。F0無逐股完整trace維持UNKNOWN；X_local只有持股目標0追蹤，H2只有正BUY需求追蹤，各自缺口不以沒有訊號／沒有機會補0。已有trace在切換前就存在者另列既存／左設限，不當本次新確認延遲。

| 候選 | 版本 | 方向 | 事件 | 新鮮精確trace | 既存/左設限 | 訊號UNKNOWN | 有委託 | 有首筆成交 | 切換→新trace中位 | 切換→首成中位/P90 |
|---|---|---|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | ENTRY | 55886 | 0 | 0 | 55886 | 584 | 536 | UNKNOWN | 3 / 11 |
| RISK_probe | F0 | EXIT | 1965 | 0 | 0 | 1965 | 416 | 379 | UNKNOWN | 0 / 3 |
| RISK_probe | H2 | ENTRY | 55937 | 643 | 176 | 55118 | 582 | 537 | 2 | 3 / 11 |
| RISK_probe | H2 | EXIT | 1886 | 0 | 0 | 1886 | 410 | 371 | UNKNOWN | 0 / 3 |
| RISK_probe | X_local | ENTRY | 55661 | 0 | 0 | 55661 | 582 | 529 | UNKNOWN | 3 / 11 |
| RISK_probe | X_local | EXIT | 2221 | 187 | 1655 | 379 | 416 | 377 | 0 | 0 / 3 |
| risk_quota6 | F0 | ENTRY | 55957 | 0 | 0 | 55957 | 591 | 538 | UNKNOWN | 3 / 11 |
| risk_quota6 | F0 | EXIT | 2520 | 0 | 0 | 2520 | 412 | 371 | UNKNOWN | 0 / 3 |
| risk_quota6 | H2 | ENTRY | 55964 | 646 | 173 | 55145 | 585 | 540 | 2 | 3 / 11 |
| risk_quota6 | H2 | EXIT | 2541 | 0 | 0 | 2541 | 412 | 372 | UNKNOWN | 0 / 3 |
| risk_quota6 | X_local | ENTRY | 55795 | 0 | 0 | 55795 | 583 | 528 | UNKNOWN | 3 / 11 |
| risk_quota6 | X_local | EXIT | 2241 | 187 | 1673 | 381 | 417 | 379 | 0 | 0 / 3 |
| risk_quota6_original | F0 | ENTRY | 55827 | 0 | 0 | 55827 | 585 | 537 | UNKNOWN | 3 / 11 |
| risk_quota6_original | F0 | EXIT | 2055 | 0 | 0 | 2055 | 416 | 377 | UNKNOWN | 0 / 3 |
| risk_quota6_original | H2 | ENTRY | 55764 | 642 | 176 | 54946 | 583 | 540 | 2 | 3 / 11 |
| risk_quota6_original | H2 | EXIT | 2194 | 0 | 0 | 2194 | 411 | 372 | UNKNOWN | 0 / 3 |
| risk_quota6_original | X_local | ENTRY | 55678 | 0 | 0 | 55678 | 582 | 529 | UNKNOWN | 3 / 11 |
| risk_quota6_original | X_local | EXIT | 2347 | 187 | 1780 | 380 | 413 | 377 | 0 | 0 / 3 |

各表以自己的可觀察分母計中位／P90。H2恢復方向新正需求中位約2session、已成交事件首成中位約3session／P90約11session，不能相減稱純成交延遲，兩個條件分母不一樣；精確同事件stage鏈另在[identified_stages](identified_stages.csv)。market_allowed由原保存兩UP判斷，ENTRY確認中位1session，只是該價格探針的確認，不能代稱原Controller恢復的全部確認機制。完整分布／各年／各股見[summary](summary.csv)、[annual](annual.csv)、[by_stock](by_stock.csv)。

真正能按原scene區分的鏈另外如下；H2 risk_recovery每候選僅93～94件，不把全部ENTRY或first_entry／add_existing叫作恢復確認。其需求→委託、委託→首成均中位0／P90約1session；這削弱「普遍卡在下單或成交很多天」的說法，仍不識別轉強到形成需求前的純Controller確認效果。

| 候選 | 版本 | 場景 | 可識別事件 | 有委託 | 有首成 | 需求→委託中位/P90 | 委託→首成中位/P90 |
|---|---|---|---|---|---|---|---|
| risk_quota6_original | H2 | risk_recovery | 94 | 73 | 72 | 0 / 1 | 0 / 1 |
| risk_quota6 | H2 | risk_recovery | 93 | 75 | 74 | 0 / 1 | 0 / 1 |
| risk_quota6 | X_local | TARGET_ZERO | 143 | 141 | 138 | 0 / 0 | 0 / 0 |
| RISK_probe | H2 | risk_recovery | 94 | 72 | 71 | 0 / 1 | 0 / 1 |
| risk_quota6_original | X_local | TARGET_ZERO | 143 | 141 | 138 | 0 / 0 | 0 / 0 |
| RISK_probe | X_local | TARGET_ZERO | 143 | 141 | 138 | 0 / 0 | 0 / 0 |

X_local有187件新target-zero trace／候選，但其中44件在該trace前已先出現同方向rebalance SELL，不能串為新target-zero造成的委託；identified_stages只對其餘143件計精確stage時差。X_local可觀察新目標0的切換→trace中位0，首成中位0／P90約3session；多數其餘目標0觀察是既存或缺trace。這一EXIT定義是轉弱／市場轉DOWN，而原X_local延後資格恰需STRONG且市場UP等安全條件，兩者在當下不相交，所以本窗口deferred=0**不能否定原300～303次defer**；那些原事件已在X_local原報告完成，本輪不重做。F0／H2的退出新確認時刻不可識別，不泛稱全部策略同日出場。

未成與未下單分開：原UNFILLED／LOCKED_LIMIT／其他票狀態保留[events](events.csv.gz)；H2未下單的BELOW_ORIGINAL_GATE、INTENT_CAP_OR_PRIORITY、NO_PREOPEN_FUNDING_OR_LOT等沿原分類，不拆成沒有證據的純票位／純資金因果。窗口沒有訂單只稱該窗口未觀察，不叫永久無法買入或違約。首筆成交只是部分股數成交，不冒稱全部清倉／完全恢復。

## 回吐、恢復錯失與反覆切換

價格代理為既有adjusted research index的「事件盤前前收→首筆成交當日盤前前收」比值；同日首成為0，**沒有當日成交價差或盤中回吐的辨識力**。EXIT表列max(0,-比值)、ENTRY列max(0,比值)，只是方向性描述；不是實際fill-price P&L、最佳峰谷或可加回收益。未成交另外保留窗口前收變化，右設限不是0收益。post-exit5／20只在狀態連續窗口足長時可用，不能將那些小條件樣本外推全部退出。source ffill、synthetic公司行動與新鮮度未另認證，不能當實盤可成交標記。

| 候選 | 版本 | 方向 | 首成配對n | 到首成前收代理中位 | 5日post-exit n | 20日post-exit n | 5日反轉觀察 | 反轉觀察缺訊 |
|---|---|---|---|---|---|---|---|---|
| RISK_probe | F0 | ENTRY | 536 | 9.97% | 0 | 0 | 20254 | 1044 |
| RISK_probe | F0 | EXIT | 379 | 0.00% | 95 | 7 | 829 | 44 |
| RISK_probe | H2 | ENTRY | 537 | 10.00% | 0 | 0 | 20272 | 1046 |
| RISK_probe | H2 | EXIT | 371 | 0.00% | 93 | 7 | 784 | 53 |
| RISK_probe | X_local | ENTRY | 529 | 9.99% | 0 | 0 | 20180 | 1042 |
| RISK_probe | X_local | EXIT | 377 | 0.00% | 96 | 7 | 925 | 54 |
| risk_quota6 | F0 | ENTRY | 538 | 9.99% | 0 | 0 | 20271 | 1045 |
| risk_quota6 | F0 | EXIT | 371 | 0.00% | 95 | 7 | 1049 | 52 |
| risk_quota6 | H2 | ENTRY | 540 | 10.00% | 0 | 0 | 20266 | 1047 |
| risk_quota6 | H2 | EXIT | 372 | 0.00% | 97 | 7 | 1047 | 64 |
| risk_quota6 | X_local | ENTRY | 528 | 9.98% | 0 | 0 | 20224 | 1047 |
| risk_quota6 | X_local | EXIT | 379 | 0.00% | 96 | 7 | 927 | 54 |
| risk_quota6_original | F0 | ENTRY | 537 | 9.95% | 0 | 0 | 20236 | 1044 |
| risk_quota6_original | F0 | EXIT | 377 | 0.00% | 95 | 7 | 868 | 43 |
| risk_quota6_original | H2 | ENTRY | 540 | 10.00% | 0 | 0 | 20208 | 1045 |
| risk_quota6_original | H2 | EXIT | 372 | 0.00% | 94 | 7 | 918 | 58 |
| risk_quota6_original | X_local | ENTRY | 529 | 9.97% | 0 | 0 | 20186 | 1043 |
| risk_quota6_original | X_local | EXIT | 377 | 0.00% | 96 | 7 | 996 | 49 |

ENTRY配對中位約10%的代理上行只涵蓋實際後來成交且仍在同一狀態窗口者；大量未形成需求／無完整trace的事件不在此分母。不能說全部恢復慢3天就能多賺10%，更不能將事件報酬相加。五日相反方向轉移只描述價格探針反覆，UNKNOWN／原日曆缺口／期末不足保留CENSORED，未將未知當False；不能把此條件計數當獨立勝率或直接估計反覆交易造成多少損失。實際循環成本另表，不作其因果成本。

## 年度、個股集中與稀疏性

下表是事件數集中，不是獲利貢獻或選股白名單；同一天的市場切換會同時影響多股，碼日／市場日／帳戶事件分母不同。每年每股完整明細都保存，沒有按表現挑年份／代碼。

| 候選 | 版本 | 方向 | 最大事件數股 | 占比 | 前三股占比 | 最大事件年份 | 占比 |
|---|---|---|---|---|---|---|---|
| risk_quota6_original | H2 | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.25% |
| risk_quota6_original | H2 | EXIT | 8201 | 7.57% | 20.83% | 2024 | 16.23% |
| risk_quota6 | H2 | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.20% |
| risk_quota6 | H2 | EXIT | 8201 | 6.53% | 18.06% | 2024 | 16.49% |
| risk_quota6 | X_local | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.19% |
| risk_quota6 | X_local | EXIT | 8201 | 7.41% | 20.17% | 2024 | 17.80% |
| risk_quota6 | F0 | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.20% |
| risk_quota6 | F0 | EXIT | 8201 | 6.59% | 18.21% | 2024 | 18.10% |
| RISK_probe | H2 | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.22% |
| RISK_probe | H2 | EXIT | 8201 | 8.80% | 24.23% | 2024 | 15.22% |
| risk_quota6_original | F0 | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.26% |
| risk_quota6_original | F0 | EXIT | 8201 | 8.08% | 22.34% | 2024 | 18.64% |
| RISK_probe | F0 | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.23% |
| RISK_probe | F0 | EXIT | 8201 | 8.45% | 23.16% | 2022 | 15.47% |
| risk_quota6_original | X_local | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.25% |
| risk_quota6_original | X_local | EXIT | 8201 | 7.07% | 19.22% | 2024 | 17.68% |
| RISK_probe | X_local | ENTRY | 2360 | 0.38% | 1.11% | 2023 | 21.26% |
| RISK_probe | X_local | EXIT | 8201 | 7.47% | 20.31% | 2024 | 17.65% |

非零訊號、委託、成交與post-exit分母遠小於總事件數，尤其F0訊號及長20session窗口稀疏。不能將UNKNOWN當作確定沒機會，也不能用大量未觀察ENTRY對低錯失率作保證。原H2三套完整帳戶已證明1.00提價較各自F0減少約3.75%～6.84%複利，原X_local歷史有改善而已曝光2026診斷較弱，均直接引用原身份；本輪不重算、不以它們或新增事件代理改winner。

## 結論與延續

假說分判：狀態切換後存在可觀察需求與執行時差、以及價格探針反覆，獲描述性支持；延遲本身造成可追回的策略損失、提早退出／加速恢復能改善複利，證據不足。弱勢退出的可觀察新trace多同日，恢復方向混合長期無target與未成交，不支持現在統一縮短確認或再提價。**本輪沒有提出有足夠證據的單規則變更建議**，保留原策略及原H2負結果；未因資料不全而重跑帳戶補trace。

重現入口：`python CODE/transition_attribution.py`同身份精確REUSE；`python tools/transition_attribution_results.py describe`只從保存事件產生本報告／補充表，`verify`核保存產物。原一次共享join已完成；[CORRECTIONS](CORRECTIONS.json)只補helper指出的反轉缺訊及排除費用對帳／原2UP確認欄，不重做原事件／帳戶join。finalize是此次未發布暫存結果的窄修相容入口，已定稿後直接REUSE，不作一般改研究身份工具。

[VERIFIED](VERIFIED.json)已核523,935事件、17,094循環、九帳戶、原分類／PIT／窗口／價格比值、分母、去重、費用與summary；12新增合成案例／package與本次精確source CI另列[TASK](TASK.md)。原204未受影響測試沿前案PASS，不為新leaf模組本地重跑；現行CI仍正常跑全套，不關閉／改workflow。observed runtime／root/helper tokens及成本UNKNOWN，Jev0；Gateway／Workboard／治理修整未操作。2026既有已曝光分類不變，本輪新增／載入0。

限定歸因已完成，原Writer停止。成果source：`1aaa6e9abd6ba552f400607018c0b44b3102ac18`；[完整差異](https://github.com/WCDAI-0319/003_AI_Stock/compare/b57575e912418fbeaca1317bc2a30baacc3a58e3...1aaa6e9abd6ba552f400607018c0b44b3102ac18)。[CI39449711710](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/39449711710)對精確source completed/success，實際job log確認216 tests／168.076秒及package PASS；本機12新增測試、保存產物／補充表／111連結亦PASS。最後純敘事closure引用source CI，未另跑CI，不稱closure自身PASS。LOCAL_VALIDATION.ci=PENDING保留source提交前快照，當前終態以同TASK／STATE為準。

原Agent／總管可據本報告決定下一個已授權增量；本次不自動發布或啟動。沒有足夠支持的新規則建議、沒有策略收益宣稱；資料追蹤UNKNOWN與描述性代理限制均保留。
