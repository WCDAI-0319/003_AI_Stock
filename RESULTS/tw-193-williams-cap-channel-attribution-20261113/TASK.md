# tw-193-williams-cap-channel-attribution-20261113

task_id: tw-193-williams-cap-channel-attribution-20261113
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: 71c80e667188919b234900fa3d0442ec1611a0d0
predecessor_task_id: tw-193-williams-entry-risk-cap-gate-20261113
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_input_blob_sha: 2a7503ef2025038dd2e4b09d3b1bb2b904013ffe
predecessor_state_blob_sha: 4df12214de3492393b16b0d86d9248eeb7e89b4c
predecessor_task_blob_sha: 8dfacdae129c6923eb3631c8f77255c9f15f433c
predecessor_completion_sha: 6cf36dc745c027adf5e60fb44701476c5d36bda9
roadmap_reference_sha: e805a4043cbf0836c8b9e9ddb46ffcfa64ceb0c6
spec_reference_sha: c4409d72720790cf40a9047fc75b07ad392e7d5c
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

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_STOPPED
native_routing_status: ADMITTED
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: edafe45ad98781665b79f461e315c365e1a9e8d7
accepted_input_blob_sha: edafe45ad98781665b79f461e315c365e1a9e8d7
completion_sha: 6a58bdad74613a99f440d31143f639dbc5707d22
ci: PASS_SOURCE_43271887434
research_executed: true

- **預計交付**：從既有帳本及有限「個股限額×0050限額」完整帳戶，拆清首次買入／強勢加碼、0050停泊與現金路徑的績效影響，交年度及全期比較、損益守恆橋、交互及殘差、可採或拒用結論。
- **Roadmap 對應**：193進攻驗證與落地的配置／資金／風險及交易品質；前案5%與15%原門檻CAGR43.52%／70.08%，基準82.24%，現金43.44%／26.43%對21.73%。前案限額含0050、曝險對照不完全匹配，本單直接識別此已確認差距，不改研究階段／門檻或重掃比例。

## 授權、基準與復用
使用者讀前案後對「強勢加碼被擋／0050停泊被擋／現金增加」歸因回覆GO，再明示「派工003 004」。本單新身份，原C2唯一Writer。
先核前案REPORT／PROTOCOL／REPRODUCIBILITY、v3／v4等價證據，精確復用原193／15檔220.566153倍、5%及15%原2%門檻帳、相應M與同成本0050。100萬元、2017–2025連續複利，原193訊號／出場／強勢再配置／防禦、最多15個>=1股代碼、無每日票數截斷、不足1股數量與估值、盤前買力、T+2、費稅及成交口徑保持。原2%新買門檻及5%已持股穩定門檻各保持原語義；本單不再測取消門檻。

## 保存帳本診斷
按全期／年度／個股／完整持倉期分首次買入、既有持股加碼、0050停泊。強勢按決策當日原條件辨識，事後贏家僅供描述，不能用來選實驗名單。逐項分規劃意圖、限額截股／截額、送單、成交／未成、費稅與持有估值；以唯一訂單／股日鍵去重，與買力、槽位、2%及5%門檻碰撞另列。被截意圖不是必成單，少買金額不是少賺金額。
現金拆銀行、應收應付、未成預留及可用買力，以相同時鐘／分母比較；經濟現金不等於自由閒錢。現金增加是限額與持倉路徑的中介，不能當可與兩通道效果直接相加的第三獨立因子。

## 有限配對與交互
看新增結果前固定PROTOCOL，採已曝光歷史端點f=5%、15%，非新尋優。每端點做非0050個股限額開／關 × 0050限額開／關四臂：
- 都關：同一原193基準精確復用，不按f重算兩次。
- 都開：前案相同比例／原門檻精確復用。
- 個股開／0050關、個股關／0050開：每端點各2個新增完整帳，共4帳。
只改對哪一通道執行限額；各帳從2017起獨立完整重算。只截原新買／加碼，上限下降或自然漂移不額外賣出；同股已有股數及有效買單預留共用額度。估計沿原20筆完整持倉暖機、至少1個虧損、永久最大值／緩衝1.0，僅用各帳決策日前自己完全結束且含成本的持倉；估計池分類及0050納入語義固定，不因豁免執行上限而暗改學習池。路徑可改該帳估計，因此是完整政策效應，非固定損失尺度下的純局部效應。
若主矩陣和保存診斷仍不能區分首次買入與加碼，先登錄必要性及零股／不足1股／同日賣買分類，再只追加5%且0050豁免下「只限首次買入」與「只限加碼」2帳；都限的帳已存在不重跑。另最多2個有材料性的新增通道帳做既有M壓力；合計最多8個新增完整帳戶，不掃7.5%／10%／12.5%、滾動窗或其他防禦。相同來源／設定結果核hash復用。

