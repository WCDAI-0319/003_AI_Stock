# tw-193-holdings15-deterioration-overlay-20261112

task_id: tw-193-holdings15-deterioration-overlay-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 094c9a1d73a0b95652903be7cdd33e4962a75d40
predecessor_task_id: tw-193-ignore-subshare-position-cap-20261112
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_state_blob_sha: c491b9a4ca5b66a54d334ef126eb57a37232ba95
predecessor_task_blob_sha: 6fdebd70eb11a465d36ea86f8d0603281ba53f48
predecessor_research_sha: c935548b0cfac21ca7d16c54f65c65b260aa0f0e
predecessor_ci_run_id: 43230080934
roadmap_reference_sha: 3ca46279feb163d22d0d877cc9a5a09ac0442745
spec_reference_sha: e40437bd6ade0cbaeb863567ccf06ffaa4248c20
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
roadmap_alignment_publisher_review: PASS_193_USER_SELECTED_BASELINE_AND_PORTFOLIO_CHANGE_RISK

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
writer: C_AIStock_2
writer_stopped: true
accepted_input_blob_sha: e805730ea78e8ef2b5c8e0b62a30e43fc3a70f92
completion_sha: 6b99859d274f459b86a7d076f0fbf944fbd7e2cb
ci: PASS_SOURCE_43238946850

- 預計交付：以使用者選定之193「無每日票數上限＋持股15檔＋不足1股不占位」為固定新研究基準，持倉集體變化／加速度與市場快速惡化警報的完整配對帳戶、收益風險與重入代價、穩健性及可採或負結論。
- Roadmap 對應：193進攻策略驗證／風險與執行落地；前案plain_15完整帳220.566153倍、年化82.2430%、回撤-52.4960%、勝率42.8707%已完成。用新的基準直接驗證持倉自身惡化的防禦增量，不再重選8／12／15／20上限或回到不足1股考古。

## 發布者審核

PASS：已讀最新Roadmap／SPEC及前案TASK／STATE，前案完成停止且source CI已核成功。本單直接交當前主線完整帳戶與可驗收增量／負結論；使用者已授權此新研究方向與兩案派工。固定規格：[INPUT](INPUT.md)，狀態：[STATE](STATE.md)，原Writer唯一接球。以下為執行範圍，不另建Plan或registry。

## 使用者決策與新基準

使用者本輪原話：「那就改成這一版，因為這樣就不會有之前的一些零散碎骨的問題，對吧。如果是的話，那就以這版出發，然後把零零三跟零零四的下一步派出去。」協調端已澄清：不足1股只不占持股名額，估值／數量仍留帳，不等於已清掉或認證真實畸零權益。依本次授權正式改用新**研究基準**：193原訊號＋取消每日15票／操作上限＋最多15個>=1股代碼；同股當日買賣／整零拆單操作統計一次、費用逐票照算。不是最多15張委託，也不是忽略全部零股。

選定前案account_metrics.csv的plain_15（2017–2025富邦牌告成本、100萬元連續複利）；無上限帳及原每日15票帳保留歷史對照。研究基準指標只作模型假設結果，不稱新正式實盤績效；機器可讀決策指標見MODEL/research_baselines/193_holdings15_20261112.json。先驗原帳、源碼、資料和設定hash，精確復用plain_15；可做必要重現驗證，不重掃持股上限。新15檔不得盲改signal或權重以強行出15檔，須沿已測planner／slot／未成預留及事件例外。原紙上帳本、排程、FREEZE及舊已接受任務保持原身份；研究基準採用不等於紙上runtime已部署，若需要切換須先交可驗候選及接續影響並循原紙上維運入口處理，不能用研究讀取／選參2026。

## 警報：持股本身的集體變化率

用盤前當時已知的持有部位（不足1股不參與檔數breadth；仍核估值）、前一交易日及更早來源，建立少量可重算訊號：
- 持股漲跌／跌破自身短中期趨勢的檔數比例及其變化，觀察是否同步轉弱；同時按前期持倉價值加權，免被小部位放大。
- 自己持股投組的短期報酬／下跌速度、相對0050表現之惡化及加速度；分訊號水準與訊號變化，不只看單日跌幅。價格／權益假動作不可當集體暴跌。
- 以固定前一期可得的權重／同一觀察籃子計算短窗口的價格變化，另外分解換股／再平衡造成的成分效應，不能把當天賣掉輸家後的breadth改善當恢復。缺值、空倉、樣本不足與少數持股需明確UNKNOWN，不可默認綠燈。
- 市場變化可用003自己的0050／市場歷史可得資料作對照，不匯入002 GIM或004訊號定義；警報是觀察到惡化而採取動作，不是事前保證能預測崩盤。

先在同TASK以理由固定少量窗口／閾值／組合，完整歷史已看過不稱全新OOS，不按年份最適化；同級小工作合包。避免大量掃參，保留未支持的方向。

## 完整帳戶矩陣與實際動作

