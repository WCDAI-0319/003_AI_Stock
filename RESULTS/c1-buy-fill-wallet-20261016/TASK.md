# c1-buy-fill-wallet-20261016

狀態：COMPLETE；2026-10-16本對話Do原C_AIStock_1受理，唯一Writer／價格與帳務計算者。INPUT blob20995bb48b3a8062ee4a7d98f40be5d68fd4c88a，dispatch0f0c56e8eab2637bb317457954cef6cf050f3183，base39fe5206402fa23ab390365782471f427cb3c9a1；乾淨ff-only至bb522cbd57d5b67b758b887901d448b53e8985fd，遠端僅INPUT/STATE更新。

目的／停止：五固定Preopen候選F0精確復用、IDEAL與F1完整連續帳戶；2017–2025最多10新帳戶，固定後2026 fresh1m至10/12最多10個已曝光診斷。35bps每邊總摩擦、同1m、15票、9/9勝同成本0050優先再複利；MDD／集中只報。交付績效／瓶頸與最多2–3後續假說即停，不啟動M/I/MI、H2、牛熊分類、訊號／出場優化、LIVE/FORWARD/C2/C3或替換Champion。

原資料／CODE／MODEL／FREEZE／RESULTS及002、TW_Stock/DATA、Initial_Files遞迴唯讀。寫新CODE/c1_buy_wallet_20261016、入口／最小tools/tests、本RESULTS與必要CURRENT/ROADMAP/INDEX/STATE；runtime用DATA/local。共用原panel/features/long-cache只讀一次，原696/44格、35bps12wallet與20診斷不重跑、不複製基準帳戶。

Skills：research/performance/validation/execution-planner；以brainstorming界定已批准的有限hook設計、writing-plans計畫留此唯一TASK、test-driven-development先合成RED→GREEN、verification-before-completion驗證。原Writer直接main已授權，不另建worktree／Plan／治理／reviewer。固定SOL_HIGH（gpt-6.1-sol high請求），實際host model/effort/root token UNKNOWN；helper0，固定profile略過Jev/API0／不讀key。

## 結果前固定的場景與實作

互斥場景依原診斷：parking_intent優先parking_ETF；probe原Controller當日已知restore>0且(restore<1或本日restore增加)且目標>0為risk_recovery；其餘原盤前qty<=1e-8為first_entry；否則add_existing。零股殘留qty>1e-8仍算既有部位，不用事後整張／成功成交與否定義首次；清倉後再次零持股可再次first_entry，與H1一致，並非一生首買。0050若為主目標且非parking_intent沿同分類，真parking保持原價；風控禁止BUY不改。分類取原盤前帳戶，在當日actions處理前，與舊診斷同seam；t=0不送單。

F1只在原Planner每個BUY的band決定後、股數計算／預留／拆票之前，依上述first_entry把band改1.00；其餘原Planner邏輯含parking／退出／quota保持。用隔離namespace的原method工作副本／最小hook，不更改原檔／模組全域。原qty_reference與停泊釋放公式保持原規則，因改價造成的資金排擠由新帳戶承受。

IDEAL只在原成交function合成事件中，對已預留BUY、原有效bar/volume/非stale/非locked且全天low>limit的A類情況放寬favorable條件，按原limit成交，維持首次合法venue時段與原買力檢查；日內已觸但指定venue不符不強制。SELL與原可成交BUY逐行沿用原定價。逐筆assumed_fill、ordinary OHLC/quote、low-minus-limit與名目價差標記；僅機制反事實，不是真實可成交／保證收益上界。原日成交後按新帳戶重算往後目標／持有／出場，不回填F0清單。

## 執行計畫／checkpoint

1. 原五候選／0050／35bps receipt、來源與場景綁定；合成測試先RED→GREEN（IDEAL排除／原可成交價／SELL／無預支、F1場景／先定價縮量／15票、連續帳戶退出）。
2. 單一Experiment復用面板及features，10歷史新帳戶／receipt按hash可續跑；先凍結來源／方案／歷史結果，不看2026新結果。
3. 相同程式10個2026 fresh1m已曝光診斷，不調參。
4. 新完整帳戶發布、KPI／年報酬／現金預留／場景與股貢獻對照、機制差異與不可加總歸因、最多三後續假說。
5. 獨立來源／帳務／預留／持倉／交割／KPI驗證、合成／package與exact-SHA既有CI，main發布、完成後停。

