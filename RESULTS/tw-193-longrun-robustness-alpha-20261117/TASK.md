# tw-193-longrun-robustness-alpha-20261117

task_id: tw-193-longrun-robustness-alpha-20261117
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: be167c9fba442122ae02d15c70190bd9b4025253
predecessor_task_id: tw-193-repaired-baseline-risk-increment-20261116
predecessor_state_blob_sha: de25bedc311f8bd093a56be947140bc3d86e08c2
predecessor_task_blob_sha: 6a07cba32cf218731cf4a3fba87b756a736df899
predecessor_writer_stopped: true
publication_guard_central_input_blob_sha: 6dffefcbbf825b3de4095c3ca7e673604e7be088
publication_guard_central_state_blob_sha: 4ade0dd0729a5e2be8e8704c4aea958bdb452dc2
roadmap_reference_sha: bf8c5806f884b752c9e013ee6ca8e80b114f2b03
spec_reference_sha: 07daa1c9db91b60b5fa37f861427af55f154def5
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
runtime_mapping_blob_sha: 37eb5975ec1f5b4172a030087b6d2d45a36f8c88
work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: gpt-6.1-sol
observed_main_effort: UNKNOWN
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0

- **預計交付**：延續193，連續完成成交／合成權益敏感度、有限新進出場假說及必要交互、時間穩健性與Plan A/B前緣；交完整連續帳及可採用／拒絕／尚不可辨識的結論，不以資料盤點或單輪無效結案。
- **Roadmap 對應**：現行193驗證及Plan A淨勝率75%／Plan B CAGR>75%主線；前案84db993已證US弱勢加碼訊號冗餘、W現金過高、P只樂觀有效，且真實成交／權益與15檔例外未解。本單直接分辨執行模型與策略增量，再研究有別於舊W/U/P的新資訊。

publication_status: PUBLISHED_AND_ADMITTED
status: COMPLETE
native_codex_started: true
native_host_status: ORIGINAL_THREAD_ACTIVE
writer: C_AIStock_2
writer_stopped: true
input_blob_sha: 494cafb65d7746fe89df1c6d25cbc43e7dc1d369
accepted_input_blob_sha: 494cafb65d7746fe89df1c6d25cbc43e7dc1d369
completion_sha: bfb18e1fa3cdbf2335b27e4b3cba585c2d263394
research_executed: true
ci: PASS_SOURCE_43919234078
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED

## 結論與取捨：延續主幹，執行與策略交叉推進
沿original_A_strong_recycle與193_holdings15_subshare_excluded_20261112，不重新尋找193或重做已完成整包驗證。前案REPORT、AUDIT、kpi、INFORMATION_DIAGNOSTICS、rights_materiality、position_exceptions、REPRODUCIBILITY及mechanisms.py／run_increment.py是最小證據入口。B0／W／U／P／WU／WUP已有精確結果直接復用。選擇「執行敏感度與新假說共同配對」：只補歷史原件會再次停在資料；只疊風控又會受共同偏差影響。本單兩者交叉，但資料缺口不阻擋不相依的模型內研究，所有結果保留RESTRICTED標籤。不得把111零股完全不成交當實際績效估計或真實下界。

## 階段1：把模型限制變成可識別的對照
- [ ] 復用前案九模型驗證及14帳核對，不再全包跑一次。依逐筆意圖、殘股、slots與自有權益曝險，拆「零股假設→長期鎖位／買力→候選排序」及「合成權益→股數／名額→NAV」鏈，與成本／容量交互分開；曝險不當實際損失。
- [ ] 建可重現的研究敏感度橋：保留B0原口徑、零股可成交代理與已修10bps／容量情境，以現存證據定義最少中間情境；能核市場觀察的405筆與其他缺口分層，不拿6.79%樣本外推全部。不用任意25/50/75%成交機率宣稱已校準；需要此類假設只能作未校準情境，無真假下界宣稱。
- [ ] 對會翻轉機制排序的少數最高材料性事件查既有合法來源／獨立證據；先查已做來源ledger，無真正新合法路徑就保留UNKNOWN，轉做情境敏感度與獨立分支。不得把補5556筆／全部權益當前置。
- [ ] 明示盤前准入15與全天15差異。對可在當時盤前證明已知的待交付整股預占名額；未知不預知當日actions。新買／加碼不得違反當時已知最多15檔規則，合成權益自動跨1股造成的例外逐日單列。不得追溯強賣、清掉殘股NAV或把最高17檔候選叫符合嚴格15檔。

