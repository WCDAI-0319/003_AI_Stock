# tw-193-executable-capacity-realistic-fills-20261112

task_id: tw-193-executable-capacity-realistic-fills-20261112
repo: WCDAI-0319/003_AI_Stock
target_branch: main
executor_intended: C_AIStock_2
writer_intended: C_AIStock_2
native_thread_id_to_reuse: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
source_head_sha: aa30bb1d696e355a18ca240312ba41867c848465
predecessor_task_id: tw-193-validation-and-trade-quality-20261112
predecessor_status: COMPLETE
predecessor_writer_stopped: true
predecessor_state_blob_sha: 208228fcf94b545928112b9172c348ec79452836
predecessor_task_blob_sha: 17f1216f5ff4f2664a9a1483d6135bcdd29a0eee
predecessor_research_sha: ac7f9ec3435e91d39b38536fb1cc5f5b1c1fe9cc
predecessor_completion_sha: aa30bb1d696e355a18ca240312ba41867c848465
predecessor_ci_run_id: 43157486957
roadmap_reference_sha: 8fdef20ea614ce886df86ae7b01dd9349fa75f1b
dispatch_contract_sha: 3390d6c6cfa6d75583eceb80d7d44a28b75cec2f
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
observed_main_model: UNKNOWN
observed_main_effort: UNKNOWN
reuse_decision: ORIGINAL_C2_ONLY_PENDING_NATIVE_RECEIPT
research_window: 2017-2025
holdout: 2026_SEALED
research_budget_twd: 0
roadmap_alignment_publisher_review: PASS_CAPACITY_MATERIALITY_TO_EXECUTABLE_LEDGER

publication_status: PUBLISHED_AND_ADMITTED
native_codex_started: true
status: COMPLETE
writer: C_AIStock_2
writer_stopped: true
completion_sha: 0bbd7ef596ba0fa18373e591e26d306efc1c691b
ci: PASS_SOURCE_43168117720

- **預計交付**：193／E1／必要A2及0050的盤前可得流動性容量、現實成交與買力情境之完整帳戶比較；按初始與成長後資金拆解超量訂單、可成交性、損益及來源限制，交可執行研究規格、驗收證據及可採／不可採結論。
- **Roadmap 對應**：003 C1 193進攻策略驗證與落地，直接處理前案已證容量材料性：229.82倍原模型在5%事後容量情境降至84.46倍，且5個股票日模型成交超全天量；同時保留勝率與中位報酬及真實費用的既定比較。

發布者語意審核PASS：Roadmap現行193驗證落地，前案實證容量可能翻轉策略排序；本單直接重跑可交易假設帳戶並交結論，非僅盤點或推遲研究。

使用者指示「003也派工」，承接本對話已確認：193 策略初始100萬元並連續複利後，可能超過個股交易容量；以盤前當時可知資訊決定可行委託，並處理真實成交與權益差異。重點是可信完整帳戶與實際運用所需資訊，不是追逐某一回測倍數。

## 先釐清來源和成交時鐘

沿已完成 193 固定原帳 c7c57a57e07f1034009d8d13、牌告帳戶及容量研究，精確復用前案，不重跑同設定只為改名。追查 2025-03-12 6949 等超全天量案例，核 raw／調價價格和成交量的股數、張數、拆股及合成權益單位、來源／時間及整零票是否可比；可能的資料／單位問題不可直接判定真實成交不可能，確認影響範圍與其他四個超100%案例。日成交量不得當盤前已知，用前一日或更早有效成交量、成交額、可觀測盤中／盤前成交資料及原始股價建立可追溯的盤前決策代理；若僅有日線，提供多種明示假設與可重算敏感度，不偽稱已驗開盤深度、排隊位置或券商實際成交。辨別實際進場／退出窗口、盤前一批的整股及盤中零股，2017–2020盤中零股制度適用日期應官方核實，不能以2020後制度回填早年。

## 容量與規則共同重跑

按同資料、時間、台幣100萬元連續初始、原193訊號及適用風控建立盤前可得量能上限，嘗試合理參與率、缺量／停牌／漲跌停與限價不觸等低中高成交情境；只限用過去已知量來預估可送量。成交仍須取決於未來該時段實際可成交數，但若無分鐘逐筆證據，用明示代理並分別標記價觸不等於成交、量能不可得／無法驗收。不可用未來整日量作盤前決策；事後實際全天量可做上界檢查／歸因，不得單獨作可交易證明。處理超量拆單、部分成交、未完成及跨日重送，盤前每天一批、實際票含未成交／整零股拆分不超15；退出和買單優先序、延遲風險及漲跌停限制一致明列。若交易規則因容量改變，重跑完整連續NAV、持股、資金及策略路徑，非只刪除少數交易；同方法比較原193、E1、必要A2及同成本0050。容量和風險的有限情境／必要交互在選前宣告，不做事後大範圍掃參。