起始checkpoint當時：1 RUNNING，其餘PENDING；實際完成證據依下方紀錄。既有Roadmap／診斷／35bps evidence按原身份引用。

執行前排錯：IDEAL首案至2025-04-30在舊validation-only函式失敗，reserved768384548.1142328比cash768384548.1142325多2.384e-7，僅2 ULP，原絕對1e-7容差不足；尚無完成receipt或輸出帳戶。隔離副本將此被丟棄的舊驗證結果容差改max(1e-7,8 ULP)，實際Planner預留／SettlementBook／成交與金額不變，舊檔bytes不改。新增合成回歸先RED，允許2ULP、0.01元超支仍拒絕；其餘六案例已PASS。此屬既有授權最小排錯，不增加策略參數或研究情境。

historical P3 IDEAL COMPLETE：12976.843165989×，receipt0053fd462f6fdb8316abf5ed；只算新差異。

historical P3 F1 COMPLETE：97.219737093×，receipta290e554e743da3de19cda87；只算新差異。

historical CAPITAL_quota6 IDEAL COMPLETE：13594.208251874×，receipt26cb69e567bdd19c7462e4b7；只算新差異。

historical CAPITAL_quota6 F1 COMPLETE：99.775051303×，receipt3baa37bcf6b5e7817d874de7；只算新差異。

historical RISK_probe IDEAL COMPLETE：13348.409613030×，receipte63ea9ca144bd47146461c67；只算新差異。

historical RISK_probe F1 COMPLETE：120.622776394×，receipte438cb3174a69c922f8c1b3a；只算新差異。

historical risk_quota6 IDEAL COMPLETE：14364.323350087×，receipt146ca3f62576fc31b064c813；只算新差異。

historical risk_quota6 F1 COMPLETE：125.378440276×，receipt9c73f2bda14d30b5c6925717；只算新差異。

historical risk_quota6_original IDEAL COMPLETE：13521.429440176×，receiptfd724b5d0c37e2b0e98472e9；只算新差異。

historical risk_quota6_original F1 COMPLETE：123.558296636×，receipt45a58941e257996c4eca6836；只算新差異。

Checkpoint2 COMPLETE：10個歷史新帳戶完成，HISTORICAL_FREEZE先保存至RESULTS後才進2026；sources／declaration身份固定，未載入2026。首次建倉F1五套期末倍數皆低於F0，保留負結論；IDEAL是違反當日可成交價域的機制反事實，巨大倍數不當實盤收益或上界。每phase單一Experiment，共用既有panel/features/long-cache，沒有重算原帳戶。接續同方案2026診斷，不因歷史或2026擴搜尋。

2026 P3 IDEAL COMPLETE：4.037931225×，receipt2401dbf22a75fa76e42bc2d0；只算新差異。

2026 P3 F1 COMPLETE：1.838792527×，receipt79c1dd8696348dcc0bf232e2；只算新差異。

2026 CAPITAL_quota6 IDEAL COMPLETE：4.015647889×，receipt4ff4c83425e1165edb302c48；只算新差異。

2026 CAPITAL_quota6 F1 COMPLETE：1.832639781×，receipt581dfe324121bb56cc40ba66；只算新差異。

2026 RISK_probe IDEAL COMPLETE：3.958670913×，receiptad3996459da2e3d395bbd868；只算新差異。

2026 RISK_probe F1 COMPLETE：1.799019888×，receiptf20e3bfc2c9a573da050828b；只算新差異。

2026 risk_quota6 IDEAL COMPLETE：3.965008267×，receipt18f19876f6208b5c2b910a3f；只算新差異。

2026 risk_quota6 F1 COMPLETE：1.828990274×，receiptc96562bab2a48a582a1e6cd2；只算新差異。

2026 risk_quota6_original IDEAL COMPLETE：3.974133152×，receipt2fe87a5647266f9f2dfc8f66；只算新差異。

