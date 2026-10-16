# 成本導向唯一配置與Planner外派

狀態：COMPLETE，原Writer已停止，供Read。固定task cost-aware-agent-routing-20261016；accepted INPUT862264fa54544cc1f2364c9745fc0d1cae86a1e9，受理99a3f31e5b734676b3e05e7b7ebfcee3db0b687b已先push／核remote，再實質修改。原Writer單獨改正式檔，沒有新策略／回測／Candidate／Champion／FREEZE／002變更。

## 唯一對應與權限

以下為本輪交付快照；[AI_RUNTIME_LEVELS](../../CENTRAL/AI_RUNTIME_LEVELS.json)是日後唯一映射來源。kind只選Skills，不以research/code全套High。L4是已定位且一般方法不足的深入debug，L5是方向／架構／證據取捨未定，並非跨模型單一直線能力排名；兩者要具體理由。

| class | 唯一profile | model / effort | 權限 |
|---|---|---|---|
| L1 | LUNA_HIGH | gpt-6-luna / high | 自動 |
| L2 | SOL_MEDIUM | gpt-6.1-sol / medium | 自動 |
| L3 | SOL_HIGH | gpt-6.1-sol / high | 自動 |
| L4 | SOL_XHIGH | gpt-6.1-sol / xhigh | 自動 |
| L5 | ASTRA_MEDIUM | gpt-6-astra / medium | 自動 |
| L6 | ASTRA_XHIGH | gpt-6-astra / xhigh | 封印，具體scope須user同意 |

未知／多重／衝突class不默認High。--deep只能搭L4及理由；明示profile不能把另一個active配置塞入原class。ASTRA_MEDIUM自動權限依本次使用者最終定稿，沒有實際使用Astra；ASTRA_XHIGH仍automatic=false且不能準備自動子派工。若要用，Codex須先給具體問題、已試方案／不足、預期交付、可得成本，再由user明示同意本scope，宿主才可在範圍內執行；無永久解封flag。Max／Pro與原manual維持受限；LUNA_LOW／MEDIUM等legacy保留原model/effort但不作常態自動eligible，舊receipt不改寫／不暗轉。

治理priority與class獨立：必修錯字仍L1；Markdown內授權、INPUT／狀態／寫入／外派相容規則是L3邊界，不能當L1格式。工具要求fix_priority／fix_reason／governance_impact成組並與class相符；必修先做，順手修限同scope，暫不修只列理由且不啟動。格式／副檔名不作規則影響判定，語意由主Agent明示，工具不假裝自行理解任意文件。

## 主建議、子target及OR實證

主Agent的recommended_main_profile/model/effort及原因，在route／prepare／同TASK保存；預覽若未提供則UNKNOWN，準備派工須補，不會機械取child最高或熱切root。例：本輪root建議L3 SOL_HIGH負責模型自動權限與相容性；字面定位child是L1 LUNA_HIGH；同scope治理審查child為L3 SOL_HIGH。root的當前請求基準來自本任務SOL_HIGH要求，宿主實際requested/effective配置未獨立認證，observed仍UNKNOWN。

| 子工作／依賴 | priority／class／target | OR與執行 | 回收與整合 |
|---|---|---|---|
| 5檔字面引用批次定位；新route通過後 | 必修；L1 LUNA_HIGH | 安全並行＋異profile皆成立；新spawn/root/routing_inventory，fork=none，gpt-6-luna/high | 8字面位置；採7相關引用修改，AGENTS Git提交規則那行保留。INVENTORY_NATIVE保存compact返回與scope hash |
| 新映射／權限／相容性審查；patch完成後 | 必修；L3 SOL_HIGH | 同profile但與parent報告可安全並行，OR成立；followup復用/root/governance_review，保留前次請求SOL_HIGH/high | 實際followup回1項P2；parent採納並先RED→修正→11PASS，見REVIEW_NATIVE；不重審舊整鏈 |

