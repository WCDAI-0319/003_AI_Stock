# CODEX_INPUT — C1 全面研究 Roadmap 補全（僅文件任務）

task_id: c1-roadmap-full-scope-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 17efd5603d744cd9d56e2fa2945ada58930c1d1f
executor: 原 C_AIStock_1 Codex，唯一正式 Writer
authorization: 使用者「派工吧」，延續完整Roadmap check之要求
channel: GitHub固定入口；不透過Slack

## 目的
一次補齊正式研究Roadmap，範圍為文件規劃，不授權啟動新策略回測。原Roadmap只有P1～P4及泛稱後續改善，缺風險、資金、選股、整合、實盤等完整主線。

## Roadmap 結構
沿用原有C1 P1～P4及舊任務編號，不重新編號完成的工作。為尚未執行的研究主題訂穩定Job ID，階段為3.1～3.5一類可獨立追蹤的子卡ID（示例，實際應避免衝撞既有名稱）。各Job與階段列目標、狀態、已完成證據、待解缺口、前置依賴、成果驗收及建議順位；未授權者均PLANNED/DEFERRED，不能稱RUNNING。不要讓一個實際Job拆成多個重複TASK或授權。

必含研究領域：
1. 已完成基礎：共同PIT與帳務、盤前固定決策、兩買力與15實際票、P1買力/順位、P2逐年勝0050、P3九年勝最高複利、P4前綴選擇。引用RESULTS而不複製。
2. 風險策略：市場/個股/投組風險與轉弱退出、獲利回吐、賣單成交、再進場、曝險調整、單股與前三持倉集中度；舊局部風控已完成的試驗與複利代價不得當成未測。
3. 資金策略：經濟現金/settled cash、應收應付、盤前買力預留和可用未預留買力、停泊ETF、15票配置、退出優先/未成交/成本及無效換手、強弱股輪動，保留兩資金政策公平比較；不重複花已預留款。
4. 選股策略：營收/財報PIT、核心動能、長240日袖套、不同週期相對強度、強弱股替換、風格切換/恢復、評分選股與集中度；新增假說必可事前取得，不重跑P2/P3舊格、不用年份/股票白名單。
5. 泛化/整合：P4族群回看偏誤與2026已曝光問題、真前瞻留樣的資料身份及固定規則；研究完成後整合增量有效機制，以相同連續帳戶重新驗倍數、年度超額、MDD（只報告）、成本與集中度。
6. 實盤界線與擱置分支：公司行動/缺價、零股/停牌/漲跌停、券商盤前委託與交割日內可用、容量；列待核而不阻斷研究。C2最低MDD、C3平衡繼續DEFERRED。

## 目標與取捨
C1近期研究優先按使用者明示「2017–2025逐年勝0050，再最大化最終複利」，MDD不參與選優；2026至10/12已曝光，只能診斷，不能拿來選參數。CENTRAL/SPEC.md當前並未將九年全勝寫成通用硬門檻，因此在Roadmap清楚區分近期研究選擇偏好與SPEC共用規則，不暗改SPEC。歷史P3固定464.457499×/227.247265×是已完成參考，不是新真OOS，也不代表已更換原Champion。

## Workboard 準備
把Roadmap整理為 Project → Job主卡 → 3.1～3.5階段卡可對應的文字結構（穩定ID/狀態/依賴/來源），供將來原生OpenClaw Workboard使用。本次不開發、安裝、啟用、同步Workboard；不要錯用原生parent的阻擋依賴語意。

## 執行與交付
依AGENTS、README、CURRENT_STATUS、SPEC、ROADMAP、OPEN_PROBLEMS、RESEARCH_INDEX及既有改善Plan增量讀取。正式修改僅CENTRAL/ROADMAP.md；必要時極小修正CURRENT_STATUS／OPEN_PROBLEMS指標避免矛盾。不碰策略/模型/舊報告/FREEZE/002；沒有新研究、資料抓取或回測。使用同一新任務 RESULTS/c1-roadmap-full-scope-20261016/TASK.md 記進度與驗收，不另建冗長治理或多份Plan。查編號、內鏈、進度與已完成研究引用一次後Push main，回報SHA與CI；完成後**不得自行啟動下一研究Job**。

GitHub發布不等於原Codex已受理。等待使用者在原Codex對話直接 Do job；不走Slack。
