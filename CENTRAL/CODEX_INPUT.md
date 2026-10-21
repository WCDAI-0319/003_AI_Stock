# C1 歷史行情資料完整性：定位、修復、驗證至決策 checkpoint

task_id: c1-data-integrity-repair-20261021
repo: WCDAI-0319/003_AI_Stock
status: PUBLISHED_NOT_ADMITTED
base_sha: f1d43512bfcadc0b676df52943c0c1e59cee4985
decision_source_sha: f1d43512bfcadc0b676df52943c0c1e59cee4985
executor: 原C_AIStock_1（Codey）；唯一正式Writer／共享資料處理與帳戶計算者
codex_thread_id: 01a1318f-191d-71e2-aab7-52a5f0f6d9f2
task_path: RESULTS/c1-data-integrity-repair-20261021/TASK.md
report_path: RESULTS/c1-data-integrity-repair-20261021/REPORT.md
work_class: L3
recommended_main_work_class: L3
main_recommendation_reason: 已定位歷史來源缺價，沿既有資料流程修復並對固定策略做帳務／PIT一致性驗證；不新增策略設計。
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
before_input_blob_sha: 13b08cb9dc3ef3825893149466f1967abde3bc7b
before_state_blob_sha: 5cbe99b916243551354fa63a4bccc4326e00d5ee

## 使用者授權與完成界線

使用者先GO追兩日缺價原因，並進一步要求：不要一動一動拆工；發布一個涵蓋完整問題的任務，由Codey找出原因、嘗試解決，做到下一個checkpoint或值得討論的決策點。本INPUT取代尚未發布的「只查來源」構想，授權下述定位→修復→驗證完整相依流程，一般定位／實作／測試／資料核對／固定策略比較自行接續，不逐步停下問GO、不每階段另派工。

模式固定為GitHub發布→使用者到原Codex do job；不通知Slack、不自行啟動原生Writer。前案c1-stale-valuation-audit-20261021已COMPLETE／writer_stopped=true，TASK／STATE completion_sha均53c0246220bf4947cb7e5191dfb9ff54e74ed794。先復用其REPORT、SOURCE_INDEX、VERIFIED與精簡CSV，不重做七舊帳戶整批抽取。更早雙目標案4a31033仍CI帳務BLOCKED，原TASK／CI紀錄保持；不是本包本地工作前置。

接手按README／CURRENT_STATUS／本INPUT與STATE／同TASK核同版本、原Writer身份、同task去重；先一次同步RUNNING／接受INPUT blob及真實turn、TASK，再實質工作。固定INPUT發布後不改；階段紀錄只留同TASK，不另建Plan／ACK／registry。若原Writer已在執行同task只觀察，不重送。

## 一張工作表、一路推進

A. 定位來源與缺漏層。以2023-05-25、2025-02-06為起點，復用975／1033個相鄰有價而中間缺價集合、119持倉列及兩日拒單結果。按日期×當時交易所別（上市／上櫃／未知）×來源階段（原始列／清理／合併／公司行動／最終panel）做交叉核對，查metadata與既存建置碼、cache來源manifest／audit；核證券代碼／日期型別、資料分頁或下載缺頁、join／filter等實際證據，不能憑股號或集中缺價就猜根因。原panel external_root/cache/history_ca_aligned.npz SHA256 fd13ecfe169ed981d644279511af6ceeaeb6e7c88f2046b505579553f9d903a1；精確來源由前案SOURCE_INDEX與DATA/SOURCE_MANIFEST定位。003 checkout外既有AI選股/research_output、Initial_Files及TW_Stock/DATA／002已授權來源遞迴唯讀，只按manifest及必要精確路徑讀，不廣掃無關舊庫。

若既存原始列不足，允許從TWSE／TPEx等官方歷史來源取得上述固定日期及必要前後觀察、對應證券當時狀態；按交易所／日期批次查，記URL、取得時間、raw hash、調整座標、單位及時點限制。這是歷史價格／交易狀態修訂來源，不倒填財報vintage、不抓2026、不讀憑證或付費購買。非官方／調整口徑衝突且無法核實就UNKNOWN，不任選有利價格。官方來源受阻先用既存來源與合法等價查法，沿既有有限重試；不得以重啟服務或改權限繞過。

B. 修復已證實的同一根因。先保留原始來源、manifest、凍結引擎／策略／帳戶及前案報告原bytes。建立003下具名工作版本、新輸入manifest與忽略DATA/local修訂panel／cache，不覆寫原raw、原SOURCE_MANIFEST或舊收益。修復可證的擷取／解析／日期／交易所合併／清理等缺漏，補入有來源證據的實際行情；真實停牌、上市前／下市後及未知仍缺價，禁止插值、價格猜補、跨日ffill偽裝真實bar、改日曆刪掉壞日或取消STALE_MARK保護來美化收益。0050 2025-06-11～17有4:1分割停牌證據，必須保留，不能一併補成可成交。