## 階段2：從既有資料辨識少量真正新增資訊
- [ ] 用既有事前特徵做「進場來源（首次／probe／強勢回收／加碼）×市場狀態×持倉強弱／流動性」矩陣，最低樣本數、分組／標準化與判別規則只由訓練段定；UNKNOWN另組。把高勝率、盈虧比及捕獲大贏家分開，先復用前案贏輸特徵負結論，不重命名舊規則。
- [ ] 在三個有限家族內選新假說：①原本確實會送買單的品質／相對強勢進場條件；②只用持有中已知訊號的失效退出／續抱條件；③對原本會成交的新買／加碼產生額外作用的隔夜美股曝險修正。每家族至多兩個預註冊機制，不靠不同閾值湊六個。US先核相對現有gate的新增可觸發／攔單，若仍全冗餘保留證據後轉其他家族，不跑完全相同帳。
- [ ] G/I/M職責沿003真實程式／資料映射，不引入002七池；沒有首次公布PIT的基本面只能標來源代理，不能新造正式I/M契約。US資料由003自取既有合法來源，核台北盤前08:25、DST／休市、首次發送UNKNOWN；不讀004快取／帳戶。Williams5–15%單筆新買／加碼範圍保留，W組合10%已知現金82.86%負結果不原樣重掃；若研究風險資金利用，先證限制是否真的bind及其對成交路徑的中介，組合額度不是使用者指定。
- [ ] 先單機制，再對有獨立作用的「進場×退出」或「訊號×可成交性」作必要2×2交互。不得把既有交易清單套新風控；每候選重算自己的持倉、買力、費稅、完結持倉週期與風險暖機。

## 階段3：兩輪連續選路與時間穩健性
- [ ] 第一輪先固定最多六個機制與訓練／評價時窗，在2017–2021形成有限定義，2022–2023作時間選擇診斷，2024–2025檢查凍結規則的敏感度；全部歷史已曝光，均不稱fresh OOS。若用滾動／walk-forward，只許當時已完全完結的標籤，保留purge／跨窗持倉及首次可得時間，未平倉不能用未來結束標籤。
- [ ] 第一輪未改善也不要停整包：由矩陣的具體原因走第二輪最多六個新差異／必要交互與穩健性，或在無新資訊時完成預定反證／失敗邊界後結案，不重掃舊Williams、U或P。
- [ ] 對入圍候選使用相同2017–2025連續本金、佣金／最低費、稅、T+2／買力及成本／容量情境對照B0和0050。不能候選樂觀對基準壓力；歷史35bps原193只作系譜，現行公開費率情境按前案身份明列，非個人實收認證。列全期、逐年／時間段、尾部、恢復、現金及樣本數，少量好年份不當穩健。

## 階段4：Plan A/B與決策性交付
A目標完整持倉週期扣成本勝率>=75%，CAGR可犧牲但使用者未定最低值；B目標CAGR>75%，容許較低勝率。不得為達標改定義。勝率含加減碼及全部費稅，從首次建倉到完全退出；不足1股殘留與未平倉另列，另用固定持有日估值／全NAV檢查「不賣輸家」造成的勝率假象，不能把該估值當真正退出。交勝率區間、樣本／淨中位數／盈虧比／尾部／未平倉與大贏家>=20%留存、CAGR及MDD前緣；低樣本或少交易不冒稱75%能力。

只有A/B各有獨立且有證據候選時才做一組固定比例參考與一組因果風控比例（合計仍在假說預算內）：共用總本金、買力、合併<=15檔口徑與風險，重疊及切換成本一次計，不相加CAGR或雙用本金。任一臂不合格，將配置支線標前提不成立，其他階段仍做完，不因此早結整包。最終保留模型內有效與正式可交易未認證兩層裁決，不承諾一定達標。

REPORT以「本輪新增了什麼／哪些成立／哪些否證／193是否需改及原因」開頭；同包交kpi.csv、paired_comparisons.csv、interactions.csv、年度／時間穩健性、account_identities、來源與曝險敏感度及必要程式。可核的無合格候選是完成，但不能只有等待下一張資料單。

## 連續研究授權與完成界線
使用者本輪「003 004 next plan. 不要一直停 直接跑長期研究」授權本工作包內連續研究。原Writer受理後自主走完本單各階段：修可回復錯誤、保存失敗、繼續下一個有資訊價值的預註冊比較，無需每個小checkpoint問GO。上一方法無效不等於整包結束；也不能以長期為名無限掃參／換目標。最多兩輪研究、合計不超過12個不同策略假說（沿用結果與純機械公平成本／成交配對另計並列明）。第一輪辨識機制，第二輪只處理首輪能由事前資訊解釋的新差異或候選穩健性；已全被否證時不硬湊12個，完成剩餘對照與可核無候選結論。

