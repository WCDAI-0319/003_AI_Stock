# CODEX_INPUT — C1 FORWARD.1 → RISK → CAPITAL → SELECT 一次連續研究

task_id: c1-forward-risk-capital-select-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: 49290dd15c134e7b7b19c6d9ada70593ce199aa5
executor: 原 C_AIStock_1 Codex，唯一正式 Writer
authorization: 使用者明確指示「那就先跑到select完」，同一輪一次授權
delivery: GitHub固定入口；不透過Slack；原Codex對話直接 Do job

## 本輪目標與完成邊界
一次完成 ROADMAP 的 **C1-FORWARD.1、C1-RISK.1～.5、C1-CAPITAL.1～.5、C1-SELECT.1～.5**，共16個階段。各階段有正面或負面研究結論與證據即視為完成；無增益不代表卡關，不逐階段詢問GO。每階段於唯一 TASK checkpoint，持續執行至 SELECT.5 交付並完成 exact-SHA CI。**不執行 INTEGRATE.1～.5、FORWARD.2～.5、LIVE、C2/C3；不自動更換Champion/FREEZE、不開實盤。**

研究目標：在2017–2025研究集合先要求每年策略嚴格勝0050，再最大化同一連續帳戶最終倍數／CAGR；如無新候選勝過既有基準，保留舊基準與全部負例。MDD、集中度只報告、不作選優門檻或排序，不能因風險Job名稱偷加MDD懲罰。原P3固定preopen 464.457499×／settled 227.247265×各9/9，P4條件式前綴360.035240×／160.518169×各9/9，但存在事後候選族偏誤；原Champion 287.248952×／129.580633×及FREEZE不變。不得把已看過的2026截至10/12當新OOS或用其選參數。

## 執行規則：一次授權、最少重算
先依AGENTS、CURRENT_STATUS、SPEC、ROADMAP、RESEARCH_INDEX、P1～P4及舊RISK證據 incremental read；以003原生程式、PIT資料、manifest、Controller／Planner／SettlementBook／既有帳戶為唯一基準；002與Initial_Files唯讀，不取代003。精確設定及特徵/帳戶結果按身分直接復用，禁止重跑P1～P4、原696格或複製巨量資料。所有新假說與有限研究集合須在看新結果前先於唯一TASK/DECLARATION寫明；先單變量，再有實證理由的少量必要組合，禁止結果不好無限細化、年份/股票白名單或事後拼接年度冠軍。

本金NT$1m，2017–2025同一連續帳戶、同0050/PIT/成本與OHLC路徑；主成本每邊10bps、選定後另5/25bps及已有路徑敏感度；preopen/settled兩政策分開，不能重複花已預留買力或預支未成交賣款。每個交易日盤前只用已知資訊一次決定標的、價格、股數、配置；含ETF、未成交及整零股實際委託≤15票，不是持股數限制。2026已曝光，只在歷史選擇/規則凍結後做診斷，不按結果重新搜尋；新前瞻資料不存在時不阻塞歷史研究。

## 順序與每段驗收
**A FORWARD.1**：沿用P4 PROSPECTIVE，核對P3/P4策略及資料hash、已曝光邊界、凍結身份；後續新候選分別保存研究選擇與未見驗證邊界，不提前讀新前瞻資料。只做身份固定，不要求FORWARD.2～.5。

**B RISK.1～.5**：在P3/P4共同基準上依次測市場/組合/個股風險、已知回吐、退出與未成交、單股/前三集中、配對恢復/再進場。原G、staged、P2弱股退出、局部風控已測者直接引用；每個新退出假說同時定義恢復條件，不等最後才補。分析成本、漏掉強勢期、錯失反彈、實際曝險與成交，MDD只揭露。

**C CAPITAL.1～.5**：分解經濟現金/已交割/應收應付/已預留與未預留買力；研究15票退出優先/大額缺口/拆票、賣單未觸/殘留/事件、可用資金停泊ETF、平滑換手與強弱股輪動的執行。P1 ranked_cash與舊限價/停泊設定只引用。RISK決定目標與風險退出，CAPITAL決定同一目標的買力、票位與成交；不可重複計算或將已預留款再花一次。

**D SELECT.1～.5**：PIT營收/財報freshness與中性fallback、核心和中長期相對強度、評分/替換/保留與權重、風格/袖套切換及恢復；僅測與P2/P3已完成240日袖套/動態配置不同的因果增量。先分離選股目標效果與CAPITAL成交效果，前綴選擇揭露候選族回看偏誤。SELECT.5完成完整年度、滾動/成本/集中與2026已曝光診斷，沒有改善則保留原候選。

**交互分析（不提前執行INTEGRATE）**：在各Job單獨研究時記錄RISK×CAPITAL、RISK×SELECT、CAPITAL×SELECT的訊號／帳務衝突與可能交互作用，必要時用已算資料或最少對照隔離混淆；不把各Job最佳設定直接拼成新Champion，不展開三路組合大網格。供下一輪INTEGRATE使用。

## 連續執行／卡關／交付
每個階段在同一 RESULTS/c1-forward-risk-capital-select-20261016/TASK.md 保存完成標準、checkpoint、實際新差異、已算與未算、下階段接續位置；可在原授權內修一般bug、使用已授權資料與必要檢查，不因無增益/正常回合結束/已知資料缺口停止。真正需要改目標、受限權限、券商操作、破壞原FREEZE或無法在既有規則內消除的阻塞才停止並回報精確原因。不得無界自動重試或因不明回執重派工。

預設原Codex單一Writer及共用計算者。只有在獨立唯讀分析能節省總成本、無重複讀大量帳戶、互不修改檔案時，才允許最多2個輔助Agent；Coordinator負責去重、整合與唯一正式提交。模型依AI_RUNTIME_LEVELS，研究/程式SOL_HIGH起，必要時有理由升SOL_XHIGH；Astra/Max/Pro需使用者另批。

每個Job保存新結果、失敗候選、可重現規則與逐日訂單/成交/持倉/現金/NAV/成本、逐年0050差、CAGR/倍數、MDD（僅報告）、集中度、前綴偏誤、敏感度。僅新結果進新MODEL/RESULTS版本，不覆寫舊報告或FREEZE。完成後增量更新ROADMAP/CURRENT_STATUS/OPEN_PROBLEMS/RESEARCH_INDEX和同一TASK，必要的受影響測試、帳戶驗證、package與exact-SHA CI PASS後Push main。對外精簡回報RISK/CAPITAL/SELECT各最佳與失敗、相對P3/P4變化、2026診斷、SHA/CI、INTEGRATE待辦；**停止於SELECT.5，不自動發布下一張研究任務**。

GitHub文件發布不等於Codex已受理或啟動；不送Slack，待使用者在原 C_AIStock_1 Codex 對話直接 Do job。
