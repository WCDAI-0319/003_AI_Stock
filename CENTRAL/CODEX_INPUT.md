# C1 長期達標研究
task_id: c1-target-research-20261026
repo: WCDAI-0319/003_AI_Stock
branch: main
target_branch: main
executor: C_AIStock_2 / Codey
codex_thread_id: 01a15f28-0a1d-7ef2-9f40-6cbc374a5746
work_class: L3
recommended_main_work_class: L3
requested_main_profile: SOL_HIGH
requested_main_model: gpt-6.1-sol
requested_main_effort: high
runtime_policy_path: CENTRAL/AI_RUNTIME_LEVELS.json
runtime_policy_blob_sha: 4f56db0ddceb9fc2185ec4a3a01661a9563e9d5c
publication_base_commit: b62eb5090d14862e3cb98d88d98e1604235a37d3
predecessor_task_id: c2-kpi-delivery-20261026
predecessor_completion_sha: 779138e11ceb63f427a992474ff0692bcb8e3aaf
task_path: RESULTS/c1-target-research-20261026/TASK.md
report_path: RESULTS/c1-target-research-20261026/REPORT.md
report_channel_id: C0CBXJ635K7
completion_policy: TARGET_MET_AND_REQUIRED_LOCAL_EVIDENCE_COMPLETE
continuation_policy: AUTONOMOUS_RESEARCH_SAME_TASK_UNTIL_TARGET_OR_REAL_BLOCKER
aggregate_research_round_limit: NONE_FIXED_BY_THIS_TASK
aggregate_account_limit: NONE_FIXED_BY_THIS_TASK

## 任務及完成條件
使用者最新明示：「這張單做完就要達標；未達標Codex要想辦法繼續研究到達標」，並授權派工。這是本新長期研究單，不重開任何已完成任務。以正常可用的既有資源自主續研，不把三輪／十二帳戶或單次回合結束當結案條件；不承諾一定存在達標策略，不捏造成功。

本單驗收：固定同一策略身份，2017–2025每年嚴格勝同期同引擎0050（9/9）、100萬元連續帳戶全期至少70倍並追求更高複利；2026同起訖／本金／35bps單邊成本與0050比較，策略報酬嚴格較高。2026現有已曝光截至2026-10-12，先用既有同期間資料；不能稱全年達標，不能用延長截止掩蓋失敗。這是使用者對本單加強的9/9條件，不回寫舊案當時SPEC。MDD只完整揭露，不增加不得惡化門檻。達標須有來源／PIT限制、因果性／必要核帳／局部測試／候選穩健性證據；歷史與2026目標分列，不以一項成功冒充全部完成。Champion／LIVE採納仍獨立保留，不自動替換。

## 自主研究路線
先復用前案已存摘要與帳戶：弱勢買入過濾版（核心同成分自然漂移＋原deadband＋known_weak_buy_veto）歷史166.306636倍、8/9，來源332ebe9／d10f119；A原account a6a751acb76aa81e048802d0與匹配父項5e605028fedda8858d743c5e。56分段配對source23c76b8、摘要補交779138e支持兩段條件保留，不是新holdout；未有A本版2026值，不能挪用父項+56.4101%。既有正負例、原歷史X及同成本0050精確復用，來源身份矛盾先查。

先固定A本身，核可復用來源後做一次既有2026同截止診斷。繼而以歷史研究支持的原因分析「市場狀態×目標品質×資金／成交×持有退出／恢復」；弱年依每版本全年比較確認，不假定永遠同年。不只提價或少賣，不把全部現金當可自由追回的收益。

未達標就於同TASK預宣告下一批少量可驗假說，自主設計、實作、試驗、必要交互／穩健性及淘汰；已有單項正證才做交互。現有架構無有價值增量時，可以在同C1目標和硬規則內研究不同選股、配置、長倉／現金風控與恢復機制，不限於修A，先說明可得證據和與負例真正差異。不按年份／贏家白名單切規則，不窮舉大網格或改名重掃。沒有值得驗證假說先由Agent研究選路，不以負結果直接問使用者GO。

