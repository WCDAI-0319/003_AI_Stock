# C1 完整專案 Roadmap

c1-state-coverage-20261019 COMPLETE／原Writer停止；sourcea62cd2d exact-SHA CI39252961036 PASS，195tests＋最終5案例/package/4,475,760保存觀察核對PASS。原2040代碼×2194盤前日，已知3,560,984/UNKNOWN914,776；只補原面板覆蓋/相鄰轉移，不稱全市場/整體狀態Roadmap完成。9原日曆間隔僅含只交割日，非行情缺漏。零新帳戶/模擬/重播/特徵重建/2026，舊統計與Champion不變，原Agent待驗收。[報告](../RESULTS/c1-state-coverage-20261019/REPORT.md)、[TASK](../RESULTS/c1-state-coverage-20261019/TASK.md)。

c1-h2-20261019 COMPLETE／原Writer停止；source4b351d8 exact-SHA CI39230552620 PASS，190tests＋最終5案例/package及6,582日帳/50,795逐單/28,399恢復需求觀察PASS。H2三套131.055710／141.215690／136.247534倍、各8/9，均低於各自F0，保留原F0；3新歷史/4原KPI精確引用、未重跑診斷。無新2026/Champion變更，原Agent待驗收。[報告](../RESULTS/c1-h2-20261019/REPORT.md)、[TASK](../RESULTS/c1-h2-20261019/TASK.md)。

c1-xlocal-c3-20261019 COMPLETE／原Writer停止；source28333cb exact-SHA CI39222577696 PASS、185tests/package及6,582日帳/49,889逐單/212,728counter觀察PASS。新X_local_3為150.954293／159.537667／157.196803倍，勝年9/9、9/9、8/9；均低於各自原X_local_2，保留risk_quota6原X2 168.739595倍/9勝。3新歷史/7原KPI精確引用，原KPI不重算；無新2026/Champion變更，原Agent待驗收。[報告](../RESULTS/c1-xlocal-c3-20261019/REPORT.md)、[TASK](../RESULTS/c1-xlocal-c3-20261019/TASK.md)。

目標是依市場狀況優化整套策略：選股／風格、配置／資金、入場、持有／停利、認賠退出及再進場。上行市場擴大複利，下行市場減少損失並研究正報酬的可能；先以長倉／現金範圍驗證，熊市翻正是期望，不是已保證結果或新增的逐段硬門檻。

原 `c1-roadmap-refresh-20261016` 文件任務及 `c1-buy-fill-wallet-20261016` 完整帳戶／Read已交付停止。`governance-routing-handoff-20261016` 治理任務已完成；`cost-aware-agent-routing-20261016`成本選路／Planner已完成；`level-reference-consolidation-20261017`L級引用／映射快照亦已完成停止供Read，沒有啟動下表PLANNED研究；本表不授權計算。實際進度見[CURRENT_STATUS](CURRENT_STATUS.md)，當前入口為[INPUT](CODEX_INPUT.md)／[STATE](CODEX_JOB_STATE.md)，原規劃保留[Roadmap TASK](../RESULTS/c1-roadmap-refresh-20261016/TASK.md)。共同要求沿用[SPEC](SPEC.md)，不另建Roadmap、Plan或治理鏈。

## 全專案總表

同一穩定Job承接後續增量；「既有階段COMPLETE／新增PLANNED」同時成立，不能把已完成成果重標為未做。