靜態檢查2017–2025全期是否同樣根因／形狀；同根因且來源可證者可批次修，另記改動清單；不要把所有自然缺價都當同類錯誤。若浮現另一個重大獨立根因，保存發現與優先級，在適當決策checkpoint交付，不無限擴大研究。允許新增版本化資料流程碼、必要重現／核對入口及受影響測試；不改凍結計算模組，必要修正以新工作版本實作並綁原策略身份。

C. 驗證一致性與固定候選影響。先驗修復前後date/code／OHLCV／公司行動／單位／交易所狀態、修改列與有效來源逐項對應，排除lookahead與虛構交易；測重要邊界及舊停牌保留。沿依賴圖在新身份下重建真正受影響的價格衍生features／targets／Controller輸入，固定原公式／參數及原財務PIT來源。不能僅換執行價仍沿用錯誤價格特徵，卻稱完整修復；無法精確重建依賴即列缺口，不偷偷換模型。

資料驗證與新舊依賴身份成立後，允許對固定三F0／三X_local及0050，各建一個2017–2025連續帳戶，用新manifest＋相同本金1m、35bps單邊含總摩擦、Preopen、OHLC、盤前15票及原策略規則，不改參數／候選排名標準。新資料身份的驗證帳戶是本包明確授權，不是重跑舊COMPLETE；舊七帳戶baseline精確引用，不為比較重新計算。先完成代表risk_quota6/F0＋0050驗證、排除資料／帳務錯誤後，自行續做其餘五個；每帳戶精確fingerprint續算／reuse，禁止同資料重複跑、費率／路徑／參數網格、年份白名單、年度重設或挑最好修補版本。

新資料／共同features只處理一次、單一計算者。報七候選的倍數／CAGR／逐年勝0050／MDD／費用／cash與原baseline差；交叉列來源修復層×受影響證券／日×拒單／決策變化×候選影響。能對帳的數額與無法識別的因果分量分開；有需要可從新舊既存帳本做有限事件鏈差異，不額外造大量消融帳戶。2026已曝光身份維持，本包不抓取、不重跑2026，不宣稱新OOS；本次不按修正後歷史結果重新優化策略、不換Champion／FREEZE。

## checkpoint：何時值得回來討論

一般定位／讀檔／局部修復／測試或一個帳戶完成不是停點，繼續完成上列依賴。只在下列任一情況交付checkpoint並停止：
- 正常完成：根因具證據、修復及資料驗證完成、固定七帳戶影響量化後，交完整REPORT／TASK／manifest／來源與驗證、成果SHA，提出一項下一步建議，不直接開始新優化。
- 真正需取捨：官方來源衝突或不可恢復；修復需要改策略／執行／公司權利假設而非資料流程；無法保存原PIT依賴；要跨2026、換Champion、付費／憑證／權限或其他超界。回報已試方法、精確證據、影響及推薦方案；已可獨立完成部分仍完成保存，不只一句BLOCKED。
- 發現重大新資料完整性問題，導致現有修復無法支持可信績效驗證：先完成已證實處理與靜態影響範圍，交結構性取捨，不假裝所有歷史問題已解。

完成的是本問題到上述checkpoint，不是無期限自動研究。實質工作缺口及外部CI欠驗分列，缺雲端額度本身不使一般本地工作停頓。

## 執行、驗證與交付

原Writer維持L3／Sol High；沿execution-planner一次規劃相依步驟與配置，共用資料一人讀／算。適任既有agent優先；只有可獨立驗收且不重讀整批raw／不寫同檔的工作按現行OR規則原生外派，通常至多2位helper負責修復後來源／方法與帳務核對，coordinator整合採納／修正。不是每個子步驟都派一人。子工作L4須已定位一般方法不足的具體debug理由；不默默升級主Agent，L6仍須明示授權。Jev僅依現行唯一合法選項略過，runtime／tokens未知如實UNKNOWN。不得讓路由／文書另成無限前置工程。

寫入只限003新版本化資料流程／工具與受影響測試、本RESULTS/<task>、新manifest／ignored DATA/local，以及STATE／CURRENT_STATUS／RESEARCH_INDEX；ROADMAP如需只更新本checkpoint當前進度，不改目標。原raw、002、凍結引擎／參數／帳戶／報告、既有來源manifest及前案CI不可改。保留可重現差異及精簡證據，不發布整批raw或重複備份。

按實際修改跑必要測試、來源／PIT／帳務／package與固定帳戶核對；程式修改有影響才做合理全測一次，未受影響證據直接復用。不每階段推送CI；先在本地完成有效工作、保存資料／程式／結果source，再做一次必要成果發布。前案GitHub Actions帳務受阻已知：本包不盲呼叫／重試雲端CI、不改workflow／帳務／權限或付費，適用CI標待補、不可報PASS；含程式／帳戶變更不可用skip ci冒充通過，純接手與敘事checkpoint可依現有政策skip。正常non-force push核遠端，保留原帳戶與否定結果，完成或真實checkpoint時保存同TASK／STATE一致狀態及原Writer停止事實。雲端驗證待補不偽稱完整release，也不重跑研究補CI。

只向使用者本對話回checkpoint／完成／真正阻塞；不透過Slack、不改Gateway／Workboard／共同plugin、不自行啟動下一研究。