整包最終checkpoint：已交實算、交叉歸因、跨時段／成本／資料敏感度，以及保留／拒絕／未識別的候選清單，才整體結案。中途重啟、上下文中斷或計算限額時保存同TASK可恢復checkpoint、已跑hash及下一條命令；可續則續，不把中斷寫COMPLETE。真正需要付費／帳號／秘密／權限、明確違法或不可逆動作才停該動作交使用者；原合法授權內其他分支繼續。相同403／安全拒絕／UNKNOWN提交不改參數、工具、身份或nonce繞過，不重送；缺資料不能當0，也不能拿後來值回填。

研究範圍、評價與此INPUT發布後固定；每輪在同TASK先記假說、必要參數、預期作用／拒絕標準、資料與比較身份，再看新結果。第二輪不得用已見外層評價回頭選參；若因其觀測生新假說，該區間明記已曝光探索，另留可行的時間區段評價。第一輪負結果原樣保留，不挑勝者刪輸家。重要中間成果可同TASK保存推送，但不是另派一張工單或等待人工放行。

## 單Writer、接手與真實狀態
沿原thread唯一Writer、共享面板及完整帳務由一位計算者；先核宿主在途／本機／最新main及固定INPUT，再按DISPATCH_CONTRACT於實質修改／長計算前同步接受blob、RUNNING和真實時間。前案TASK／STATE均已完成且writer_stopped:true；其中native_host_status只表示前輪最後宿主回覆尚待完成／舊觀測，不能偽造宿主已idle，原端接手仍須核。不得並開相同scope Writer。
reuse_decision: ORIGINAL_WRITER_ONLY_PENDING_NATIVE_CHECK
spawn_reason: NONE_SHARED_INPUTS_AND_SEQUENTIAL_CALCULATION
native_handoff_status: ORIGINAL_THREAD_USER_DO_ACCEPTED
本環境可發布及讀回，沒有原C2/C11 thread喚起工具；不以Git文件或本包授權冒稱原生已開始。請求L3/SOL_HIGH用於已界定的研究整合，不冒稱effective或自動升級；若真需不同配置，先按原映射具名記原因／範圍與實際宿主證據，不改舊快照。工時／tokens／實付費率UNKNOWN。

## 保存與驗收
本單RESULTS只留一份TASK／STATE執行紀錄、一份REPORT、必要協定／機器可讀結果與來源hash，巨量raw／快取／逐日帳在DATA/local，不將私人持倉／帳戶／key進Git。程式使用現有研究入口與新工作版本，不改歷史FREEZE／原始計算身份。先對新增錯誤行為寫能失敗的必要合成檢查，再最小修正並驗；跑影響到的核帳／測試／package及原CI，缺CI記NOT_RUN，不因空CI停止獨立研究。完成保存source SHA、真正CI結論與Writer停止，再讀回遠端；CI與策略達標分開。無新LIVE／正式策略／紙上帳本／排程／Champion切換、無付費／增權、2026封存。現有實際持倉及2026已曝光資訊不進研究輸入。

Roadmap Alignment Gate: PASS_MANUAL。直接完成本repo已定研究階段及前案具體負結果所需的候選實算／對照；不是為過關改階段、只修CI或只交下單設計。兩必填欄各一次、非空且在首個二級標題前；未執行本機publication-check，手工核格式／語意與發布範圍，ci: PASS_SOURCE_43919234078。

## 一包工作分工與接續位置
| 步驟／依賴 | 唯一負責／範圍 | 驗收 | 選路與實況 |
|---|---|---|---|
| 核原宿主與受理 | C_AIStock_2原thread；本repo | 固定INPUT blob及真RUNNING回執 | L3/SOL_HIGH請求；effective UNKNOWN |
| 第一輪證據與比較／受理後 | 同Writer；本單來源／工作版本 | 共同分母、帳戶／標籤與初輪假說結果 | 單一共享計算者；原結果精確復用 |
| 第二輪必要差異／依首輪 | 同Writer；預先定義家族內 | 新資訊增量或反證／時間成本穩健性 | 無需另等GO；不重跑舊失敗 |
| 整包裁決與推送／依前項 | 同Writer；本單RESULTS | REPORT、hash、必要CI／停止讀回 | 工時及tokens UNKNOWN，不宣稱已啟動 |

首次受理時以原生回執填實際時間、模型觀測與目前可恢復命令。普通進度留此TASK，不另造registry／watcher／逐小單。fix_priority: 必修；fix_reason: 使用者明確要求主線長包連續研究；governance_impact: 既有流程內擴充本研究範圍，舊INPUT與正式運行邊界保持。