| 順序／原Job歸屬 | 目前狀態 | 要回答的問題／現有缺口 | 前置與證據 | 交付 | 下一決策 |
|---|---|---|---|---|---|
| 基礎：資料／PIT／共同帳務 | 既定研究範圍COMPLETE | 有來源與日帳可重現，vintage、公司權利、日內券商買力仍有代理限制 | [共同執行](../RESULTS/c1_execution_activation_20261014/REPORT.md)、[PIT稽核](../RESULTS/c1-forward-risk-capital-select-20261016/PIT_AUDIT.md) | 已有hash／帳戶／限制，原位引用 | 新假說是否由既有資料支持；不以補齊raw作門檻 |
| 基礎：P1～P4、RISK／CAPITAL／SELECT | 既有階段COMPLETE | 局部增益、現金／集中及泛化問題已辨識 | 下方原成果表與階段表 | 保留正負結果／原任務ID | 只做與已完成案例不同的增量 |
| 基礎：C1-INTEGRATE、35bps驗證 | INTEGRATE.1～.5與成本輪COMPLETE | 10bps候選9/9，35bps五套皆8/9、2025失敗 | [整合](../RESULTS/c1-integrate-preopen-jev-20261016/REPORT.md)、[35bps](../RESULTS/c1-preopen-35bps-candidates-20261016/REPORT.md) | 同成本0050／完整帳戶 | 以35bps作新主比較，原數字不改寫 |
| 基礎：BUY根因，C1-CAPITAL | 診斷COMPLETE | 未成主要是模型限價未觸；shadow不是策略收益 | [根因報告](../RESULTS/c1-buy-fill-rootcause-20261016/REPORT.md)／[VERIFIED](../RESULTS/c1-buy-fill-rootcause-20261016/VERIFIED.json) | 原因、預留、去重分布與兩假說 | 近期先回答「買到後依原出場規則，整體賺多少」 |
| 1．完整帳戶對照，C1-CAPITAL×INTEGRATE | COMPLETE；本輪已交付 | 原版／理想成交診斷／首次建倉1.00，最終複利差多少 | 五固定候選、既有35bps帳戶與同成本0050 | 同一連續帳戶全KPI、逐日帳務與訂單 | 結果支持調買法、資金、訊號或出場哪個瓶頸 |
| 2．結果Read與歸因，C1-CAPITAL×RISK×SELECT | COMPLETE；停在下一決策點 | 新增買到、原已成變貴／縮量、資金排擠、持有／退出的效果 | 完整帳戶對照 | 全期／逐年差異與機制分解，不能僅看標記收益 | 確定下一項少量增量，不預定根因 |
| 3．事前市場×個股狀態，C1-RISK×SELECT | 固定價格四態子集已測；其餘PLANNED | 上行／下行／震盪／轉折／UNKNOWN能否事前辨識 | 先Read，再用既有可重現訊號／原G可得部分 | 定義、覆蓋、切換／延遲、稀疏格／集中與誤判 | 狀態是否足以支持條件規則；不逐格選最佳 |
| 4．條件化單機制，C1-SELECT／CAPITAL／RISK | M/I/MI及X_local已測；其餘PLANNED | 選股、配置、買法、持有停利、認賠與恢復，哪項有增量 | 固定狀態與瓶頸；下方假說矩陣 | 每次只改一項、固定原策略對照 | 無改善留否定結果；不要求每候選各一套規則 |
| 5．必要交互及連續帳戶整合，C1-INTEGRATE | X_local單條件消融完成；其他PLANNED／舊五階段COMPLETE | 局部優點能否合起來，切換有何代價 | 至少一項支持的單機制，不要求全分支完成 | 少量兩兩交互、消融、同一帳戶整合 | 是否保留新研究候選；不自動替換Champion |
| 6．穩健性／候選身份，C1-INTEGRATE×FORWARD.1 | X_local必要分段/身份/兩path/固定25bps穩健性完成；其他PLANNED／舊協定COMPLETE | 年度／成本／路徑／前綴及相鄰條件是否穩定 | 整合或值得保留的單項候選 | 按需敏感度、固定程式／參數／來源與已見邊界 | 凍結後才做2026已曝光診斷；無優勢保留原版 |
| 7．未見觀察，C1-FORWARD.2～.5 | WAITING真正未見資料 | 真正未見資料下是否延續 | 固定身份＋新manifest／新資料 | 連續帳戶延長、同期0050／觀察數、持續累積 | 短樣本不足不換規則；無新資料不阻斷歷史研究 |
| 實盤差異／紙上，C1-LIVE.1～.5 | DEFERRED | 公司行動、缺價、零股／停牌、券商日內買力／交割、容量 | 具體可用證據，操作另行授權 | 已驗／UNKNOWN／影響、紙上批次紀錄 | 再決定是否落地，不自動串券商／下單 |
| C2最低回撤／C3平衡 | DEFERRED | 待恢復各自目標與取捨 | 使用者另有指示 | 同口徑KPI與曝險；C2不能全程現金 | 不把C1的MDD只報政策套給C3 |
| Workboard原生同步 | 未啟動／DEFERRED | 專案包含關係與阻擋依賴須分開 | 既有穩定Job／階段文字即可工作 | 若另授權再對應原生schema | 平台看板不是研究前置 |

