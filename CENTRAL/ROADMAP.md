# 主線與研究 Roadmap

Project：`003_AI_Stock`（TW Stock台股策略研究）。共同規則由[SPEC](SPEC.md)管理，實際狀態見[CURRENT_STATUS](CURRENT_STATUS.md)，原結論從[研究索引](../RESULTS/RESEARCH_INDEX.md)進入。**本表本身不授權開工**；實際授權／進度依固定INPUT／STATE及原TASK。

## 目標、口徑與狀態

- C1近期選擇偏好：使用者明示的「2017–2025逐年嚴格勝0050，再最大化最終複利」。這是近期任務選優順序，**不是暗改SPEC為所有研究通用九年硬門檻**，亦非未來勝出保證；未達標保留原候選與否定結果，不加年份／股票例外。
- MDD只報告，不作C1候選篩選、懲罰或排序；集中度與主要獲利股貢獻仍須揭露。事前可得的個股／投組回吐可作待測風險訊號，不能用全期MDD或未來峰值決策，亦不自動新增使用者限制。
- 同1m本金、同一2017–2025連續帳戶、同PIT／帳務／0050、每邊10bps與5/25bps敏感度，兩買力分開。盤前一次固定標的、股數、價格、配置；實際買賣含未成交、ETF、整張／零股≤15票，不是持倉最多15檔。15/20/25/30舊結果直接復用。
- 經濟現金、銀行已交割款、應收應付、預留承諾、未預留可用買力分開；不得重複花已預留款或預支當天未成交賣款。T+2日帳不等於券商／銀行日內實測。
- 2026至10/12已曝光，只作凍結後診斷，不選新參數。新未見區間須先固定規則／來源身份；無新資料不阻斷其他歷史研究。成交簡化沿用RESEARCH-EXECUTION-ABSTRACTION，不以逐筆、排隊、容量raw齊全為門檻。
- `COMPLETE`表示指定範圍已有證據，不表示問題全解；`PLANNED`表示已規劃、未授權；`DEFERRED`表示擱置。已完成階段依原TASK標記；未授權PLANNED／DEFERRED不自行啟動。派工與唯一TASK沿用[DISPATCH_CONTRACT](DISPATCH_CONTRACT.md)，不加授權鏈、鎖或ACK。

## 已完成基礎：保留原任務編號

| 原任務／紀錄ID | 狀態 | 已完成證據與範圍 | 尚存缺口／歸屬 |
|---|---|---|---|
| `c1_corrected_20261013`／`c1_forward_corrected_20261013` | COMPLETE | [共同帳務](../HISTORY/research_snapshots/c1_corrected_20261013/REPORT.md)、[2026單年](../HISTORY/research_snapshots/c1_forward_corrected_20261013/REPORT.md)：兩資金政策、日帳、盤前決策 | 日內銀行／券商相容性歸C1-LIVE；不混用舊口徑 |
| `c1_risk_2341_20261014` | COMPLETE | [2→3→4→1](../HISTORY/research_snapshots/c1_risk_2341_20261014/REPORT.md)：原G、價格／投組風控、分批恢復、ETF／低波動切換、配票已有試驗 | 複利代價大；原G2026序列／原恢復來源不足，不列成全部未測 |
| `c1_execution_activation_20261014` | COMPLETE | [共同執行研究](../RESULTS/c1_execution_activation_20261014/REPORT.md)：PIT、固定決策、15/20/25/30、退出／資金／停泊與局部風控，696設定 | 原Champion盤前287.248952×／已交割129.580633×；現金、集中與實盤假設仍在 |
| `repository_setup_20261014`／`project_structure_20261014` | COMPLETE | [移存](../HISTORY/repository_setup_20261014/STRUCTURE.md)、[精簡結構TASK](../RESULTS/project_structure_20261014/TASK.md)：003文件權責、AI／Skill／Jev routing | 不沿用002複雜治理，不另造知識庫／架構／多份Plan |
| P1：`c1-p1-capital-order-20261015` | COMPLETE | [報告](../RESULTS/c1-p1-capital-order-20261015/REPORT.md)：ranked_cash與15票順位，378.862398×／164.316636× | 倍數提高，平均現金與追蹤誤差未實質改善；CAPITAL只測新差異 |
| P2：`c1-p2-annual-alpha-20261015` | COMPLETE | [報告](../RESULTS/c1-p2-annual-alpha-20261015/REPORT.md)：120/240日袖套、弱股退出／cap／恢復；A172.069127×／110.403608×各9/9 | A在25bps非九年全勝；B複利較高但2024輸，不重掃舊格 |
| P3：`c1-p3-max-compound-annual-20261015` | COMPLETE | [報告](../RESULTS/c1-p3-max-compound-annual-20261015/REPORT.md)：固定464.457499×／227.247265×各9/9；240日袖套、動態配置、成本／路徑已測 | P3輪固定最優參考；原滾動8/9、2026輸0050，不是真OOS，未改Champion |
| P4：`c1-p4-walkforward-20261016` | COMPLETE | [報告](../RESULTS/c1-p4-walkforward-20261016/REPORT.md)：條件式前綴360.035240×／160.518169×各9/9；冷啟動／分數可核 | 族含事後P3 winner，回看偏誤仍在；2026選回P3未改善；[未見方法](../RESULTS/c1-p4-walkforward-20261016/PROSPECTIVE.json)已凍結，未見觀察0 |