第一個helper未復用舊Sol，因followup沒有更配能力，不能拿Sol冒充Luna；第二個scope復用已完成且結果已保存、上下文適用的既有Sol。profile匹配只證明請求配置可復用，effective／agent config優先序仍未認證。兩個helper皆唯讀，主Agent不重做字面定位工作，只核必要位置後負責規則修改。

原生review指出：同profile／非並行分支原先會忽略未完成依賴，主Writer補一個斷言先1FAIL、最小調整分支順序後11PASS in0.036s；無二次review。合成案例也驗：異profile但未完成依賴→after_dependencies、不可硬並行；同scope寫入衝突→blocked_scope_conflict且不ready；同profile無並行則parent_inline。OR決定必須外派，依賴與寫入權限決定何時可派，沒有加入未授權省費否決。相同class零碎讀取批次成一份packet，read_scopes去重。主Agent原生呼叫／回收是必要承接，工具計算OR／schedule但不是自動supervisor；runtime execution_allowed不是任務權限。

## 成本、請求與觀測

| 項目 | 估計／已知 | 實測／限制 |
|---|---|---|
| 單線vs批次 | 單線少child上下文，但異profile仍按user OR外派；L1五檔一包，L3八檔固定diff，不fork全歷史 | 實際1個新Luna＋1個既有Sol followup；沒有六模型benchmark／重複研究 |
| root／child輸入、輸出／推理、cache、回收／重試token | 各自UNKNOWN；不假設cache命中 | 宿主未提供用量遙測；不能宣稱省X% |
| 模型價格／訂閱credits | UNKNOWN；未查價，未把API費率當訂閱實付 | 沒有購買／加購；沒有編造本輪實付 |
| helper牆鐘 | L1估120秒、L3估180秒，估計而非已實現節省 | 保存返回觀測時點，精確啟動／active CPU UNKNOWN |
| root | 本任務建議SOL_HIGH/high；不重啟／換Writer | observed model／effort／token各UNKNOWN |
| L1 child | spawn明示gpt-6-luna/high | effective model／effort／token各UNKNOWN |
| L3 child | 復用原spawn請求gpt-6.1-sol/high，followup不更配 | effective model／effort／token各UNKNOWN |

Jev依既有loader／fallback／不擴權邊界保留，唯一class下explicit/adviser/material-change皆不新增合法選項；有觸發時UNIQUE_ROUTE skip（明示profile維持EXPLICIT_PROFILE語意）。本輪API0、未讀Jev憑證檔；原認證／Schema成功證據復用[原JEV_LIVE](../c1-integrate-preopen-jev-20261016/JEV_LIVE.json)。Jev不判斷class／agent數／任務授權，不選研究Candidate。

## 驗證及剩餘邊界

11新行為case先RED（16 failures含subtests；歷史packet相容case可PASS），最小實作後11 PASS in0.037s；原受影響dispatch14、Jev-auto6、handoff11 PASS。舊Jev Adapter transport／Schema／fallback測試未改，不為唯一映射製造API需求。已完成研究／前案原生事實復用，不跑舊完整策略。

最後本機門檻PASS：148 tests in133.894s；package核726來源身分／17計算檔／4凍結profile及既有receipt（無simulation）；一次文件一致性114相對連結及修改範圍PASS。詳細[CHECKS](CHECKS.json)。既有137測試的前案成功事實保留，這次同一既定套件入口跑新source相容性，沒有重跑策略帳戶／研究。

成果source **ef6b60c32ae235bd6bd4e91894d30a46fda027e0** 已Push main並核remote相同；[exact-SHA CI 38928567433](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38928567433) completed/success。本輪正式工作已停止；最後只有STATE／TASK／REPORT／導航的敘事closure，[skip ci]引用source CI，不宣稱closure自身跑過CI。沒有新研究啟動。

工具可強制唯一映射、metadata一致、OR與依賴／scope衝突、packet digest與回執關聯；主Agent負責正確語意分類、scope授權、實際原生呼叫與交付整合。呼叫者提供的config／receipt不等於宿主認證，未讀到effective configuration就UNKNOWN；它不是新排程平台、授權鏈或OS sandbox。