## 財務橋、比較與判斷
以同本金／期間／成本的淨增值守恆或逐日對數終值橋，連個股／0050持有、成交路徑、費稅及未識別殘差至NAV。對數終值四臂差分列個股主效應、0050主效應及交互，交公式／基準及順序依賴，不把CAGR差相加為原因。
現金機會成本只能列明參考資產的描述性比較或僅用決策前資訊的曝險對照，不能用未來贏家替現金定價，不與持倉缺口雙算。前案曝險失配保持揭露，不能稱完全同風險或純因果。
交原基準與各臂全期／逐年CAGR、倍數、MDD／恢復、完整持倉勝率／中位數、現金／曝險、集中／大贏家、換手／費稅、限額生效及碰撞。直接回答績效落差何者有證據、0050交互是否重要、強勢加碼是否被壓、回撤改善是否僅因曝險下降；未知留殘差。負結果可結案，不硬追原82%或自動採用豁免。

## 驗收、執行及停止
交REPORT、PROTOCOL、account／annual_metrics、channel_attribution、cash_bridge／interaction、RECONCILIATION及REPRODUCIBILITY。raw與大量帳本留DATA/local。驗通道開關、只限買不新增賣、自己帳損失PIT、預留不重置額度、門檻／槽位分類、費稅／現金／交割與NAV；新增帳獨立核帳，必要測試／package、精確source CI及遠端讀回，未跑如實列出。
前案STATE與TASK已核COMPLETE／writer_stopped:true。原C2再核本機在途、main、固定INPUT blob及真thread，先同步真受理回執／RUNNING再實質計算。普通負例／修正／採否自行完成至可核結論、驗收、推送、停止，不逐小步等Go。
2017–2025，2026封存；原紙上中央INPUT／STATE、正式Library帳本／排程、FREEZE／Champion不改，不付費、不LIVE，不載入或寫入002／004策略資料／帳務。成交與權益仍是研究模型。

## 發布者檢查與選路
Roadmap Alignment Gate: PASS；本單直接驗前案通道混合與績效差距，交完整帳戶／財務橋。兩必填欄各一次非空且在首個二級標題前；手工核驗未執行publication-check，不稱工具PASS。
reuse_decision: ORIGINAL_C2_ONLY_PENDING_NATIVE_CHECK；spawn_reason: NONE。前作Git停止證據已核；即時宿主狀態／完整配置UNKNOWN待原端核，本環境無原thread喚起工具，發布不是受理或計算。主L3/SOL_HIGH請求不變，observed UNKNOWN，無L6。fix_priority: 必修；fix_reason: 已授權歸因研究；governance_impact: boundary。
工作包：保存帳診斷→四臂配對→必要買入／加碼或M→核帳結案，同Writer共享計算一次。與004原Writer各自獨立，不共享repo、資料或資金；不另派子代理。時間／tokens UNKNOWN。

## 原 C2 受理

原始對話 CODEX_THREAD_ID `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 於 `2026-11-13T01:29:43+08:00` 接受使用者 DO；前案 COMPLETE 且 writer_stopped true，無相關 Python 研究在途，固定 INPUT blob `edafe45ad98781665b79f461e315c365e1a9e8d7` 已核。requested L3/SOL_HIGH，observed UNKNOWN。2017–2025／2026封存，正式帳本與排程不動。

## 本機研究與驗收

復用前案基準、5%／15%及M帳hash；新增四個個股／0050通道日線帳與兩個5% M帳。5%個股限額為21.80倍，0050限額單獨為220.57倍，兩者都開為25.76倍；15%個股單獨與兩者同為118.55倍。模型財務橋及逐年守恆最大殘差5.59e-8元，四組等價帳與四次診斷重播逐筆一致；六新帳獨立核時點、持股、費稅、現金、成交／M量能通過。2項通道測試、repo 570項及package PASS，來源提交CI已通過。曝險對照不完全匹配，現金是中介，事後M選擇及模型限制見REPORT；正式帳、排程與2026封存不動。

## 結案

來源提交 `6a58bdad74613a99f440d31143f639dbc5707d22` 的 [GitHub CI #115](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43271887434) PASS；原C2完成並停止。四臂及M、估計池PIT、成交及額度、財務橋和逐年守恆均見 [REPORT](REPORT.md)／[RECONCILIATION](RECONCILIATION.md)；模型限制與已曝光歷史不變，未動2026封存、正式紙上帳與排程。