原編號、來源hash、帳戶與否定結果原位保留，只引用、不重跑；不重編P1～P4或重跑P2/P3舊格／原696格。原Champion／FREEZE不變，研究候選進main不等於Champion替換。

## Project → Job主卡

以下為新的穩定Job ID，不冒用舊編號；每個Job的`.1`～`.5`為階段子卡（如3.1～3.5的表示法），不是五個獨立TASK或五次授權。前置依賴是研究先後，建議順位不代表開工。

| Job ID／主題 | 狀態 | 目標／缺口 | 已完成來源 | 前置依賴 | 成果驗收 | 建議順位 |
|---|---|---|---|---|---|---|
| C1-FORWARD／泛化與未見留樣 | .1 COMPLETE；.2～.5 PLANNED | 區分族回看、前綴與真前瞻，固定規則後累積新觀察 | P3/P4、PROSPECTIVE | P4；觀察需未見綁定輸入 | 身份／已見前綴／新區間可核，不假稱OOS | 1；身份準備可先行 |
| C1-RISK／風險、退出與恢復 | COMPLETE | 市場／個股／投組、獲利回吐與集中；退出與再進場配對 | 舊2→3→4→1、局部風控、P2/P3 | 共同帳務、P4限制 | 有限單變量／必要組合，同帳戶全KPI、退出未成／錯失反彈 | 2；研究優先 |
| C1-CAPITAL／資金與15票 | COMPLETE | 未預留買力、票位、未成交／無效換手，不把全部現金當閒置 | P1、共同執行、[原改善Plan](../HISTORY/research_snapshots/c1_2024_2026_plan_20261013/FINDINGS_AND_IMPROVEMENT_PLAN.md) | P1、兩買力／票數介面 | 現金／預留分解、交易增量／成本、輪動公平比較 | 3；不同修改面可協作 |
| C1-SELECT／PIT選股與風格 | COMPLETE | 財務freshness、週期強度、評分／替換、風格恢復 | P2/P3、P4歸因、原改善Plan | 既有PIT來源／族偏誤限制 | 事前可得訊號、前綴／成本／集中對照，無年份／贏家白名單 | 4；先分清執行混淆 |
| C1-INTEGRATE／有效機制整合 | PLANNED | 防止各局部好、合起來差；同帳戶整合增量 | P1～P4、後續Job原成果 | 至少一項RISK/CAPITAL/SELECT增量＋FORWARD.1 | 消融→少量組合→全期／前綴→凍結；無改善留原版 | 5；非要求全分支完成 |
| C1-LIVE／實盤差異確認 | DEFERRED | 真股數、盤前委託、日內交割、容量，對照研究假設 | assumptions／wallet、OPEN_PROBLEMS | 具體券商／可用資料，落地另有授權 | 已驗／未知／影響分開，先模擬或紙上，非實盤承諾 | 6；不阻斷研究 |