## 共同口徑與策略架構

- 近期C1選優順序：2017–2025逐年嚴格勝0050（9/9）優先，再最大化複利；未達保留失敗結果，不降門檻、不加年份／贏家白名單。這是近期偏好，不改寫所有研究的SPEC。MDD只報，不作C1篩選、懲罰或排序。
- 新主比較為NT$1,000,000、2017–2025不中斷連續帳戶、單邊35bps總摩擦，不另疊加稅費。10bps及5／25bps為舊研究口徑／按需敏感度，歷史數字保持原身份；0050同本金／期間／成本／引擎比較，舊0050不同引擎參照須分列。
- 盤前用當時可得資料，一次固定標的、價格、股數與資金；所有實際買賣委託含未成、ETF、整零拆票≤15票，不是持倉最多15檔。15／20／25／30舊結果直接復用，本規劃不重掃。
- 經濟現金、已交割現金、應收應付、預留與未預留買力分開；不重複花錢，不預支當天未成交賣款。兩種買力政策保持不同身份；本近期五候選對照只做Preopen，不暗加settled搜尋。
- 2026截至10/12已曝光，只作固定歷史方案後診斷，不選winner／狀態／閾值，不稱新OOS。2017–2025及其既有前綴也不能改稱真正未見驗證。營收／財報依當時可用時間，UNKNOWN不倒填。
- 成交簡化沿RESEARCH-EXECUTION-ABSTRACTION；OHLC／OLHC、零股價格、公司權利、T+2日界線／券商10點買力、容量皆保留假設。研究收益不是實盤承諾，不為補逐筆／委託簿raw中斷研究。原Champion／FREEZE不變。

現有介面承接：**盤前已知的市場狀態×個股狀態 → Controller／既有選股規則產生目標 → Planner固定委託／預留／退出 → 共同成交及交割 → 同一連續帳戶**。保留可替換介面，不重建多層架構或讓各子策略各花一份資金／15票。持倉依賴目標要依新帳戶重算；純外生訊號按精確身份共用。

## 第一優先：成交後按原出場規則的完整績效

本節已由使用者另行授權c1-buy-fill-wallet-20261016，20個新帳戶與Read報告已完成核驗／發布；其他後續研究仍PLANNED。固定五個Preopen候選：`P3`、`CAPITAL_quota6`、`RISK_probe`、`risk_quota6`、`risk_quota6_original`。問題是買到後依原選股、風險、獲利、持有及退出規則走完，整體最終報酬是多少；5／10／20D標記收益只提供線索。

| 對照 | 固定與改動 | 成交／資金界線 | 結果用途 |
|---|---|---|---|
| F0：原35bps基準 | 精確來源相同帳戶與0050直接引用 | 原預留、票位、成交與交割 | 不重跑相同情境 |
| 理想成交診斷 | 在新帳戶每日重新產生且已獲買力／票位的合格BUY，僅放寬限價未觸，假設按該單原限價成交 | 事前統一適用，不按原帳戶事後UNFILLED挑單；資料／事件／停牌／鎖價排除及15票／預留照舊，不納入者分列 | 價格可能不在當日可成交範圍，是機制反事實，非實盤策略，也不是保證收益上界；強制買到虧損股可能更差 |
| F1：先驗H1首次建倉1.00 | 所有盤前首次建倉BUY用原參考價×1.00；其他買法、parking及原風控照舊 | 合法tick、依限價重算股數／預留／拆票，沿原OHLC／venue代理判斷，不保證實盤成交 | 量化可執行研究假說，非把原未成單直接改成FILLED；不預設全面掃1.005／1.01 |

固定的是規則，**不是原帳戶未來交易清單**。新成交改變持倉、買力、加減碼及出場後，必須逐日重新決策、同一帳戶承接；不能把漏買單收益加回原NAV、沿用已不適用的原賣單、把反覆需求流量當本金。不能只對未來贏家放寬。

