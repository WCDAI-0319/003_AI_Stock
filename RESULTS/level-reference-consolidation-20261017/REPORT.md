# L級引用、接受快照與低重讀交付

狀態：COMPLETE，原Writer已停止，供Read。固定INPUT aed4c33fb85215beb74c92c41f8511509b76ca03；先push受理e6754e2e6094f2691bacead51efae4c792dd5d30，再實質工作。唯一正式Writer原/root；只有1位既有L1唯讀helper，無新agent／第二輪治理review／API／研究。

| 已滿足、直接沿用 | 來源／處理 |
|---|---|
| work_classes L1～L6→profile→model/effort、governance impacts；kind只選Skills | 現有AI_RUNTIME_LEVELS／SKILL_ROUTING_POLICY已符合，兩檔未改；runtime來源blob仍4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c |
| 5自動＋L6封印、priority/class、OR、依賴／scope與唯一Writer | 沿前案正結果及必要受影響回歸，不重新設計／新平台 |
| 前案148測試、原生回收及Jev API成功 | 原RESULTS/cost-aware-agent-routing-20261016與原JEV_LIVE保留；沒有本機再跑148項／原生smoke／新API |

| 實際缺口 | 修改 | 證據 |
|---|---|---|
| 普通治理仍用可變profile名字判自動／封印 | AGENTS／contract／workspace／planner引用L級；profile/model/effort僅解析產物及請求／歷史快照 | 既有L1原生回7字面位置，主Writer核必要位置後全部整合；HELPER_NATIVE |
| L6原先依所映射profile的automatic，換到自動profile可能放行 | _automatic以L6語意保持封印，legacy/manual仍受限 | 新fixture把L6指向自動runtime，route／plan均automatic=false，明示profile也不解封 |
| 新派工／既有接受配置未有明確版本區分 | 一份同TASK runtime_plan保存完整runtime_snapshot、mapping_digest、解析L及plan_digest；新工作用現行來源、舊快照續作明示原task／digest | 同來源fixture主／子同時更新；舊route默認拒過期，明示原接受snapshot仍原值；跨task／改內容拒絕 |
| agent復用及OR只看profile字面 | 比完整profile/model/reasoning與接受來源身份；配置未知且無並行條件就明記阻擋 | 相同L／相同profile但model變更，舊agent不復用且OR觸發；observed仍UNKNOWN |
| 每小步重分類／讀取的風險 | 一批L3主工作＋L1定位，同task／同指紋／同級別批次重用解析；改映射失效，不建global cache | 本輪RUNTIME_PLAN同批復用命中、同plan_digest；只有1次既有L1 followup，非逐grep派工 |

## Fixture與接受身份

[tests/test_routing_plan.py](../../tests/test_routing_plan.py)新增4方法先4FAIL、最小修改後15PASS；另將接受route套到別task的斷言先1FAIL再補guard，仍15PASS。最後只跑受影響4模組46 tests in0.181s PASS，不在本機重跑148全套。

| Fixture | 已驗證結果 |
|---|---|
| 僅改L3對應profile中的model欄位（測試副本） | 新主建議與child同步解析新model；原snapshot逐欄保持；固定規範無需改 |
| 同task／同指紋與新task／新映射 | 同批resolution_reused=true；新task或新digest重解；過期route及跨task接受route拒用 |
| 已接受續作 | 以原plan＋accepted_mapping_digest使用原model；不把新映射套進舊TASK／receipt |
| L6改指向自動runtime＋manual相容 | L6仍requires_user_decision／execution_allowed=false，legacy manual未放行 |
| 同L／同profile、不同model的既有agent | new_agent_required，且不同所需配置觸發OR；沒有宣稱effective已切換 |

當前接受映射digest：eac030bbc08dab928665c5dfc3d4a7e3d53d31fc3dc9adb07db993ecb60ccc82；原runtime blob4f56db0...；[RUNTIME_PLAN](RUNTIME_PLAN.json)為本TASK接受／解析快照，沒有另一份可變模型表。主意圖recommended_main_work_class=L3，child work_class=L1；真正原生請求及解析model/effort保留在HELPER_ROUTE／NATIVE，observed獨立。舊snapshot／receipt／INPUT／程式與模型凍結未改寫。先前沒有mapping digest的舊紀錄維持原始身分，恢復時查原TASK／commit接受配置，不能從新L字面推定。

一次重用解析是Python層的結果復用，不是LLM prompt cache命中或實付省費證明。必要的JSON讀取保留，沒有微型I/O框架重構。

## 原生分工、成本與界線

本輪原生只用collaboration.followup_task復用/root/routing_inventory；適任既有L1、先前結果已保存、舊請求配置與未變的runtime blob相符，無更配／新spawn。主L3與子L1的所需配置不同且可安全並行，所以沿OR派出。四檔返回前hash未變；主Writer整合7字面位置，helper無寫檔／測試／完整review。原生結果直接見[HELPER_NATIVE](HELPER_NATIVE.json)，沒有以Python輸出冒充native。

root／helper實際model／effort／token、有效agent config優先序、LLM cache命中、實付價格／credits皆UNKNOWN。helper估60秒是事前估計；只保留返回記錄時點，不編造active CPU或節省百分比。請求配置匹配不認證宿主，hash亦不認證user同意。L6將來的同意須綁具體task/subtask/scope及當時解析配置／digest；新映射不繼承、沒有永久解封flag。

## 驗證與發布

本機受影響46項PASS；package PASS（726來源身分／17計算檔／4凍結profile，無simulation）；一次文件／scope一致性及119個相對連結PASS，普通規範無可變profile/model字串，原映射blob4f56db0...及skill policy未改。詳[CHECKS](CHECKS.json)。成果source **ec6052cefcd3aed9ba793d2f99c353ec0966f71b** 已Push main並核remote相同；[exact-SHA CI 38932130368](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38932130368) completed/success。CHECKS為source發布前快照，最後CI以本段／STATE為準。正式工作已停止；最後敘事closure引用source CI並skip，不稱closure自身跑過CI。純文件closure skip；本輪無策略／回測／候選／Champion／FREEZE／002修改，後續市場／個股狀態×入場品質×退出研究未啟動。