本輪[c1-forward-risk-capital-select-20261016](../RESULTS/c1-forward-risk-capital-select-20261016/TASK.md)完成FORWARD.1及RISK／CAPITAL／SELECT各五階段；[報告](../RESULTS/c1-forward-risk-capital-select-20261016/REPORT.md)保留全部正負結論。下表已完成列保留原目標，實際結果以本輪證據為準；INTEGRATE等未執行。

## C1-RISK：風險、賣出與再進場

已測代價：共同執行的局部風控盤前287.25→219.65倍、MDD42.98%→37.07%，期末財富少23.53%；已交割129.58→108.37倍、MDD39.33%→35.54%。更早199.57倍基準下原G166.37倍、portfolio_staged39.23倍、lowvol50僅12.05倍，該批2024仍未勝0050。這是不同基準的已完成取捨，不能當P3上已測效果。原G缺2026序列及原兩波恢復來源，不把未知當GREEN。

| 階段ID | 狀態 | 目標／新增缺口 | 已完成來源 | 前置依賴 | 成果驗收 |
|---|---|---|---|---|---|
| C1-RISK.1 | COMPLETE | 市場分級／曝險的有限新差異，原G只作已測比較，含未知狀態 | 舊2→3→4→1、局部風控 | P3/P4基準與盤前時序 | 固定假說、可用時間／缺訊處理；不重跑舊G／趨勢格 |
| C1-RISK.2 | COMPLETE | 個股轉弱／獲利回吐退出，區分普通再平衡，未成交仍持有 | P2弱股退出、原改善Plan | RISK.1 | 目標／實際賣票／殘留與原因逐日對照，價量盤前確定 |
| C1-RISK.3 | COMPLETE | 投組自身弱勢與市場強弱聯合曝險，處理指數強而持股弱 | 舊portfolio/wallet/rotate、P4歸因 | RISK.2 | 少量單變量、未知／冷啟動明列，保護與強勢期複利犧牲一起報 |
| C1-RISK.4 | COMPLETE | 單股／前三集中：有限目標分散／漸進減碼，不事後刪獲利股 | P2 cap、舊lowvol、P3/P4集中表 | RISK.3 | 目標上限與漂移／未成超額分開；主要股淨利／正獲利占比 |
| C1-RISK.5 | COMPLETE | 每個退出配對恢復：價格／相對強度、分批試買、確認期／進出門檻差 | 舊staged、P2三確認、P3恢復 | RISK.4、共同Planner | 同帳戶有限票位退出／回補，未知不解除；錯失反彈、切換、成本、修復及倍數，MDD不選優 |

每個風險階段在試驗前就成對聲明退出與再進場，不等RISK.5才補恢復；RISK.5整合檢查連續執行代價。RISK負責為何降／升目標；CAPITAL負責相同目標如何預留、定價、計票。共用訊號／結果只處理一次，不由兩Job重算同案。

本輪RISK.1～.5 COMPLETE：最高新增probe492.827168×／243.049974×各9/9；其他市場／回吐／集中取捨均存檔。2026反低於P3，不認定泛化改善；單股集中仍在。詳本輪報告。

## C1-CAPITAL：資金、配票與輪動

P1已證明排序增益不等於現金／追蹤改善；停泊、退出優先、買賣價帶、15/20/25/30已測。後續不是一律提高買價、降低賣價或重掃票數。