交付各候選全期及逐年投報率、期末倍數、CAGR、0050超額／勝出年數、MDD／修復時間、波動率／Sharpe／Calmar、交易／換手／成本、現金／買力／未成預留、持倉集中及主要股貢獻；保留逐日訂單、模擬成交、持倉、現金、淨值與績效。先固定歷史方案，再看已曝光2026診斷，分開呈現實際截止與限制。

Read先比較全帳戶差異，拆新增買到、原已成買單變貴／縮量、資金排擠／配票、持有／退出與成本。理想與F1均改善才優先研究買法；理想改善但F1弱，查買價／預留／資金交互；理想也弱，回查訊號／持有／出場。這些只是決策分支，不是預先證實的根因。不得僅挑2025或局部成功案例。

## 事前市場狀態×策略環節：待驗證假說

先固定少數既有可重現訊號，使用前日已知資料、確認期／遲滯，定義上行、下行、震盪、轉折與UNKNOWN。不能事後用峰谷／全年報酬貼牛熊標籤；原風控或動能狀態不是已認證的牛熊分類器。先報覆蓋、切換頻率、識別延遲、樣本稀疏與集中，再考慮條件規則。原G只有可核時間序列／輸入才用；缺少部分標UNKNOWN，不填GREEN。

| 盤前狀態 | 選股／風格 | 配置／資金 | 入場定價 | 持有／停利與認賠退出 | 再進場 |
|---|---|---|---|---|---|
| 上行 | 測強勢／中長期互補 | 測有效曝險與資金排擠 | 測合理提高首次買到率 | 測讓贏家延續、避免過早停利，同時保留轉弱退出 | 測是否過慢回補而錯失續漲 |
| 下行 | 測轉弱／相對強度是否有辨別力 | 測減曝險／現金的保護與機會成本 | 原風控禁買仍禁買；便宜不代表應買 | 測認賠／回吐退出的延遲、未成與反覆成本 | 與撤出配對，不能只等慢訊號全綠 |
| 震盪 | 測名單穩定／風格錯配 | 測減少無效輪動 | 測追價是否增加反覆虧損 | 測持有確認／漂移區，非一律提早賣 | 測確認差異以減少追漲殺跌 |
| 轉折／恢復 | 測訊號恢復是否落後 | 測分批試買／恢復曝險 | H2已知漸進恢復1.00僅次要探索 | 檢查過早退出與錯失後續漲幅 | 測不同進出門檻／恢復速度與誤判 |
| UNKNOWN | 沿原策略已聲明fallback | 未知不當風險解除 | 條件定價沿原價 | 沿原規則，缺訊明列 | 不把未知當恢復訊號 |

矩陣每格都是待測問題，不是預定最佳映射。0050不預設為熊市防禦，強動能不等於低風險，提早停利／認賠也不保證較好。先隔離單機制，再比較固定規則與按狀態的規則，檢查市場判斷本身有無增量；不可一口氣全環節×五候選×價位大網格。

除全KPI，另報事前狀態內實際投組／0050收益、曝險、虧損／回吐、轉折錯失、換手與切換成本。非連續狀態日的收益須說明計算方式，不當成獨立可加總的子策略績效。所有狀態在同一帳戶切換，不拼接事後各段冠軍；熊市保護要同時揭露犧牲多少牛市複利與恢復速度。不自行引入放空、槓桿或反向商品。

## CAPITAL×RISK：條件掛價是一項子機制

先完成上方全帳戶對照與Read，才決定此策略族是否值得研究。先以H1首次建倉為共同適用範圍；只考慮原0.99與1.00，1.005／1.01待證據再擴。總體狀態與個股轉弱／回吐／波動／恢復只選少量事前可得欄位；不以未來MDD／峰值／贏輸分類。