每批事前在同TASK固定規則、來源、對照、候選選法、必要帳戶數與合理預估，完成後記實際用量／時間與採否，再自主下一批；批次計數只作成本／價值檢查，不另造任務／批准關卡，也不自行重置歷史消耗。無授權總輪次硬上限，不代表付費或無限平行運算授權。用現有本機／訂閱正常資源，遇真配額／宿主期限就保存可續位置，標PAUSED／BLOCKED及原因，不稱COMPLETE或假裝背景仍在跑。

## 防過擬合與硬規則
2017–2025為研究；每個候選規則／參數及歷史採否先固定，再對同一身份最多一次既有2026診斷，exact已完成結果只復用。2026不作評分搜尋、門檻／規則選擇或反覆改到贏的反饋；失敗不能據其特定日期／股票追參，下一假說須有獨立歷史／事前機制依據，仍揭露多次診斷的選擇偏誤。不稱已見期間新OOS。新增行情截止／真正未見觀察另列具體協定和授權，不為本單偷偷取新2026價格。

固定單邊35bps總摩擦、原盤前一次決策、每天最多15實際買賣票（含未成及整零拆票，非持倉上限）、原OHLC與按需OLHC、原T+2／確認買力，未成賣款不得預支，不重複預留。無槓桿／放空／反向商品，不改硬假設。財務PIT首次公告／vintage未知保持UNKNOWN，不把代理時鐘認證為真PIT；允許在合法既存歷史來源核證，需改PIT假設／新資料權限則先列真正取捨。集中、現金、成本及主要股票貢獻全面揭露，禁止事後剔贏家來拼收益。

共享資料與帳戶只由原C2單線計算，主L3不默默升級；真正獨立需要可用至多2個helper，不重讀共享raw／不雙寫，由coordinator整合。L4／L5子工作沿既有映射及具體理由，不升根；L6、付費API／新憑證／權限／服務維護或額外金錢成本仍須明確決策。模型／tokens無證UNKNOWN。

## 執行、交付、精簡派工
Root發布後只單獨交#私訊aistock原Agent；Agent主責讓原C2 do job及工單內研究選路，普通checkpoint記錄並繼續，完成／實質進展／精確阻塞直接回Root。不把總管或Jarvis變成前置批准；真正進階分歧／解卡由既有上層協助，工具專有缺口才轉Jarvis，不群組ACK接龍。

按既有契約先核唯一Writer與去重；真接受本INPUT後，單次同步accepted blob／新native turn／RUNNING及TASK並回讀再實質工作。不沿用前次人工Do或56回執冒稱新單已啟動。原生回合結束非研究完成；若因宿主需分回合，原Agent在可用合法正常接續能力內續同TASK，不重送已執行邏輯步驟。UNKNOWN／拒絕保存原回執與精確缺口，不換身份／入口繞過、不新設專用恢復工具；缺宿主續作能力如實報Root，授權不等於已有常駐能力。

可寫003新工作版本CODE／MODEL版本／必要tools/tests、本RESULTS與ignored DATA/local，必要更新STATE／CURRENT_STATUS／ROADMAP／RESEARCH_INDEX導航及本單最新目標說明；不另建治理文件。INPUT固定；舊TASK／報告／帳戶／manifest、FREEZE原計算碼、raw、002與Initial_Files不改。修錯誤另版並保留原證據，已有STARTED／完成科學身份fail closed，文書缺失不重跑數值；檢查每次命令退出碼。

每批保存完整經濟帳務與必要來源身份，只驗受影響本地行為、因果／保存成交核帳／package；未受影響證據復用，不每小步全測。GitHub Actions額度不補，不啟動／重試CI、付款或改workflow；提交[skip ci]，本地與雲端證據分列，雲端NOT_RUN非PASS。舊欠驗原位保留，不阻斷已授權本地研究。

每個實質checkpoint保存「距目標差多少、做過什麼、採否、下一批及用量」與可分享RESULT_SUMMARY，Agent回原單獨Slack串；沒有實質新結果不發ACK。普通負結果或輪次到點不能標COMPLETE。本單研究達標且必要本地證據齊全才完成；CI未做如實揭露，不宣稱實盤／專案所有階段已完成。真正無法繼續時報已試路線、原因、可行選項／代價與推薦，等待實質決策，不只問「繼續嗎」。