| 階段ID | 狀態 | 目標／新增缺口 | 已完成來源 | 前置依賴 | 成果驗收 |
|---|---|---|---|---|---|
| C1-CAPITAL.1 | COMPLETE | 定位真正未預留買力，區分候選不足、預留未成、交割／主動現金 | P1分解、P4 cash_decomposition | P1共同帳務 | 各類不重疊，應收／承諾不再配置一次，先聲明新差異 |
| C1-CAPITAL.2 | COMPLETE | 固定15票內重要退出、大額買入／缺口、拆票與小殘留順位 | 共同執行、P1 ranked_cash／票位 | CAPITAL.1 | 含未成實際≤15、非15檔；同目標比未排票／縮量與追蹤 |
| C1-CAPITAL.3 | COMPLETE | 賣價未觸、鎖價／事件、未排票分因；有限盤前退出價／跨日殘單 | 舊SELL1.0／退出.98、P1/P4分類 | CAPITAL.2 | 不假設賣出必成，未成賣款不供當批BUY；成交改善與收益／成本分開 |
| C1-CAPITAL.4 | COMPLETE | 只用未承諾資金比較停泊ETF／留現金與固定釋放，辨別風險現金價值 | 原停泊、P1 stable gate | CAPITAL.3 | ETF同算票位／成本，未成釋放款不預支，不重複花預留款 |
| C1-CAPITAL.5 | COMPLETE | 減無效換手：平滑／漂移區、強弱輪動執行順序，風險退出不被微調擠掉 | 原改善Plan、P1追蹤、P2/P3目標 | CAPITAL.4，先用既有目標 | 兩買力同帳戶報倍數／年超額／現金／成本／未成；新排名訊號歸SELECT |

本輪CAPITAL.1～.5 COMPLETE：盤前quota6為480.836293×；結算最佳新增227.038297×未超P3，保留P3。現金未明顯改善，aged exit／sweep／相對順位負例均保留。詳本輪報告。

## C1-SELECT：PIT、週期強度與風格

P2的120/240日、6/12檔及配比、弱股／cap，與P3週期／權重／動態配置均已完成。須先說明新訊號／機制差異，不把240日袖套重新命名再掃。

| 階段ID | 狀態 | 目標／新增缺口 | 已完成來源 | 前置依賴 | 成果驗收 |
|---|---|---|---|---|---|
| C1-SELECT.1 | COMPLETE | 營收／財報PIT、fresh／失效／中性fallback增量，優先現有資料 | [原時序查核](../HISTORY/research_snapshots/c1_2024_2026_plan_20261013/SOURCE_RULE_REVIEW.md)、固定targets | 來源hash／當時可得日期 | 公告時間／缺口明列，跨年相同規則，不倒填新公告或因補raw停工 |
| C1-SELECT.2 | COMPLETE | 核心與中長週期相對強度互補，有限有原因的新假說 | P2/P3袖套／週期格 | SELECT.1 | 舊case身份復用，先宣告新差異，僅前收可得資訊 |
| C1-SELECT.3 | COMPLETE | 評分／強弱替換、名單保留、權重形狀／漂移，兼看集中 | P1追蹤、P3 power/buffer／貢獻 | SELECT.2 | 先隔離目標變更再交同Planner，不以成交落差冒稱純選股增益 |
| C1-SELECT.4 | COMPLETE | 市場狀態與風格／袖套切換、恢復回切，避免永久稀釋強C1 | 舊rotate/lowvol、P3動態、P4族覆蓋 | SELECT.3 | 少量因果狀態／確認，未知不當恢復；無年份／贏家白名單，不拼接最佳段落 |
| C1-SELECT.5 | COMPLETE | 新選股完整歷史／前綴／成本驗證，凍結後才看2026診斷 | P2/P3年度、P4偏誤／冷啟動 | SELECT.4 | 同帳戶九年超額／倍數與全KPI，族形成偏誤如實報，無改善不擴網格 |

本輪SELECT.1～.5 COMPLETE：註冊cache缺財務freshness欄位，來源可識別性負結論已存；未偽稱營收門檻已回測。六個價格新增均未超P3，保留P3，年度／前綴／成本／2026診斷完成。

## C1-FORWARD：泛化與真前瞻

P4已完成條件式前綴協定及凍結方法；下面缺的是新候選固定身份與真正未見觀察，不再把舊協定當全新待測。重新分割已見2026不能恢復成新OOS。