| 對照族 | 只改哪件事 | 必須比較 |
|---|---|---|
| F0 | 原固定買價，復用 | 共同35bps基準 |
| F1 | 首次建倉固定1.00，本輪已計算，之後按身份復用；歷史負結論保留 | 普遍提高買價的效果 |
| M | 僅市場風險條件定價 | 同entry範圍F0及F1 |
| I | 僅個股風險條件定價 | 同entry範圍F0及F1 |
| MI | 市場×個股聯合條件定價，先固定互相確認或任一允許的邏輯 | F0／F1及M／I，辨識聯合增量 |

M／I／MI目前全為PLANNED，未預設低風險追價、高風險低接一定正確。先用既有診斷作市場風險×個股風險×entry交叉，列有效／非重疊樣本、集中、未成原因與後續分布；稀疏格不逐格最佳化，不按2025／2026挑閾值。UNKNOWN沿原價fallback並報覆蓋率。

本項先固定原選股、曝險、出場與parking，只改定價，不同時增添跳過BUY／減曝險；原禁買仍有效。規則固定也須重算新帳戶持倉／買力，保持35bps／15票／tick／venue／預留。不以成交率提高取代收益改善。H2三risk已知恢復樣本小且集中，列次要；加碼與parking不預設擴張。比較相對F0／F1複利、年度勝出、追價／誤判成本、現金／預留、集中／主要股貢獻與各風險格損益；條件價不勝固定1.00就保留否定結論。

## SELECT／RISK後續增量與INTEGRATE

先區分入池、訊號確認、風險解除延遲與掛價未成，再決定是否提早訊號；揭露誤判、35bps換手成本與新增持有風險。持有／出場側檢查回吐、退出延遲／未成、錯失後續漲幅與再進場配對，不預設一律提早賣。配置／資金側把未預留、預留未成、交割及主動風險現金分開，檢查保留現金換來的保護及恢復效率。

僅在單項有歷史證據後，少量比較「狀態×選股／入場／退出」、「原／提前訊號×原／新買法」、「原／新買法×原／新出場」。復用共同基準、報交互增量，先兩兩再判斷是否整合；不先開三維大網格、不強制每候選不同映射、不要求所有分支跑完才能結案。最後同帳戶消融、按需成本／路徑／既有前綴與鄰近閾值檢查，固定身份並保留否定結果。研究候選發布與Champion替換分開。

## 已完成證據與原任務ID

以下為當時口徑；10bps結果不能冒充35bps績效。所有原報告／帳戶／FREEZE按身份原位保留，不重跑舊696／44格及相同成本帳戶，不複製敘事另造知識庫。

