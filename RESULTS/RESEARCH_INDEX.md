# 研究、結論與歷史索引

**2026-11-17：選股×進場×市場長線研究修正版。** 24設定／19路徑、39成本帳、45帳核對、597測試；最高新完整持倉淨勝率41.22%，未達75%。兩狀態問題已修，v1保留並SUPERSEDED；正式策略未切換。[REPORT](tw-entry-selection-market-longrun-20261117/REPORT.md)／[TASK](tw-entry-selection-market-longrun-20261117/TASK.md)／[STATE](tw-entry-selection-market-longrun-20261117/STATE.md)。

**2026-11-05：六檔近期進場日診斷完成。** 假設11/5當期資料於10/29已知，10/30起100萬元空倉同帳戶連跑五日：冠西電／東台／德淵模型首買10/30，華經11/3；廣豐／永擎窗口內未入選。歷史真實決策不可認證；24票／20模型成交獨立核帳與7測試通過，原11/6清單／v2狀態未改。[六列表與假設](c1-target-research-20261026/RECENT_ENTRY_REPORT_20261105.md)。以下為歷史階段。

**2026-11-05：當期官方資料＋最新清單＋v2狀態已完成。** 正常官方全市場入口補228歷史交易日，合244日來源核驗，390／390月份來源齊；原343缺口解除、全997本國上市股保留。實際一次新1m空倉決策：11/5→11/6，6檔11票PLANNED／含成本942,827.89元，尚未送單。45測試與12封存檔離線重驗exit0／READY，審閱P2已修且全來源重驗不改數值。舊19碼／403帳不變；本checkpoint完成，未啟60日／LIVE，原完整實股比較goal仍false。[具名清單／狀態／一鍵驗收](c1-target-research-20261026/CURRENT_PLAN_REPORT_20261105.md)。以下為歷史階段。

**2026-11-05：4582／2026-08使用者CSV已接入。** 21日價量及已知事件核驗，47／390月份可用、28檔仍待完整歷史；0HTTP重試、0委託／狀態，12＋4測試通過。[來源准入與最新差異](c1-target-research-20261026/SUPPLIED_4582_CSV_REPORT_20261105.md)。

**2026-11-05：當期來源接線已有11/5行情及993對營收；完整票單尚受阻。** 官方暖機查詢307安全拒絕後停止，28檔價格／首次交易歷史未驗收；23新測試PASS／實際預檢exit2，未縮名單、未產委託或狀態。舊策略／403帳及前36項驗收保持，未啟60日／CI／LIVE。[最新合併報告與來源缺口](c1-target-research-20261026/CURRENT_OFFICIAL_SOURCE_REPORT_20261105.md)。

**2026-11-05：可攜160入口兩日真資料驗收通過。** 原凍結函式與wrapper各2040目標／10票／控制器續接完全相同，36測試與package通過。行情截至10/12，營收為2025年底舊代理快取，非當期訊號。交割／交易軸分離，舊403帳本未重播；未啟新資料採集、60日或LIVE。下一步待當期來源及first-seen留存起日決策；原完整實股比較仍未完成。[報告／命令／證據](c1-target-research-20261026/PORTABLE160_REAL_DATA_ACCEPTANCE_20261105.md)。

**2026-11-05：已接入台光電來源選擇，完成自有持股136日來源診斷。** 雲品640股付款由公司年報補核，前111日不重播、續25日；136日／183筆保存成交與現金／股數／NAV獨立核帳通過。現帳停在2017-07-26，下一事件嘉澤423股缺合格付款日；第三方完整表格快取的來源延伸待決，未套用。優先29筆現金13通過／16缺口，全部現金元件94；完整策略與0050配對仍未完成。[本批成果](c1-target-research-20261026/OWN_SOURCE_CONTINUATION_REPORT_20261105.md)／[實際來源取捨](c1-target-research-20261026/OWN_FRONTIER_PAYMENT_SOURCE_DECISION_20261105.md)。