分開比較100萬元起始複利自然成長的逐日帳戶，以及多個事前選定的起始資金／固定資金或容量壓力情境（僅供研究，不能將資金定期重置的結果當連續複利）；逐年記NAV、超容量票、部分／未成交、資金閒置、換手、滑價成本、損益、年化、最大回撤、勝率／持倉週期中位數與大贏家捕獲。分交易量占比／規模／年度、進出場方向和市場狀態交叉分析，說明哪些問題只在資金複利後出現、哪些在初始規模就存在；量不足不確定時如實不作具體容量保證。輸出可自訂資金規模與歷史流動性上限的可重算方法及分段資金承載性，不聲稱保證可買賣。

## 交割、成本與權益

依官方及原帳證據明確分同一交易日買賣T+2淨額交割、盤前委託時尚未成交賣單，以及前日賣款的可用時點。模型不得把尚未成交的賣款冒充盤前已確認買力；如富邦當期是否受理無現金／淨額預約及券商買力未知，分保守已確認買力與有證據條件式淨額模型，分別報成本、暴露與效益。T+2付款10點及收款一般11點非同日淨額需中間一小時墊款的證據；按交易日曆和帳本核驗，不憑推定宣稱券商接單。採前案富邦公開牌告／股票與ETF稅分開及最低手續費、實際四捨五入未知列情境；個人優惠與逐期歷史價格／滑價未核時不能標真實實收。比較有效資金、不同金額、低成本／滑價壓力及收益，記錄來源與適用日期。

依真實持股與前案暴露排序，核權益因子、權利股數／現金、配股／息、可交易及付款日是否造成重大差異；先查少量最高曝險事件並量化影響，代理未知單獨列出，不把取得所有歷史事件原件設為所有研究前置。2017–2025，2026封存；前期與歷史被多次查看不能稱全新OOS。最終分開說明①可重現的模型情境②可能改變排名的未知③尚未取得證券商實單或權益驗證。

## 原生承接與邊界

前案已完成、原C2停止，CI核前案研究SHA；原C2為唯一預定Writer。先核原thread及是否有同範圍在途工作；正式paper中央INPUT及STATE保留其原身份，本研究單獨RESULTS/INPUT／STATE／TASK，不改paper排程、Library帳本或券商。復用已有資料、報告及測試，依證據自行完成全部可做研究與負例、帳務核對、測試、CI、推送及遠端讀回，不因例行決策中斷，不自動升Champion／LIVE或付費；重大資料空缺列可核結果及影響。不得另開同一計算Writer，原生受理與觀測模型僅能按真回執填寫。

| 工作包 | 原C2／範圍 | 驗收 |
|---|---|---|
| 校驗原始單位和時鐘 | 原C2唯一Writer，對照前案和官方可得資料 | 原5案例、整零股與資料誤差分列 |
| 容量與銀行路徑 | 同一計算者，單帳戶與材料性驗證 | 可得資訊、整零成交、逐票與逐日核帳 |
| 全期與資金規模 | 原C2，固定研究流程 | 本金／容量／策略交叉結果與成本、回撤、年度、勝率、中位數 |
| 測試與交付 | 原C2 | 報告／來源／參數hash，來源CI及遠端讀回 |

配置按CENTRAL/AI_RUNTIME_LEVELS.json：L3 SOL_HIGH；前案writer_stopped，宿主thread在本環境不可調用，待原生受理，requested與observed分開。單線共用資料與帳務，不新增Writer。

## 原生受理

原 C_AIStock_2 thread `01a15f28-0a1d-7ef2-9f40-6cbc374a5746` 以本使用者回合 `01a1ce5e-7347-7d93-bb69-66c74b32bd15` 原生接手；固定 INPUT blob `641e49e50a856609954ab792f8a43d7efc8ec90b`。前案 blob 與已停止狀態核對一致；本單單Writer計算，紙上帳戶及排程不動。

## 滑價試跑修正

第一版滑價試跑可得到超出當日高低價的模擬價格（base L 224／5754、M 172／5002），保留 v1 local 帳戶但不採用績效。新增成交價必須在同日普通行情高低價區間的條件，超出時不成交，以 v2 獨立身份重跑所有情境；普通OHLC仍不能證實零股行情或實際排隊。

## 本機研究與驗收

證交所STOCK_DAY四份月資料對齊五個超量案例，原檔成交股數與OHLC全部相符；真實股數映射及零股／時段量未知。完成26個v2連續帳戶，盤前量均只讀前一日及更早，局部成交、三種價格／零股假設、資金規模和已交割／同日淨額買力分列；D1/D2為事後單因素定位，非選優。原版100萬M為568.74倍，但零股、價格及權益假設主導，不列實盤績效。高曝險2461／2543／6658股數與現金代理及來源限制另報；真實股利與券商接單仍未知。4項獨立驗證、570項 repo 測試及 package PASS；來源提交 GitHub CI PASS。

## 來源研究與驗收

來源研究提交 `0bbd7ef596ba0fa18373e591e26d306efc1c691b`，GitHub 標準測試 [PASS](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/43168117720)。本機另對 26 個情境進行獨立核帳；標準 CI 不等同逐筆真實成交驗證。真實權益股數對應、盤中排隊、券商接單及個人費率仍未知。