## 原生受理
accepted_at_utc: 2026-11-16T17:16:53.999197+00:00
同原thread、固定INPUT、最新main65b682a已核；無相同scope Python在途。當前模型由宿主指示為gpt-6.1-sol，effort未提供仍UNKNOWN。前輪Terra未受理、未計算；本次原C2正式受理，不另派Writer。

## 第一輪看結果前預註冊
研究版本維持193。先精確復用八執行情境與14帳、舊US64警報0攔單／W/P負結論。第一輪僅E與X兩個新假說，不湊六個。
E：同股當前完整持倉截至盤前的淨經濟報酬=(此前淨賣款+當前數量*前收盤mark)/累計買入含費-1；已有>=1股且報酬<0時禁止加碼，首次買入與0050不改。不同於MA/RS弱勢篩選，對目前仍可送單的自有成本狀態作增量。
X：自己當前週期持有>=20個已完成台股session，且上述含成本經濟報酬<=-10%，當日目標歸零，沿原限價／賣出門檻成交，不強制成交、不預支賣款。非舊MA10/MA20退出，不用未來低點。20日/-10%是事前研究參考，無掃參。
2017–2021為形成／訓練，2022–23時間選擇診斷，2024–25凍結敏感度。所有帳2017–25同本金連續，跨窗持倉保留，訓練標籤僅截至2021-12-31已完全退出；每組最低30個完成週期才可作方向判斷，低於者INSUFFICIENT，不用新年份補訓練。固定分組首次/加碼、相對強勢>=0/<0/UNKNOWN、流動性前20均量>=訓練段中位數/<中位數/UNKNOWN，門檻僅2017–21形成；probe/回收用已知控制器資格旗標，無法唯一分攤買入來源時UNKNOWN，不硬做獨立獲利歸因。
每個機制以000樂觀、011零股可成交+前20量5%送單/當日量5%/修正10bps、111相同但零股不成交配對。原B0三帳精確復用；0050 000/111復用，011公平機械新增。011是未認證情境，非6.79%樣本外推。權益維持合成，最高曝險及跨1股例外與容量/零股分開，不清殘股或偷用當日actions預留。
第二輪選路先固定：若E、X在2017–21各有>=1筆實際變更意圖/目標，跑EX相同三情境，形成E×X完整2×2；不因負結果停。若任一完全冗餘，保存訓練段反證，改交該機制失敗邊界，不重掃門檻。只讀訓練段選路後才展示外層績效。新增共最多3個策略假說、9帳；必要0050機械1帳。若首輪或EX改變排序，可額外對同一入圍者以001(零股可成交+10bps無容量)驗容量中介，選擇只用訓練段CAGR最高（平手E/X/EX順序），基準001精確復用、0050同001機械另算。不得用外層結果選參。
US第三家族沿原已證冗餘：現有64警報涉及的5/2個正買入誤差皆WEAK已擋；不再新造同樣條件。新US假說只有來源/可觸發性可證且不同舊絕對跌幅/折價時才增加，本輪先不計算無作用US帳。
單Writer；新程式run_longrun.py、policy.py、analyse_longrun.py，raw帳DATA/local本單。相關合成測試先FAIL再修，獨立核帳與分時段／固定20日估值檢查後整合；整包未齊不COMPLETE。

## 第二輪選路（只讀訓練段）
E截至2021禁止加碼353意圖，X改正目標21個持倉日，均非冗餘。依1c9ec73已固定條件跑EX三情境完整2×2，不改任何參數；外層績效未用於本次選路。

## 兩輪完整研究已計算及驗收，待source CI
10個新策略＋2個公平0050機械帳，3個策略假說，18帳獨立核對PASS；319組矩陣／15188個固定20日估值。三個新假說不採用，A無合格臂、B僅X000代理達標但落後同條件B0；配置前提不成立。完整582測試與package PASS。Writer仍在做Git／source CI與終態讀回，不宣稱完成停止。

## 最終驗收與真正停止
completed_at_utc: 2026-11-16T17:35:53.014738+00:00
source_sha: bfb18e1fa3cdbf2335b27e4b3cba585c2d263394
source_ci: https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43919234078
兩輪3假說、10新策略及2公平機械帳；18帳獨立核對、582測試／package及精確source CI均PASS。矩陣319組、固定20日估值15188筆；完整新假說均不採用，A未達標／B只X000代理達標卻落後B0，無合格雙臂。原C2計算全部結束，停止研究寫入；本單COMPLETE是研究交付完成，不是績效目標／實股認證通過。權益／PIT／隊列與全天15缺口保留；不發下一研究單。純敘事closure[skip ci]引用source CI，不冒稱closure另跑CI。