| 原任務／紀錄 | 狀態／既有結果 | 剩餘限制／後續歸屬 |
|---|---|---|
| [共同帳務修正](../HISTORY/research_snapshots/c1_corrected_20261013/REPORT.md) `c1_corrected_20261013`／[當時2026](../HISTORY/research_snapshots/c1_forward_corrected_20261013/REPORT.md) `c1_forward_corrected_20261013` | COMPLETE；兩資金政策／盤前決策 | 券商日內時序歸LIVE |
| [2→3→4→1](../HISTORY/research_snapshots/c1_risk_2341_20261014/REPORT.md) `c1_risk_2341_20261014` | COMPLETE；原G／價格／投組／恢復與切換已有試驗 | 複利代價大、原G2026／兩波恢復來源不足 |
| [共同執行](../RESULTS/c1_execution_activation_20261014/REPORT.md) `c1_execution_activation_20261014` | COMPLETE；696設定；10bps Champion盤前287.248952×／已交割129.580633× | 現金／集中／實盤代理仍在，Champion不改 |
| [移存](../HISTORY/repository_setup_20261014/STRUCTURE.md) `repository_setup_20261014`／[精簡結構](../RESULTS/project_structure_20261014/TASK.md) `project_structure_20261014` | COMPLETE；003文件權責／Skills／routing | 不恢復002治理、鎖／ACK／多份Plan |
| [P1](../RESULTS/c1-p1-capital-order-20261015/REPORT.md) `c1-p1-capital-order-20261015` | COMPLETE；10bps378.862398×／164.316636× | 現金／追蹤未實質改善 |
| [P2](../RESULTS/c1-p2-annual-alpha-20261015/REPORT.md) `c1-p2-annual-alpha-20261015` | COMPLETE；10bps A172.069127×／110.403608×各9/9 | A25bps非9/9；較高複利B在2024失敗 |
| [P3](../RESULTS/c1-p3-max-compound-annual-20261015/REPORT.md) `c1-p3-max-compound-annual-20261015` | COMPLETE；10bps464.457499×／227.247265×各9/9 | 滾動8/9、2026輸0050；非真OOS |
| [P4](../RESULTS/c1-p4-walkforward-20261016/REPORT.md) `c1-p4-walkforward-20261016` | COMPLETE；10bps條件前綴360.035240×／160.518169×各9/9 | 族含事後P3 winner；冷啟動／回看偏誤；[未見協定](../RESULTS/c1-p4-walkforward-20261016/PROSPECTIVE.json)原觀察0 |
| [FORWARD／RISK／CAPITAL／SELECT](../RESULTS/c1-forward-risk-capital-select-20261016/REPORT.md) `c1-forward-risk-capital-select-20261016` | COMPLETE指定16階段；10bps RISK492.827168×／243.049974×、盤前quota6 480.836293× | 2026未改善；SELECT財務freshness不可識別，價格增量未超P3，不冒稱財務門檻已回測 |
| [INTEGRATE](../RESULTS/c1-integrate-preopen-jev-20261016/REPORT.md) `c1-integrate-preopen-jev-20261016` | COMPLETE五階段；10bps514.436168×／9/9，前綴476.510476×；2026+64.5827% | 高集中／現金／2026未改善；13帳戶；Jev auto最小驗證另記，非實盤啟用 |
| [35bps](../RESULTS/c1-preopen-35bps-candidates-20261016/REPORT.md) `c1-preopen-35bps-candidates-20261016` | COMPLETE；五候選皆8/9、2025失敗；最高失敗risk_quota6 151.591241× | 2025+36.5664%低於同成本0050+36.8507%；2026皆輸0050；12帳戶已完成 |
| [BUY根因](../RESULTS/c1-buy-fill-rootcause-20261016/REPORT.md) `c1-buy-fill-rootcause-20261016` | COMPLETE；20份診斷、11,900日原批次0差異、新策略帳戶0；歷史未成名目92%～93%為模型限價未觸 | H1首次建倉1.00／H2恢復1.00僅假說；2026有效樣本少，完整績效NOT_ESTIMATED |

本輪[完整帳戶對照／Read](../RESULTS/c1-buy-fill-wallet-20261016/REPORT.md) `c1-buy-fill-wallet-20261016`：20新帳戶、12原基準復用；F1歷史均較差且仍8/9，2026改善但不反選；IDEAL含行情外價格，不能當可實現上界。下一步僅列入場定價／品質與資金×持有退出鏈兩個待決策問題，未啟動M/I/MI或下一研究。

## 原穩定Job階段承接

既有階段只作完成索引，完整驗收與負例仍在原TASK／REPORT；下列不新增執行授權或重編歷史。前置是研究順序，不是新治理門檻。

| 原Job／階段 | 已完成內容 | 本次規劃如何承接 |
|---|---|---|
| C1-RISK.1／.2／.3／.4／.5：均COMPLETE | .1市場曝險；.2個股轉弱／回吐；.3投組×市場；.4集中；.5退出與恢復配對 | 依Read固定事前市場／個股狀態，再測有差異的配置／停利／認賠／恢復；不重測舊G格 |
| C1-CAPITAL.1／.2／.3／.4／.5：均COMPLETE | .1買力分解；.2配票／拆票；.3退出未成；.4未承諾資金停泊；.5無效換手 | 完整成交帳戶優先，其後條件定價；RISK決定是否改目標，CAPITAL決定如何預留／下單 |
| C1-SELECT.1／.2／.3／.4／.5：均COMPLETE | .1PIT可識別性；.2週期互補；.3評分／替換；.4風格與恢復；.5歷史／前綴／成本 | 先查訊號延遲／可得資料，再少量狀態×選股增量，不將舊240日袖套重新命名再掃 |
| C1-INTEGRATE.1／.2／.3／.4／.5：均COMPLETE | .1機制／身份；.2消融；.3有限組合；.4全期／前綴／成本；.5固定版本 | 新證據後才做新增小交互；舊完成不等於新市場條件整套已驗證 |
| C1-FORWARD.1：COMPLETE | 固定原規則／來源／已見邊界，原協定可復用 | 新候選只增版本身份，不能把已見2026重切成新OOS |