| 階段ID | 狀態 | 目標／新增缺口 | 已完成來源 | 前置依賴 | 成果驗收 |
|---|---|---|---|---|---|
| C1-FORWARD.1 | COMPLETE | 固定待觀察規則／兩買力、程式／來源hash、凍結時點／已見邊界 | [P4 FREEZE](../RESULTS/c1-p4-walkforward-20261016/HISTORICAL_FREEZE.json)、PROSPECTIVE | P4，新候選只增身份 | 復用協定，列族／參數已見範圍，先固定再看新結果，不暗換Champion |
| C1-FORWARD.2 | PLANNED | 新資料獨立manifest綁日期／股號／PIT target／日曆，舊前綴不得改 | 原來源manifest、P4更新方法 | FORWARD.1，有新輸入才做 | 實際截止／公開可用時間可核，資料修訂另分類，不改原registry |
| C1-FORWARD.3 | PLANNED | 延長固定同一帳戶，只報新段，舊收益非前瞻、不分段重設本金 | P4已曝光2026 wallet／入口 | FORWARD.2 | 承接前段NAV／持倉／未交割，先核舊日帳一致，fresh1m診斷另列 |
| C1-FORWARD.4 | PLANNED | 同期0050比較新觀察數／收益／成本／風險，區分留樣與即時前瞻 | P4未見觀察0與10/12邊界 | FORWARD.3 | 凍結前已發生但未看只稱留樣，凍結後才有即時前瞻；短樣本不冒稱充分OOS |
| C1-FORWARD.5 | PLANNED | 持續累積不按短期輸贏改規則，新版本將已看段重歸研究 | P4／SPEC曝光政策 | FORWARD.4 | 前瞻／新研究版本分開可追溯，無新資料不阻斷其他歷史增量 |

## C1-INTEGRATE：有效機制整合

| 階段ID | 狀態 | 目標／新增缺口 | 已完成來源 | 前置依賴 | 成果驗收 |
|---|---|---|---|---|---|
| C1-INTEGRATE.1 | COMPLETE | 少量可整合機制與接口／來源，固定P3/P4與Champion對照 | P1～P4、增量Job原報告 | 至少一項增量結果＋FORWARD.1 | 每機制列新／否定證據，不要求全分支或新raw完成 |
| C1-INTEGRATE.2 | COMPLETE | 同基準單機制消融，確認效果來自哪個變更 | 各Job單變量帳戶 | INTEGRATE.1 | 相同輸入／設定直接引用，只算真正差異，不重跑舊研究 |
| C1-INTEGRATE.3 | COMPLETE | 少量必要組合，風險／選股／預留／票位只在一帳戶發生 | 單機制有效結果與負例 | INTEGRATE.2 | 無雙帳戶／各給15票／重複預留，含未成成本，不拼接年度冠軍 |
| C1-INTEGRATE.4 | COMPLETE | 2017–2025／前綴、5/10/25bps、倍數／年超額及集中 | P3/P4 KPI與驗證方法 | INTEGRATE.3 | 近期C1偏好選優、MDD只報，全KPI／修復／cash／主要股貢獻，2026只凍結後診斷 |
| C1-INTEGRATE.5 | COMPLETE | 凍結可重現新版本／未見邊界，說明是否值得換候選 | INTEGRATE.4、FORWARD規格 | INTEGRATE.4 | 無增量保留P3／原版與否定結果，研究發布非Champion或實盤啟用 |

本輪整合514.436168×／9勝、前綴476.510476×／9勝，2026+64.5827%未改善。有限消融與兩組交互、13新wallet及Jev最小auto驗證見[c1-integrate報告](../RESULTS/c1-integrate-preopen-jev-20261016/REPORT.md)。僅preopen，原Champion保持。

固定成本後續驗證[c1-preopen-35bps-candidates-20261016](../RESULTS/c1-preopen-35bps-candidates-20261016/REPORT.md)：只重播原五候選單邊35bps，不新增參數搜尋。五套全部8/9（2025失敗），兩種0050成本基準均無合格；最高倍數失敗案例risk_quota6 151.591241×。2026均輸同成本0050，原策略／Champion／FREEZE保持。12新wallet；Jev跳過；不新增Roadmap lane、下一Job或實盤授權。