**C33/C34：完整新策略卡在可核驗原始條款，原Writer保留並停止等待資料。** 富邦媒原件含7/13／條件式7/14，未擅選日期；銘鈺索引3筆未升成原件；三筆精度來源選擇只列未執行研究假設。嚴格E328／付款86／現金組件80，65單位／46帳戶／263既有測試證據。goal_met=false、completion_sha=null，未啟CI／LIVE，未要求重選B或一般GO。[缺口與接續資料](c1-target-research-20261026/SOURCE_INPUT_BLOCKER_REPORT.md)。


C27–C32：六筆日期差異已核為原模型處理移轉；補三事件停過區間，集保公開查詢交叉確認泓德既知交付日。E328／付款86／現金組件80，策略新版仍未完成。63單位／46帳戶／263測試證據不變，同Writer續補一手事件條款；未啟CI／LIVE。[報告](c1-target-research-20261026/SOURCE_CLOCK_PAYMENT_REPORT.md)。


C25/C26：原件日期328／334，付款86／現金組件80；策略新實股配對未完成。同Writer續作，[目前來源報告](c1-target-research-20261026/SAVED_CALENDAR_REPORT.md)。57單位／46帳戶／263測試證據，0新帳戶／網路請求／CI／LIVE。


C24 [美律日期與配息率修正增量](c1-target-research-20261026/PAYMENT_SOURCE_REPORT.md)：P86、80個現金組件；2025舊網址失效不升級為條款。

C23 [0050新實股對照](c1-target-research-20261026/BENCHMARK_SHARE_REPORT.md)：累計8.622864倍／自身2026+78.178741%，2380日獨立核帳PASS；原1481日前綴保留，策略新配對仍待來源。

C22 [現金事件接線](c1-target-research-20261026/EVENT_ADAPTER_REPORT.md)：11項案例PASS，79現金組件／16明示零，整事件／完整新績效未准入。

C21 [公開股務表單增量](c1-target-research-20261026/FORM_SOURCE_REPORT.md)：30日期頁＋4代碼表單，16精確事件／69欄位增量，現金支付日85；10項解析案例PASS。

C20 [自有帳戶下單與帳務接線](c1-target-research-20261026/BRIDGE_REPORT.md)：18項案例PASS，固定160類別鏈加toy features，0舊帳戶重播。

C19 [帳務frame／快照與2421來源](c1-target-research-20261026/RUNTIME_REPORT.md)：17＋6新案例PASS，認購繳款窗首次取得，普通股交付仍缺；同回合續接controller／Planner，45帳戶不變。

C18 [原股務資料增量](c1-target-research-20261026/NOTICE_INCREMENT_REPORT.md)：23來源記錄／21事件，現金發放日73、股票發放日13；11新增測試PASS，完整新實股帳仍缺精確事件條款，原45帳戶不變。

C17 [共同實股帳務稽核／另版模組](c1-target-research-20261026/SHARE_ACCOUNTING_REPORT.md)：25新小案例PASS／2原件，原45帳戶保留，完整實股對照未開算。

Current C16 originalB approved334-event rights scope:197partialprimary/52cashpay/12cashconflicts; sourcegaps/accessrefusal, no realshare performance oroldwallet replay. Report/sourcecoverage/C16 arelatest; C15 retained. [報告](c1-target-research-20261026/RIGHTS_COLLECTION_REPORT.md)。

Current C15 humanB uncappedcompounding: twofixedexecution sensitivities delivered/fulltape332.928921x/zeroodd253.308603x,4newwallets45accountingPASS/119tests. Realrights334eventcohortnotready. [Breport](c1-target-research-20261026/UNCAPPED_REPORT.md) / [C15](c1-target-research-20261026/LOCAL_CHECKPOINT_015.json) / [data scope](c1-target-research-20261026/UNCAPPED_REAL_RIGHTS_COLLECTION_SCOPE.md). No capquestion/CI/LIVE.

本索引只導航；完整結論、適用條件、失敗原因與限制留在連結的原報告，不另維護 knowledge registry，也不為歸檔再複製報告。