## FORWARD、LIVE與擱置事項

| 原階段 | 狀態 | 前置與交付／下一決策 |
|---|---|---|
| C1-FORWARD.2 | PLANNED | 有新輸入才綁獨立manifest、日期／股號／PIT／日曆／截止；不改舊前綴，修訂另分類 |
| C1-FORWARD.3 | PLANNED | .2後延長同一帳戶，承接NAV／持倉／未交割；舊收益非前瞻，fresh1m診斷另列 |
| C1-FORWARD.4 | PLANNED | .3後比較同期0050／成本／觀察數；凍結前已發生但未看稱留樣，凍結後才是即時前瞻 |
| C1-FORWARD.5 | PLANNED | .4後持續累積，不按短期輸贏改規則；改版後已看段歸研究，無新資料不阻斷歷史工作 |
| C1-LIVE.1 | DEFERRED | 公司行動真實權利／股數與缺價carry／殘留估值，分代理與已驗 |
| C1-LIVE.2 | DEFERRED | 零股時段／價格、停牌／鎖價／事件，沿研究簡化且未知明列 |
| C1-LIVE.3 | DEFERRED | 富邦／玉山盤前預約、買力／T+2／銀行10點時序須具體驗證，不先宣稱支援 |
| C1-LIVE.4 | DEFERRED | 容量／流動性／滑價與成本，起始1m及成長後規模分開 |
| C1-LIVE.5 | DEFERRED | 前述差異後才談紙上／模擬批次；真資金操作另需明確指示 |
| C2最低回撤／C3平衡 | DEFERRED | 使用者恢復後各自比較同KPI／現金／曝險／修復與取捨，不由C1替代定案 |
| Workboard同步 | 未啟動／DEFERRED | Project→原六Job→階段為包含；parent阻擋依賴另建正確映射，平台不是研究前置 |

`COMPLETE`只表示原指定範圍交付，不表示所有問題解決；`PLANNED`未授權、`DEFERRED`擱置。本輪遵循[精簡派工](DISPATCH_CONTRACT.md)／[工作規則](WORKSPACE_POLICY.md)，唯一原Writer，不分派文書helper，不為展示呼叫Jev、不讀無關key。已完成計算按身份復用，共用輸入與帳戶一次處理；不向002寫入／push。Roadmap文件任務當時已完成；其後僅c1-buy-fill-wallet-20261016獲授權研究至本輪決策點。**完整帳戶對照交付後停止；後續條件化／新優化、FORWARD未見觀察、LIVE、C2／C3、看板均未啟動。**

## 2026-10-18原主線增量：X_local（限定本輪）

決策actor為claw_aistock，來源INPUT e6aa5a5/blob6332cbec，承接C1既有3/4、有支持才6；原Writer只執行，不代寫原Agent驗收或下一輪決策。前案M/I/MI與X_global維持COMPLETE/原負例，沒有改成未做。

本輪先核個股restore/blocked與未標於base flag的原core/240D長袖套硬guard；雙袖套安全且已知才允許X_local多1次盤前退出確認，原Controller/目標/入場/資金不變。最多3新歷史實際完成3，三套由8勝到9勝/159.875662、168.739595、164.861510倍；按歷史固定身份保留。必要分段/前綴/退出回補/成本與集中診斷採已保存帳戶，不新增交互或掃參；2026歷史封存後3次單年診斷約+37%，較F0差，未反選。細節[本報告](../RESULTS/c1-position-exit-confirmation-20261018/REPORT.md)、[TASK](../RESULTS/c1-position-exit-confirmation-20261018/TASK.md)。

