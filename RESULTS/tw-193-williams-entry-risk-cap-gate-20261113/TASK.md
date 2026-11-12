# tw-193-williams-entry-risk-cap-gate-20261113

task_id: tw-193-williams-entry-risk-cap-gate-20261113
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: db875065df3b16776aad1ef59dfa83c07946692b
predecessor_task_id: tw-193-williams-position-sizing-20261112
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_input_blob_sha: 7c6cdfd28afc4025ca218cee262883e22778c303
predecessor_state_blob_sha: e9b4bedde915bdbbba7b5f39bb32e634ed3e2809
predecessor_task_blob_sha: 5c2591c47cfef90032dee8e8f97cb2b55ded9d08
predecessor_research_sha: 6bd1b4d496bd5fcb34fdd4cfbd8565db7d2de19e
predecessor_ci_run_id: 43256550620
roadmap_reference_sha: 23e580c043780a20257c0586f6e2075578fabb32
spec_reference_sha: 4257ad447f6e63af7a46bee4537e06afd9a6b80c
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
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
roadmap_alignment_publisher_review: PASS

publication_status: PUBLISHED_NOT_ADMITTED
status: PUBLISHED_NOT_ADMITTED
native_codex_started: false
native_host_status: UNKNOWN
native_routing_status: BLOCKED_NATIVE_ORIGINAL_THREAD_TOOL_UNAVAILABLE
writer: null
writer_stopped: UNKNOWN
input_blob_sha: 2a7503ef2025038dd2e4b09d3b1bb2b904013ffe
accepted_input_blob_sha: null
completion_sha: null
ci: NOT_RUN_DISPATCH_ONLY
research_executed: false

- **預計交付**：193原配置後疊加「只管新買／加碼」的Williams風險上限，1%／3%／5%×最低買入門檻的完整連續帳戶、相近曝險對照、逐年風險報酬與勝率／中位數／現金／大贏家保留，交可採或負結論與核帳證據。
- **Roadmap 對應**：193進攻驗證與落地的配置／資金／風險及交易品質。前案1%日線CAGR9.91%／回撤12.86%／現金82.26%，且較低比例與原2%新買門檻衝突。本單直接隔離進場風險上限、最低門檻及降低曝險的效果，維持現有階段及目標，不重掃警報／持股上限。

## 已確認範圍與基準
使用者確認公式參數討論後回覆「OK」，授權按已討論方式發布及原C2做完。精確復用193／15檔plain_15、原M壓力帳與前單公式／虧損紀錄工具；不重跑前單0.25%／0.5%全面目標改寫。原日線220.57倍／年化82.24%／MDD52.50%只是研究基準；M6.13倍／22.34%／40.37%保留。
100萬元、2017–2025連續複利、盤前一批、最多15個>=1股代碼，無每日15票限制，逐票費稅照計、同股操作去重統計，不足1股仍估值。193選股／退出／強勢再配置及既有防禦保持原身份，新警報不納入。變更最小買入門檻是明示實驗因子，非暗中更換訊號。

## 新買／加碼風險上限的明確定義
本單是Williams最大歷史單位損失思想的保守上限適配，非原著已驗證台股策略、也非Kelly或Williams %R。
沿前單策略層、該候選自己已完全結束且含成本的持倉虧損比例；每次只用前一完成交易日以前已知紀錄。永久歷史最大值及緩衝1.0固定，本輪不再比較滾動窗或其他風險估計。冷啟動保持20個完成持倉且至少1個可用虧損前沿原配置，UNKNOWN／零分母不得產無限股數。樣本、權益與單位適配沿原PROTOCOL並明列。
令E為決策前NAV、P為可得前收股價、L為上述損失比例、f為風險預算，Qcap=floor(E×f/(P×L))。同代碼現有可歸屬部位及尚有效買單預留均占用額度；新增股數上限=max(0,Qcap-現有股數-已預留買入股數)。盤前原訊號／配置本來想新增的股數、此剩餘額度、買力及結構限制三者取小；同一代碼的多張新單不得各領一份f。
原出場／既有防禦可賣；不得因公式上限下降或上漲漂移而額外賣出、日更回到固定權重或強剪贏家。已有部位超上限僅禁止新增，風險可超過f，必須據實報告。原策略本身的權重下降所生賣單仍照原規則；需對照原因證明未因Williams引入新賣出。
沒有憑空新增總風險硬帽或強制滿倉。報sum(市值×L)/E、集中／共跌壓力；這是風險代理，不是最大損失／MDD保證。 f=1%／3%／5%只是研究值，不是實單建議。