至少四個相同新基準的配對：不加新警報、只加持股變化警報、只加市場變化警報、兩者合用；舊193已有防禦規則的行為保持可追，若替換而非疊加須獨立標清，不能把兩次減碼當新警報效益。訊號 × 動作交互以少量有支持版本進行，先試停止新買／縮小新增額度與必要漸進減碼，避免一律全撤；較強動作需以完整帳戶證明，回撤改善不得掩蓋複利崩壞。

明確決定「何時警報、減哪些、減多少、怎樣恢復」，同一規則對買入／續抱／退出／再入公平，恢復採有限確認／緩衝防反覆打臉而不無限延遲。盤前一批、無日內追加，次日成交與T+2／買力／限價／量能／零股及未成條件維持新基準。不能藉取消票數限制當成必成；未成交賣單仍占15檔名額。

**每一候選從2017起完整重跑自己的連續帳戶**；警報必須用該候選當時實際模擬持倉動態計算，不能拿基準／未來持倉警報直接套所有候選。帳戶減碼改變持股與下一次訊號，這個回授、空倉恢復、槽位、交割、交易成本都要重算。凍結基準持股籃子的訊號只能作外生對照診斷，不作冒充自身持倉警報。

## 驗收、交付及邊界

以扣成本CAGR／逐年／期末倍數、MDD／尾部損失／恢復、勝率／完整持倉中位報酬、集中／大贏家保留、曝險／現金／機會錯失、操作去重／原始票、費稅／滑價壓力、誤警報／換手／重入延遲及反彈捕獲完整比較；同成本0050、無票無持股上限及原每日15票對照精確復用。將警報附近的回撤、減碼後反彈、後續報酬及成本分開，不能只以命中幾次大跌或全期終值稱改善。

保留原日線主情境及前案零股未成／容量壓力作必要穩健性，尤其不隱藏plain_15在M情境的低報酬；壓力假設不是零股必不成交。資料代理只限制對應正式宣稱，不能把全公司行動補齊作新警報研究前置。依時間先後與合理相鄰參數檢查，不用2026，不改舊數字／紙上帳／券商。可採取捨或無增益均可結案，但要交可重現完整帳戶與原因，不以局部訊號／測試數／CI代替收益結論。

原C2唯一Writer／共享資料計算者，先核原thread與本機／遠端在途範圍，固定INPUT blob真受理後先同步回執，再完成有限回測、獨立核帳、必要測試、package／source CI、推送及遠端讀回。普通決策／負例／修正自行處理到完整結論，不等一般Go；不得另開計算Writer、不改002／004、不付費／LIVE／Library。宿主無原C2工具保持BLOCKED_NATIVE，requested與observed不混。配置L3 SOL_HIGH沿映射，新問題要另分類記原因而非盲升L6。

| 工作包／依賴 | 接球 | 交付 |
|---|---|---|
| 新基準接線與復用 | 原C2 | plain_15身份／已批准配置／不重選上限 |
| 警報與因果時鐘 | 同C2 | 持倉變化、成分效應、市場對照及有界協定 |
| 完整矩陣／恢復，依賴訊號 | 同C2 | 每候選自己的持股回授與連續帳 |
| 核帳與交付，依賴主帳 | 同C2 | 逐年風險報酬表／穩健性／source CI／推薦或負結論 |

建議本案單線：共享planner、持倉訊號及帳務相依；與004可各自由不同原Writer獨立進行，不共享策略／資料／費率／現金。預估牆鐘／tokens UNKNOWN。

## 原生狀態

Git發布不代表受理；本環境無原thread直接啟動工具，不另開同名Writer。接手後在本TASK記accepted INPUT blob／回執／配置／結果，做到底至具體結論或外部阻塞。

## 原生受理

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 於使用者本回合 `01a1d026-231b-7232-a045-4ec6282f3b3c` 受理；時間 `2026-11-12T22:26:13+08:00`，固定 INPUT blob `e805730ea78e8ef2b5c8e0b62a30e43fc3a70f92`。前案停止及兩 blob 已核，observed 模型維持 UNKNOWN；單 Writer、2017–2025，紙上帳本與排程不動。

## 本機結果與核對

原C2精確復用15檔plain／M基準，完成9個候選完整連續帳，逐日依各自持股計算訊號；持股停買日線174.30倍／回撤50.58%，基準220.57倍／52.50%，兩者合用58.50倍。第一輪恢復死鎖已標REJECTED並以獨立recoveryv2身份重算，修正屬後驗。逐日持倉與訊號、限價／槽位／現金／費稅及9帳核驗通過，7邊界測試、repo 570及package PASS；待source CI。結果限模型，不改正式紙上帳戶／排程。

## 完成與驗收

原C2完成 [研究報告](REPORT.md)、9個自身持倉回授候選及同條件基準、歷史／壓力比較。持股警報日線174.30倍／最大回撤50.58%，原基準220.57倍／52.50%；本組規則不建議採用。來源提交 `6b99859d274f459b86a7d076f0fbf944fbd7e2cb` 的 [GitHub CI PASS](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43238946850)；本機570項repo、package、7項邊界及9帳逐日訊號／帳務核驗通過。樣本內、合成權益、實際零股及券商成交限制保留；紙上帳本及排程未改。