後續[c1-buy-fill-rootcause-20261016診斷](../RESULTS/c1-buy-fill-rootcause-20261016/REPORT.md)完成20份原BUY分析及11,900日原批次重建；沒有新策略帳戶。模型未成主要為限價未觸；只提出首次建倉／已知風險恢復的1.00影子假說，整體可追回績效NOT_ESTIMATED。2026已曝光且樣本少，不據此調參。診斷交付後停止，第二階段完整帳戶回測尚未授權，不新增lane或派工。

## C1-LIVE：實盤待確認，不阻斷研究

| 階段ID | 狀態 | 待確認目標／缺口 | 已完成來源 | 前置依賴 | 成果驗收 |
|---|---|---|---|---|---|
| C1-LIVE.1 | DEFERRED | 公司行動真實權利／股數入帳、缺價carry／長殘留估值 | P3/P4 stale／合成單位說明 | 具體公司行動／報價證據 | 代理／實際差異、金額／持續時間分開，合成units非真股數認證 |
| C1-LIVE.2 | DEFERRED | 零股時段／價格、停牌、漲跌停、事件拒單／未成 | orders/status／OHLC假設 | LIVE.1，可用交易／券商資料 | 已驗／未知分開，沿用研究簡化，不以逐筆／委託簿raw阻斷研究 |
| C1-LIVE.3 | DEFERRED | 富邦／玉山等具體券商盤前批次、買力、T+2與銀行10點日內時序 | 兩買力日帳、SPEC／既有討論 | LIVE.2，具體功能文件／測試環境 | 分清預約受理／觸價／交割可用，不先宣稱支援或預支未成賣款 |
| C1-LIVE.4 | DEFERRED | 本金擴大後容量／流動性／滑價與成本代理 | 1m起始／大資產wallet、5/10/25bps | LIVE.3，現有可用資料 | 1m與大資產限制分開，不承諾倍數可實現，不以新raw齊全結案 |
| C1-LIVE.5 | DEFERRED | 紙上／模擬盤前批次、異常紀錄，再討論真資金落地 | LIVE.1～.4差異表 | LIVE.4，操作另有明確授權 | 盤前一次／實際≤15票／拒單未成可追溯，Roadmap不自動下單、串券商或啟用服務 |

## 擱置分支

| 原分支 | 狀態 | 目標與前置 | 未來成果驗收 |
|---|---|---|---|
| C2／最低最大回撤 | DEFERRED | 待使用者恢復，共同本金／帳務，不能全程持現金取巧 | 同0050全KPI、曝險／現金、回撤修復與投報代價 |
| C3／投報回撤平衡 | DEFERRED | 待使用者明定取捨，不挪用C1的MDD只報告政策替C3定案 | 可解釋的報酬／回撤取捨與同口徑證據，不冒稱C1已完成C2/C3 |

## Workboard文字對應與下一步

| 文字關係／欄位 | 將來可對應內容 | 本輪界線 |
|---|---|---|
| Project | `003_AI_Stock` | 專案容器名稱，非已建立的原生Workboard ID |
| Job主卡 | 六個C1穩定Job ID，原P1～P4與C2/C3不重編 | 主卡彙整同一工作，未派工、未新增正式研究TASK |
| 階段子卡 | 每Job`.1`～`.5`共30階段，原表含狀態／目標／來源／缺口／依賴／驗收 | 包含關係，不是額外授權、Plan或重複TASK |
| 依賴 | 前置欄研究先後，跨Job讀已完成成果，共用資料／回測只處理一次 | **不得把原生parent的阻擋依賴語意當Project→Job→階段的包含關係**；將來按真實原生schema分開映射，本輪不呼叫Workboard |
| 狀態／來源 | COMPLETE連原RESULTS／HISTORY，未做為PLANNED/DEFERRED | 非已安裝、同步、啟用看板或RUNNING受理 |

最新同任務授權已完成INTEGRATE.1～.5與Jev最小自動選路驗證；前輪FORWARD.1／RISK／CAPITAL／SELECT仍保持原成果，不重跑。FORWARD.2～.5、LIVE、C2/C3未啟動，沒有新資料、看板、下一研究Task或實盤授權。本任務發布／CI驗證後停止，不自行啟動下一Job。
