# CODEX_INPUT — C1 P2：003 年度勝率約束下最大複利

task_id: c1-p2-annual-alpha-20261015
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
target_branch: main
dispatch_base_sha: 14c13d9addcbd43f94b00c711ca5a56dfd411e7a
executor: 原 Codex，單一正式 Writer
authorization: 使用者要求只在003體系搜尋最高複利，並偏好2017–2025逐年勝0050

## 目標
在003既有資料、選股/Controller/Planner、PIT、帳務與每日實際≤15張委託限制下，搜尋 **2017–2025逐年報酬皆嚴格勝0050時，最終複利最高** 的單一因果策略；同步保存無逐年限制的最大複利對照及兩者Pareto取捨。2024落後是研究問題，不得設定年份/個股白名單或事後拼年度冠軍。

## 工作
按 README → CURRENT_STATUS → ROADMAP／OPEN_PROBLEMS → SPEC／MODEL → RESEARCH_INDEX／P1 REPORT、DISPATCH_CONTRACT 與 Skills 增量讀取；P1 ranked_cash 378.862398×、原287.248952×為既有可重用基準。僅用003體系，不調用或移植002研究、Job4或其候選。

可研究003原生中長期動能/相對強度、個股/組合弱勢退出與再進場、條件式0050配置、單股集中度及盤前配票；先用既有2024失分歸因排有因果依據的假說，預先聲明有限格/篩選準則，再單變量→必要組合。避免只為修2024稀釋2020–2021。全程同一連續帳戶、統一0050與10bps成本，兩種買力政策分開；不預支未成交賣款。2017–2025研究/滾動驗證；2026截至10/12已曝光，只供定規後診斷，不用來選擇規則。維持原Champion與FREEZE不變。

## 交付
同一TASK及可重現新候選；逐年策略/0050差與勝出年數、資產倍數/CAGR、2024差距、MDD/修復、集中度、現金/成交/換手與成本/成交路徑敏感度、2026診斷。分別公布：A逐年全勝中最高複利；B無年度約束最高複利；若A不存在，明報未達並保留最接近的Pareto候選，不宣稱達標。分段滾動檢驗需清楚揭露樣本已曝光及未真正OOS。精簡測試、驗證後Push main回報SHA/CI。不要擴建治理或啟動新Agent。

GitHub/Slack發布不代表宿主受理；若宿主拒絕，不自動重送。