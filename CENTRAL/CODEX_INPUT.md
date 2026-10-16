# CODEX_INPUT — C1-INTEGRATE.1～.5 + Jev自動選路最小驗證

task_id: c1-integrate-preopen-jev-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 657359750d1187cc6f1c61bd9f93c5b6c7dd77e2
executor: 原 C_AIStock_1 Codex，唯一正式 Writer／Coordinator
authorization: 使用者「整理一下並派工」；同一張任務一次授權連續完成
delivery: GitHub固定CODEX_INPUT + CODEX_JOB_STATE；不透過Slack；原Codex對話直接Do job

## 目的、選優與停止界線
一次完成ROADMAP的 **C1-INTEGRATE.1～.5**，並在同一TASK驗證／最小修正003現有AI Routing/Jev自動觸發缺口，不開獨立治理單。策略研究**只優化preopen買力**，既有settled結果保留作參照，不新開settled參數搜尋。2017–2025以逐年嚴格勝0050為近期選優第一順位，其次最大化連續帳戶最終倍數／CAGR；MDD與集中只報告，不作選優或新增硬門檻。2026截至10/12已曝光，只能在歷史選擇與參數凍結後診斷，不能反向挑參數、宣稱真OOS。沒有改善就保留P3/RISK等原候選，不為追倍數無界搜索。成果進main ≠ Champion/FREEZE替換；**禁止自行替換Champion、改舊FREEZE、實盤下單、擴張FORWARD.2～.5/LIVE/C2/C3或新研究Job**。

既有可復用基準：P3固定preopen 464.457499×／9/9；RISK個股轉弱＋漸進恢復preopen 492.827168×／9/9（2026 +64.36%，不如P3 +70.09%）；CAPITAL quota6 preopen 480.836293×／9/9；SELECT新候選無歷史增益，保留P3核心。0050 2026至10/12 +76.73%。RISK×CAPITAL交互不等於兩個倍數相加；settled現金等待造成的績效差不得當成preopen已被券商實際核准的證據。

## 五階段，全部在一張TASK checkpoint
1. **INTEGRATE.1 候選與接口**：增量讀AGENTS→CURRENT_STATUS→ROADMAP→固定INPUT/STATE→研究索引→上輪REPORT/TASK與精確結果。鎖定P3基準、RISK漸進恢復、CAPITAL quota6、必要負例與其來源hash，明確列最小交叉矩陣和原已算成果。只讀003，002/TW_Stock/DATA/Initial_Files遞迴唯讀。
2. **INTEGRATE.2 消融**：在preopen同一Planner/帳務下比較P3、RISK-only、CAPITAL-only；既有相同case按SHA/receipt復用。隔離quota6的票位/停泊變化與RISK的退出/恢復，不把相關性冒充因果。
3. **INTEGRATE.3 必要交叉**：優先RISK×CAPITAL同帳戶單次實際排程，固定preopen決策/委託/買力；RISK×SELECT、CAPITAL×SELECT只有既有證據指向真正交互增益才做極少數對照，否則保留不測理由；不跑三路大網格、不拼接年度最佳、不重掃原696格/P1～P4。
4. **INTEGRATE.4 比較與驗證**：NT$1m、2017–2025連續帳戶與0050、每邊10bps主成本、選定後5/25bps與必要OHLC路徑敏感度；前綴研究揭露家族回看偏誤與冷啟動。每交易日開盤前只用當時可得資料決定標的、股數、價格、配置；實際委託含ETF/整零股/未成交≤15票，非持倉15檔。分清經濟現金/已交割/應收應付/已預留/未預留買力；不得重複使用預留、預支未成交賣款。**盤前買力的券商支援尚未完全證實**：區分同日已成交買賣T+2淨額交割與盤前未成交賣單可否作買力，揭露假設及其失敗情境；不為此啟動LIVE實測。完整比較年度超額、倍數/CAGR、成交/現金、MDD(僅報)、集中、成本、2026已曝光診斷。
5. **INTEGRATE.5 交付**：最佳研究候選/無增益結論、可重現新MODEL/RESULTS版本、失敗候選、少量交互矩陣與新資料留樣身份。原Champion/FREEZE不改。更新ROADMAP/CURRENT_STATUS/OPEN_PROBLEMS/RESEARCH_INDEX與同一TASK；必要單元/帳務/PIT/CI exact-SHA PASS後push main。完成停在INTEGRATE.5，不自動發布下一Job。

## 同一任務的治理驗證：Jev按需自動觸發
**現有缺口**：CENTRAL/SKILL_ROUTING_POLICY.json已列explicit_request／uncertain_runtime_choice／material_interface_or_accounting_change，但tools/dispatch.py只有手動--jev才實際呼叫。Codex先做最小現況測試，再只在既有routing入口補**政策驅動、按需一次性**觸發；不得建立另一個Agent supervisor、watcher、排程或治理文件。當任務屬跨策略/帳務介面且模型選路有多個合法選項、沒有使用者明示固定profile時，依既有policy**自動**請Jev在SOL_HIGH／SOL_XHIGH等合法候選中給建議。一般單一合法選項、明示profile、普通read/dispatch查狀態時必須跳過。Jev是advisory，不可擴權、改研究目標、降級明示模型或自動啟用Astra/Max/Pro；Jev失敗採既有確定性fallback，不能阻塞研究。對已授權本輪可做一次真API smoke（沿用gitignored本機路徑指向既有.env，不輸出/持久化key、不新增CI secret），上限一次請求／15秒／無重試；若Key/服務不可用回報具體原因與fallback，不假稱live成功。新/受影響合成測試至少涵蓋：自動觸發、無需求跳過、明示profile跳過、限制合法選項、fallback、金鑰不外洩、沒有二次呼叫。**Jev建議模型，不決定代理數量**；若宿主不提供實際model/effort回執，記UNKNOWN，不冒稱選路落地。

## 分工與成本護欄
預設**單一Codex Coordinator/Writer/唯一帳務計算者**。僅當工作可拆、無相同檔案修改、不重讀大帳戶且預期淨省Token時，才按需啟動最多2位**唯讀**helper（策略交互審查／Jev治理檢查），不得讓helper修改任何Repo文件；由Codex完成必要最小routing程式修補與統一push。開始前一次記錄是否分派與理由，後續不為形式強制分工。
記錄實際可得的Jev usage、主Codex/helper token、GitHub CI次數、cache reuse與新增帳戶/產物量；缺宿主usage就記UNKNOWN，不能假造節省百分比。已算case與結果按SHA復用，不重跑原696格或44上輪主案例；不重複複製完整帳戶、不新增大型備份。單一TASK按五階段checkpoint，已授權的一般bug與必要回歸自行修復；只在真正超範圍/需要新權限/無法排除阻塞時停。原本完成的Jev credential autoload不要重寫，僅修auto-trigger缺口。

## 交付格式
精簡回報：最佳preopen歷史倍數/CAGR/9年0050勝數、與P3/RISK差異、2026診斷、交互作用與交易可執行性假設；Jev實際觸發與建議/實際宿主模型（未知標UNKNOWN）、是否使用helper、token可得性、SHA/CI。保留負例和現有成果；本次不送Slack，GitHub文件發布不代表原Codex已受理。