## 交叉矩陣與曝險對照
先固定同TASK PROTOCOL、碰撞優先序及選主候選的評價方法，再算：
- f為1%、3%、5%，各配原新買差額>=2% NAV門檻／取消該NAV比例門檻，合計6個新主帳戶。取消比例門檻時仍須>=1可交易股、原品質／資格／限價／槽位／成本及可用買力；不抬單到2%、不把全部零股等同不足1股餘額。交實際最低費用造成的有效摩擦，不另掃金額門檻。
- 無Williams的原基準精確復用；加一個無Williams＋取消2%門檻對照，隔離門檻本身效果。風險預算×門檻主效應和交互以完整帳戶說明，不能把新增交易不同當同訊號勝率自然上升。
- 對最多2個有限主選／取捨候選，新增相近曝險的原策略對照：僅用決策時已知的Williams影子帳目標／前收持倉與原策略目標，按事前固定映射調整原配置總曝險、保持原相對權重，完整走交易及成本。不得用全期平均曝險、最大回撤或未來數據反推每日倍率。映射先登錄；報目標曝險及實際曝險差，不能稱完全同風險／純因果。若無法有效匹配，交可核差異及受限結論，不用失配對照強稱配置增益。
- 最多2個主選／取捨候選做既有M容量／零股未成壓力；既有M基準復用。主矩陣7個、曝險對照最多2個、M最多2個，合計最多11個新完整帳戶；原精確結果核hash復用。普通修正留拒用初稿身份，不增無限新版本。
每候選使用自己的歷史虧損、持倉、訊號／資金／交割，從2017完整連續重算，不拿前單或基準的未來虧損當共同輸入。不用2026，也不稱已曝光歷史為新OOS。

## 驗收與交付
交全期／逐年CAGR、倍數、MDD、尾部／恢復、完整持倉扣成本勝率／中位數／平均／盈虧比、平均現金／曝險、贏家淨貢獻／持有與被擋加碼、單股／產業集中、換手、實際票／操作去重、逐票費稅與容量壓力；同成本0050並列。先看完整收益風險取捨，不以高勝率掩蓋複利崩壞，也不將較高曝險帶來的終值稱配置優勢。
REPORT開頭回答：是否比原193值得、是否只因少買／多持現金、2%門檻改動有何增量、是否保留大贏家；每個結論對到帳戶及來源。保留未支持方向，不硬追原82%CAGR或保證較低回撤。
核時間因果、自己帳虧損、冷啟動／零分母、部位及預留不重置風險、加碼只截新增量、公式不新增強制賣出、原退出、防禦／權益、15檔預留、NAV現金／T+2與真實費稅情境。必要邊界測試、獨立核帳、package／source精確CI及遠端讀回；資料／成交代理和歷史費率適用限制明列，局部缺口不阻斷無關研究。
產物PROTOCOL、REPORT、account／annual_metrics、風險額度與門檻觸發／曝險匹配診斷、逐股貢獻與帳務hash。大量原始帳務／行情在DATA/local，非敏感報告／程式／驗收入Git。

## 單Writer與停止
原C_AIStock_2（thread 01a15f28-0a1d-7ef2-9f40-6cbc374a5746）唯一Writer；前案STATE／TASK已核COMPLETE及停止，受理前再核本機在途、固定INPUT SHA／真回執和配置並同步RUNNING，再實質計算。沒有原thread工具保持BLOCKED_NATIVE，不另開同名Writer或假稱已開始。
L3/SOL_HIGH依現行映射請求；observed UNKNOWN，原快照適用性由原端核實，不暗中升級。單線因持倉回授與帳務高度依賴，共享計算一次；不派子代理。預估時間／tokens UNKNOWN。
普通採否／負例／修正自行做到完整結論、驗收、推送及停止，不等一般Go。2017–2025／2026封存；不改中央紙上INPUT／STATE、Library帳本／排程、Freeze／Champion，不付費、不LIVE，不寫004／002或載入其策略／行情／成本。

## 發布者與復用檢查
Roadmap Alignment Gate: PASS；本單直接完成193配置／風險取捨，並驗證前單已確認的2%門檻交互及低曝險識別限制。已逐項手工核草稿兩個必填欄位各一次、非空、首個二級標題前；未執行本機publication-check，不聲稱工具通過。
reuse_decision: ORIGINAL_C2_ONLY_PENDING_NATIVE_CHECK；前案Git終態／停止與固定INPUT已核，宿主即時狀態／配置UNKNOWN待原端核；spawn_reason: NONE。工作包依序為公式／門檻預宣告→完整矩陣與曝險對照→必要M敏感度→核帳／驗收／結案，同一Writer。
fix_priority: 必修；fix_reason: 發布使用者已核准的新研究；governance_impact: boundary。L3因PIT、買力／持倉／帳務整合；不調runtime政策或原已接受快照，不L6。成本與時間估計UNKNOWN。