2026 risk_quota6_original F1 COMPLETE：1.802820819×，receipt73d9144d87a44c1cef54809b；只算新差異。

Checkpoint3 COMPLETE：相同來源/情境10個2026 fresh1m診斷完成；先歷史freeze，之後沒有改價／場景／候選。Checkpoint4已發布20新完整wallet、12原F0/0050直接引用；REPORT與KPI/逐年/現金/場景/配對流量/主要股/next_decision已落地。Checkpoint5獨立核對首次PASS：23,800新日列、177,334委託、137,384成交、10,816個IDEAL assumed fill；逐股actions/qty、gross T+2/買力/現金/NAV/貢獻/KPI重建，非新simulate。新verifier將大量scalar np.isclose換成相同atol+rtol公式以控制既有CI時長，不改判定門檻或研究來源；接續全測試／package與發布。

必要檢查PASS：126 tests／74.899秒（含新完整receipt獨立重建），package PASS，72本機導航連結與四既有檔案／新目錄範圍PASS；本次新artifact約73MB，僅20個新帳戶，基準無複製。成功新wallet20、完成前除錯中止嘗試2，原研究重播0；新source在歷史freeze後無修改。VERIFIED綁compact表格／REPORT與分析tool/test hashes，新增綁定檢查接續定向核對後發布；不再擴測或改策略。

成果綁定定向receipt檢查PASS（42.169秒，無simulate），126全測試與package既有PASS保留。Checkpoint5接續main成果提交及exact-SHA CI，完成後只作文件回執收尾，不重算20帳戶或下一研究。

22:05同任務補充已受理：發布前遠端dcca45a加入CI省額規格（最新INPUT blob bb3a8c27511ca6c4bca60204d795aab17df81698／補充dispatch6addbfd978b78295341ecd0fef21460bf5798792），原研究範圍／20完成帳戶及source hashes保持。首次push因遠端前進被拒，未觸發本輪CI；rebase只在STATE尾段衝突，依resolving-merge-conflicts保留遠端補充與本機實際RUNNING兩種意圖，未重播策略。

CI最小修補完成並核對：push/PR八個指定敘事paths-ignore、workflow_dispatch、同workflow/ref取消過期、setup-python pip cache；單job／原固定action SHA／read權限／測試／package／timeout均保持。YAML區塊與縮排靜態核對、15個純文件／程式／依賴／模型／帳戶／混合情境PASS；無新增測試／依賴／job／matrix／排程或artifact上傳。WORKSPACE_POLICY只補一句source CI＋純文件closure規則。126本機測試、帳務、package成果復用。首次成果source包含本修補，只跑一輪exact-SHA CI；closure只改已忽略敘事並標[skip ci]，不再要求其自身CI。若billing拒跑只記真實BLOCKED_BILLING，不加購或重試。54分鐘快照非即時餘額、不宣稱節省比例。

Checkpoint5 COMPLETE：成果47cc8614f00b7893a645819b3b18cb9570941b4c已push main；exact-SHA CI 38915049036 completed/success，URL https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38915049036 。既有CI含本次workflow變更及126測試／package均PASS；本機20新帳戶獨立核對／來源／126測試／package證據保留，不再重跑研究或測試。

本輪總計：20成功新wallet，12原F0/0050 receipt復用，2個完成前浮點排錯中止嘗試，原研究重播0，helper0、Jev API0；宿主model/effort/root token UNKNOWN。保存全日訂單／成交／持倉／現金／NAV／貢獻、KPI／逐年／場景／次決策；沒有新9/9可執行研究候選，不以2026反選、不改Champion。最多兩個後續問題僅供Read，未啟動下一研究。

CI節流驗收：本輪唯一成果source run成功，未分修補另跑CI；純文件closure只修改paths-ignore涵蓋的TASK/STATE/CURRENT/ROADMAP並標[skip ci]，因此不要求／宣稱closure自身完整CI PASS。VERIFIED是來源提交前本機驗證快照，其中PENDING指當時；此TASK與STATE記實際雲端完成。最終只核remote HEAD／乾淨工作樹，停止。