原native turn01a14d51-c1f2-7232-9248-b7fd85da5112，受理0507290已push；L3請求SolHigh/實測UNKNOWN，1位既有readonly helper回收，原harness空followup回傳使嚴格native_response.target關聯UNKNOWN，未偽造或另開Writer。7,140新日帳/23KPI獨立核對PASS，167tests/package PASS，source40a35b3 exact-SHA CI39099241827 PASS；本輪限定交付COMPLETE，原Writer停止，自然完成事件/原native turn及回執留同TASK；原Agent採納待其驗收、未冒充actor。Workboard原生同步未做/DEFERRED（本輪不改既有網站接線），不是平台已同步。FORWARD.2～.5等待真未見資料，LIVE/C2/C3及Champion不變；完成後Writer停止，原Agent再驗收及決定下一個既有主線增量，未預授權下一派送。

## 2026-10-18增量：X_local額外M/I消融

原INPUT固定3probe×without_M/without_I共6歷史帳戶全部完成，10個F0/X_global/完整X/0050按hash引用；沒有同時移除兩條件或新2026。三候選都保留完整X，最高168.739595倍/9勝，未支持拿掉任一額外門檻；第5只覆蓋此必要消融，不把整個交互/整合標完成。第6引用前案完整X分段/前綴原hash，新6帳戶只分析保存年度分段，無新成本/路徑/未見驗證。獨立13,164日帳/43metric scalars/16KPI身份、171tests/package PASS；source99767b9 exact-SHA CI39128709328 PASS，限定交付COMPLETE/原Writer停止。[報告](../RESULTS/c1-xlocal-state-ablation-20261018/REPORT.md)、[TASK](../RESULTS/c1-xlocal-state-ablation-20261018/TASK.md)。原Agent待驗收；Workboard原生同步DEFERRED/本輪不改接線，FORWARD.2～.5真未見資料仍WAITING，LIVE/C2/C3與Champion不變。

## 2026-10-18增量：X_local成交路徑穩健性

原INPUT固定三probe×F0/fullX各6個OLHC連續歷史帳戶已完成，原OHLC七份精確引用，0050實際2開盤整股/3盤後零股且無後續單可證兩path經濟等價、不另第七帳戶。Preopen仍有盤中零股啟動價差，故不假定路徑等價；逐單獨立價格/時序與帳務核對PASS(13,164日/101,498票/70,641成交)，43metric scalars/13身份。三fullX兩path均9/9、同path優於F0；OLHC最高167.229275倍，原OHLC168.739595倍，不挑path作策略。沒有新2026/掃參或擴矩陣。第6只覆蓋固定兩path，其餘穩健性未做不冒稱全完成。[報告](../RESULTS/c1-xlocal-path-robustness-20261018/REPORT.md)、[TASK](../RESULTS/c1-xlocal-path-robustness-20261018/TASK.md)。176tests/package與sourceef104cd exact-SHA CI39133489100 PASS，限定交付COMPLETE/原Writer停止；原Agent待驗收，Workboard目前無原生入口，未同步/minimumexistingoperator followup另留回執；不改網站接線。FORWARD真未見WAITING、LIVE/C2/C3及Champion不變。

## 2026-10-19增量：固定25bps/OHLC成本敏感度

僅25bps/OHLC/Preopen三F0/fullX＋0050矩陣，37指定receipt/hash及來源/輸入/策略路徑查核；2個已完成compact F0精確復用、不為補逐單重算。只新算3X/quota6F0/0050共5完整歷史帳戶，7份35bps直接引用。X25=259.95/264.81/267.02倍；25bps F0與X均9/9，X只提高複利、未增加勝年，部分MDD較差而未用來選優。成本排名改變，不能泛稱最佳策略267倍而忽略費率。獨立10,970日/67,473逐單價格及帳務/14KPI身份與180tests/package PASS；2compact缺orders/fills/holdings/逐股明細，6歸因標量只引用原receipt。第6僅覆蓋固定25bps、未增其他費率/path/年份/調參；35原資料身份不改。[報告](../RESULTS/c1-cost25-20261019/REPORT.md)、[TASK](../RESULTS/c1-cost25-20261019/TASK.md)。sourceb2a2725 exact-SHA CI39146279752 PASS，限定交付COMPLETE/原Writer停止，原Agent待驗收；Workboard無原生入口未同步/既有操作者補真回執，FORWARD真未見WAITING，2026本輪0、LIVE/C2/C3/Champion不變。