Current C14 real-share/capacity validation DELIVERED, awaiting concrete capitalpolicy: nominaldemandchain/14rawflagsPASS; realentitlements/capacityuncertified; current1m/5m/10m peakdemand6.5431/32.7156/65.4311pctrecordedtape.0newaccounts/replays/quotes,106test evidence/packagePASS. [Currentcapacityreport](c1-target-research-20261026/CAPACITY_REPORT.md) / [C14](c1-target-research-20261026/LOCAL_CHECKPOINT_014.json). C13 belowremainsdeliveredhistory.

Current160x nextstage DELIVERED: truecontinuous289.987522x/2026+80.873024% vscarried0050+78.537140%; freshunchanged/overallgoalnotcomplete.41accountingPASS/97test evidence/packagePASS. Paperpreparationonly, materialcapacityproxy14stockdays/max16.931276. [Currentreport](c1-target-research-20261026/BASELINE160_NEXT_STAGE_REPORT.md) / [summary](c1-target-research-20261026/RESULT_SUMMARY.md).

| 研究／事件 | 狀態／口徑 | 唯一證據入口 |
| C2 SELECT freshness／價格品質 | 2輪／6新增歷史／0新2026；主規則166.306636倍、8/9；六保存核帳PASS雜湊吻合；PIT proxy版本UNKNOWN，tests／package欠驗；sourced10f119已push、CI39946714777帳務0steps未PASS，Writer停止／整體BLOCKED | [REPORT](c2-select-freshness-quality-20261022/REPORT.md)、[TASK](c2-select-freshness-quality-20261022/TASK.md)、[帳戶](c2-select-freshness-quality-20261022/LEDGER_INDEX.json) |
| C1自主三輪：換檔成本／核心配置 | 11新增歷史＋4歷史先凍結的曝光2026，0重跑；新F0漂移＋deadband159.654531倍／8勝、2026+56.4101%仍輸0050；15保存成交核帳PASS，3輪／4診斷已用完的真正價值審查點，原X／Champion不改；source987eec0／CI39760838920帳務未啟動；C2已停止／整體BLOCKED，見TASK | [REPORT](c1-autonomous-roadmap-20261021/REPORT.md)、[TASK](c1-autonomous-roadmap-20261021/TASK.md)、[帳戶](c1-autonomous-roadmap-20261021/LEDGER_INDEX.json) |
| C1資金利用率／有效曝險 | checkpoint交付／Writer停止，source2b352bc，CI39573870478帳務未啟動而BLOCKED；18保存帳戶守恆／市場×品質交叉，2新歷史部分減碼hold均退步（F0142.94、X155.21倍），保留原版；240tests／2核帳／package PASS，0重跑／新2026；精確source CI與停止見TASK | [REPORT](c1-capital-utilization-20261021/REPORT.md)、[TASK](c1-capital-utilization-20261021/TASK.md)、[帳戶](c1-capital-utilization-20261021/LEDGER_INDEX.json) |
|---|---|---|
| C1修復後基準／有界三機制改善 | checkpoint已交付／Writer停止，source8e1b86d；CI39549299404帳務未啟動而BLOCKED／completion null；233tests／14獨立新帳戶核帳／package PASS，另2次意外重跑已揭露並修防護；7修復歷史＋0050forward引用，6來源更新fresh＋5歷史單項＋1交互＋2先選2026；歷史最佳X161.43倍／8勝，新F0最高149.66倍、2026+54.23%仍輸0050；CI與停止狀態見TASK | [REPORT](c1-repaired-baseline-research-20261021/REPORT.md)、[TASK](c1-repaired-baseline-research-20261021/TASK.md)、[帳戶](c1-repaired-baseline-research-20261021/LEDGER_INDEX.json) |
| C1歷史資料完整性修復／固定影響 | 修復與七帳戶checkpoint已交付／Writer停止；source070e955、本機226tests及核帳PASS；雲端CI39544752929帳務未啟動而BLOCKED；六套均8/9、最高161.43倍，無新2026／Champion | [REPORT](c1-data-integrity-repair-20261021/REPORT.md)、[TASK](c1-data-integrity-repair-20261021/TASK.md) |
| C1歷史缺價估值與拒單核對 | COMPLETE／原Writer停止；source53c0246；七固定帳戶、121逐股與532日級保存證據核對PASS，無回測／補價／CI；收益影響UNKNOWN | [REPORT](c1-stale-valuation-audit-20261021/REPORT.md)、[TASK](c1-stale-valuation-audit-20261021/TASK.md) |
| C1雙目標差距／2026落後來源 | 研究交付／原Writer停止；source4a31033、本機221tests/package/帳務PASS，CI39526830534因GitHub帳務未啟動而BLOCKED；六候選2026均輸0050，無新策略 | [REPORT](c1-dual-target-gap-20261021/REPORT.md)、[TASK](c1-dual-target-gap-20261021/TASK.md) |
| C1狀態切換退出／恢復時序歸因 | COMPLETE／原Writer停止；source1aaa6e9／CI39449711710 PASS、216tests/package；523935事件／17094循環／九原帳戶，僅描述性歸因；無新規則／2026／回測 | [報告](c1-state-transition-attribution-20261020/REPORT.md)、[TASK](c1-state-transition-attribution-20261020/TASK.md) |
| 治理去重／真實followup回收（governance-simplification-20261020） | COMPLETE／原Writer停止；source0270ee5／CI39404287434 PASS；204tests/package/139連結與真實兩事件回收；研究／新API0，usage UNKNOWN | [報告](governance-simplification-20261020/REPORT.md)、[TASK](governance-simplification-20261020/TASK.md) |
| 原面板股票×日覆蓋/轉移（c1-state-coverage-20261019） | 2040×2194＝4,475,760；已知3,560,984/UNKNOWN914,776，僅面板診斷，9日曆間隔含只交割日；COMPLETE/stopped、sourcea62cd2d CI39252961036 PASS；零帳戶/模擬/2026，整體狀態Roadmap未完成 | [報告](c1-state-coverage-20261019/REPORT.md)、[TASK](c1-state-coverage-20261019/TASK.md) |
| C1 H2已知恢復買價1.00（c1-h2-20261019） | 三F0對照皆退步；131.055710／141.215690／136.247534倍、各8/9，保留F0；COMPLETE/stopped、source4b351d8 CI39230552620 PASS；3新歷史/4原引用、無新2026/Champion | [報告](c1-h2-20261019/REPORT.md)、[TASK](c1-h2-20261019/TASK.md) |
| C1第三次缺席確認（c1-xlocal-c3-20261019） | 新3帳戶均較原X2複利差；150.954293／159.537667／157.196803倍，9/9、9/9、8/9；原X2保留；COMPLETE/stopped、source28333cb CI39222577696 PASS；無新2026/Champion | [報告](c1-xlocal-c3-20261019/REPORT.md)、[TASK](c1-xlocal-c3-20261019/TASK.md) |
| C1固定25bps/OHLC成本敏感度 | 5新完整/2舊compact25/7原35；X25最高267.02倍，三F0/X均9/9；COMPLETE/停止，180tests/package/獨立核對含compact限制/sourceb2a2725 CI39146279752 PASS；無新2026 | [報告](c1-cost25-20261019/REPORT.md)、[TASK](c1-cost25-20261019/TASK.md) |
| C1 X_local成交路徑穩健性 | 六OLHC歷史帳戶/七OHLC引用；三fullX兩path均9/9且勝自己F0，OLHC最高167.23倍；無新2026；COMPLETE/停止，176tests/package/獨立核對及sourceef104cd/CI39133489100 PASS | [報告](c1-xlocal-path-robustness-20261018/REPORT.md)、[TASK](c1-xlocal-path-robustness-20261018/TASK.md) |
| C1 X_local額外市場／個股條件消融 | 六歷史帳戶、十精確參考；兩消融均不勝完整X，保留原三研究身份；無新2026；COMPLETE/停止，171tests/package/獨立核對PASS，source99767b9/CI39128709328 PASS | [報告](c1-xlocal-state-ablation-20261018/REPORT.md)、[TASK](c1-xlocal-state-ablation-20261018/TASK.md) |
| C1個股風險作用域下X_local退出確認 | 3歷史＋3已曝光2026帳戶；三套歷史9/9、最高168.74倍，2026弱於F0；COMPLETE/Writer停止；本地PASS/source40a35b3/CI39099241827 PASS | [報告](c1-position-exit-confirmation-20261018/REPORT.md)、[TASK](c1-position-exit-confirmation-20261018/TASK.md) |
| 狀態×入場品質×目標移除退出 | 20新歷史wallet；M/I/MI複利均降，X兩基礎候選降、probe未觸發；五候選保留F0，2026復用已曝光診斷；COMPLETE/停止，source52b9486/CI39020644098 PASS | [報告](state-entry-exit-research-20261017/REPORT.md)、[TASK](state-entry-exit-research-20261017/TASK.md) |
| L級單一引用／接受快照與低重讀 | COMPLETE／停止；source ec6052ce／CI38932130368 PASS；46受影響測試，無新研究 | [報告](level-reference-consolidation-20261017/REPORT.md)、[TASK](level-reference-consolidation-20261017/TASK.md) |
| 成本導向唯一配置／Planner OR | COMPLETE／停止；source ef6b60c／CI38928567433 PASS，148測試、2原生scope整合；未跑策略 | [報告](cost-aware-agent-routing-20261016/REPORT.md)、[TASK](cost-aware-agent-routing-20261016/TASK.md) |
| 治理接手／發布保護／原生派工 | COMPLETE／停止；source0bb3b67／CI38922814709 PASS；137測試、唯一原生審查整合，策略未重跑 | [報告](governance-routing-handoff-20261016/REPORT.md)、[TASK](governance-routing-handoff-20261016/TASK.md) |
| C1成交後完整帳戶F0／IDEAL／F1 | 20新wallet；F1歷史五套均降、仍8/9，2026改善只診斷；IDEAL非可執行收益或上界；停在決策點 | [報告](c1-buy-fill-wallet-20261016/REPORT.md)、[TASK](c1-buy-fill-wallet-20261016/TASK.md) |
| C1買單未成交根因／機會成本 | 20份原BUY診斷、原批次0差異；主要模型限價未觸，僅2個後續假說，非新策略績效；2026已曝光 | [報告](c1-buy-fill-rootcause-20261016/REPORT.md)、[TASK](c1-buy-fill-rootcause-20261016/TASK.md) |
| 固定五候選preopen35bps成本壓力 | 全部8/9、2025失敗，無合格；最高失敗151.59×，2026仍輸0050；原策略不改 | [報告](c1-preopen-35bps-candidates-20261016/REPORT.md)、[TASK](c1-preopen-35bps-candidates-20261016/TASK.md) |
| C1 INTEGRATE preopen＋Jev auto | 514.44×／9勝、前綴476.51×；2026+64.58%未改善，集中／cash仍在；非Champion | [報告](c1-integrate-preopen-jev-20261016/REPORT.md)、[TASK](c1-integrate-preopen-jev-20261016/TASK.md) |
| FORWARD.1→RISK→CAPITAL→SELECT（16階段） | RISK492.83×／243.05×各9/9；CAPITAL僅盤前增益，SELECT無；2026未改善，不改Champion、不整合 | [報告](c1-forward-risk-capital-select-20261016/REPORT.md)、[TASK](c1-forward-risk-capital-select-20261016/TASK.md) |
| C1 P4 前綴泛化與可執行候選 | 360.04×／160.52×各9/9，含事後研究族偏誤；2026同P3、未改善；不改Champion | [主報告](c1-p4-walkforward-20261016/REPORT.md)、[TASK](c1-p4-walkforward-20261016/TASK.md) |
| C1 P3 九年全勝下最高複利（MDD不選優） | 464.46×／227.25×，A/B同設定、各9/9；25bps仍9/9；2026僅診斷，不改Champion | [主報告](c1-p3-max-compound-annual-20261015/REPORT.md)、[TASK](c1-p3-max-compound-annual-20261015/TASK.md) |
| C1 P2 年度勝0050下最高複利 | A九年全勝172.07×／110.40×；B385.28×／196.16×，均為有限研究候選；不改Champion | [主報告](c1-p2-annual-alpha-20261015/REPORT.md)、[TASK](c1-p2-annual-alpha-20261015/TASK.md) |
| C1 P1 盤前買力順位與15票配置 | 已完成新候選；378.86×／164.32×，現金／追蹤子目標未改善，不改Champion；2026僅診斷 | [主報告](c1-p1-capital-order-20261015/REPORT.md)、[TASK](c1-p1-capital-order-20261015/TASK.md) |
| 目前 C1：執行、資金活化、15／20／25／30 與局部風控 | 已完成；目前採用版本，歷史選參數、2026 已曝光診斷 | [主報告](c1_execution_activation_20261014/REPORT.md)、[逐日明細索引](LEDGER_INDEX.json) |
| 初始三候選 | 舊研究，當前僅 C1；不能直接當目前版本 | [原封存報告](../HISTORY/research_snapshots/initial_three_candidates/REPORT.md) |
| C1 訂單上限初次比較 | 舊搜尋；實際限制／資金口徑須看原文 | [原封存報告](../HISTORY/research_snapshots/c1_action_limits/REPORT.md) |
| 四組獨立策略與閒置資金 | 舊研究；後續已修正成交／交割口徑 | [原封存報告](../HISTORY/research_snapshots/c1_independent_cash/REPORT.md) |
| 盤前／交割帳務修正 | 舊基準；保留兩種資金政策沿革 | [原封存報告](../HISTORY/research_snapshots/c1_corrected_20261013/REPORT.md) |
| 當時 2026 單年診斷 | 已曝光；不能當新的 OOS | [原封存報告](../HISTORY/research_snapshots/c1_forward_corrected_20261013/REPORT.md) |
| 2024／2026 歸因與改善假說 | 已完成診斷；假說與已測結果分開 | [改善計畫](../HISTORY/research_snapshots/c1_2024_2026_plan_20261013/FINDINGS_AND_IMPROVEMENT_PLAN.md) |
| C1 後續診斷 | 已完成；復用原結論與明細 | [原封存報告](../HISTORY/research_snapshots/c1_diagnosis_20261013/REPORT.md) |
| 風險控制、撤出／再進場與狀態切換 | 已完成舊輪；須依新差異才重測 | [原封存報告](../HISTORY/research_snapshots/c1_risk_2341_20261014/REPORT.md) |
| 003 初次移存與驗證 | 已完成；不是新研究 | [搬遷紀錄](../HISTORY/repository_setup_20261014/STRUCTURE.md)、[原驗證紀錄](repository_setup_20261014/REPOSITORY_CHECKS.json) |
| 文件合併、精簡派工與 Jev 接線 | 已完成，未改策略；真 API 認證未驗證 | [TASK](project_structure_20261014/TASK.md) |

大量舊試驗／快取與未搬入證據，按 [LOCAL_EVIDENCE_INDEX](../HISTORY/LOCAL_EVIDENCE_INDEX.json) 的名稱與身分回查，不整樹讀取。上述 HISTORY 連結指向既有封存原檔；新研究報告直接留 RESULTS，索引不複製檔案。

新研究完成只加一列；結果不佳或淘汰同樣保留原報告。重新研究需在 TASK 指明相較已完成工作有哪些新輸入／規則／假設差異。

- 2026-11-16：[193修正版共同基準與新增風控／A-B裁決](tw-193-repaired-baseline-risk-increment-20261116/REPORT.md)：10個新增策略帳＋1個0050壓力公平帳，A未達標、B僅樂觀代理達標，沒有合格雙臂；不採納新機制，RESTRICTED_PROXY_ONLY。

- 2026-11-17：[高勝率架構與參數面](tw-high-winrate-architecture-parameter-study-20261117/REPORT.md)：79訓練格／62交易路徑、33全期帳與39帳核對；US/W有條件增量，75%未達、不採用新版本，不稱193天花板。
