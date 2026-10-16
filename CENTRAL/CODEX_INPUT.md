# CODEX_INPUT — C1 買單未成交根因與機會成本診斷

task_id: c1-buy-fill-rootcause-20261016
status: PUBLISHED_NOT_ADMITTED
repo: WCDAI-0319/003_AI_Stock
branch: main
base_sha: eb8293b91c2600cb03f8367c354cd9accc9694be
executor: 原 C_AIStock_1 Codex；唯一Writer／唯一價格與帳務分析者
authorization: 使用者對「先做未成交根因及機會成本歸因，再決定條件式掛單」回覆 Go
delivery: 固定CENTRAL/CODEX_INPUT＋CODEX_JOB_STATE；原Codex對話Do job；不透過Slack

## 本輪界線
**只完成診斷階段，一次跑完並給下一階段可決策證據。** 研究五個固定Preopen candidate：P3、CAPITAL_quota6、RISK_probe、risk_quota6、risk_quota6_original；優先用已發布35bps單邊原始wallet/order/receipt，10bps僅做口徑驗證與敏感度參照。2017–2025為研究期，特別列2025；2026至10/12已曝光，**只診斷、不得按2026選參數**。不改任何選股／風險／資金／買賣價／成交引擎／Champion／FREEZE，不做正式新策略回測、不啟動LIVE或FORWARD、不新增年度特例。

## 一次執行的檢查
1. **增量讀與口徑稽核**：README→CURRENT_STATUS→ROADMAP→CODEX_INPUT/STATE→已發布P1/P3/INTEGRATE/35bps原REPORT與精確receipt。先復用舊帳戶及價格cache；不要重跑舊696/44/35bps 12 wallet。核定BUY ticket、parent intent、委託金額、實際成交金額、資金預留、board/odd venue、未排入意圖的去重口徑；UNFILLED不可直接等於未觸價。復核2026 35bps P3約42.64%、INTEGRATE原parking約42.52%買進委託名目金額未成交的既有發現。
2. **精確分類**：每筆未成交BUY與當日原始OHLC／時間代理／合法tick／前日參考價／漲跌停／有效委託時段／零股時段／盤前買力對照，分為(甲)限價未觸及，(乙)觸價但時段/零股條件不符，(丙)漲跌停或資料失效，(丁)觸價但資金/委託資格/路徑限制，(戊)其他/無法判定。引擎OHLC與OLHC為合成日內路徑，不冒稱真實委託簿；如無法精確證明真因，標示PROXY/UNKNOWN，提供上下界。按票數、parent、**名目金額**、日數與候選分組；拆開已預留未成交、未預留可用買力及未排入委託，避免重複計算。
3. **反事實觸價及機會成本**：保持原始盤前訊號/目標/委託日與原參考價，僅對原BUY intents測試限價係數0.99、1.00、1.005、1.01；先做「在既有當日價格路徑是否可觸價」的**shadow diagnostic**，不是直接補入原帳戶或聲稱實盤可成交。必須用更高限價重新算單筆買力預留與可買股數、tick、交易時段及15票約束；無法在固定原帳戶下重建者明列「僅價格可觸／資金未驗」而非假FILLED。使用當時可得的正確調整價格，計算所有原未成意圖在候選成交價後的5/10/20交易日報酬分布（正負、加權、有效樣本、缺價/停牌/公司行動），並對已成交意圖做匹配基準；避免存活者偏誤、反覆委託重複計收益。35bps單邊已含總交易摩擦，不重複加稅；報酬與機會成本須分清「毛報酬／單次交易摩擦／未考慮賣出時間」。
4. **交互歸因而非單點調價**：對每個candidate比較「訊號強度/動能、首次建倉vs加碼vs風險解除回補、資金預留、0050停泊、quota6配票、股票/零股時段 × 未觸價/後續報酬」矩陣。找出差異是否在所有候選共通，或只對某個candidate有效；2025落後0050約0.28pp、2026約20+pp的缺口只作**解釋性對照**，不可把未成交累計名目金額直接換成績效pp。任何需要完整帳戶重播才能量化的效果標明NOT_ESTIMATED。
5. **輸出最小結論**：一份REPORT＋必要compact CSV與可重現唯讀分析程式／來源hash；列五candidate的未成交原因佔比(票/金額)、不同價位可能新增觸價筆數/金額、後續5/10/20D正負收益、分場景交叉矩陣、主要偏誤/不確定性、建議進入下一階段的最多2–3個有因果根據的「candidate × entry情境 × 限價」假說。**本任務只診斷，不選winner、不修改執行策略**。若本機原始面板不可得，先交付既有訂單能核實的結果，明確標示缺資料及其最小來源，不編造未來報酬。

## 治理／驗收
預設單線Sol High，唯獨有可獨立審查且不重讀價格面板的明確價值才啟動最多1位唯讀helper；Jev依現有policy按需觸發，不能為展示額外呼叫。Codex唯一正式Writer；不修改舊MODEL/engine/RESULTS，003內新RESULTS/c1-buy-fill-rootcause-20261016/與最小CODE/tools，必要更新CURRENT_STATUS/ROADMAP/RESEARCH_INDEX/STATE。沿用既有資料hash與price panel，不複製整套帳戶；必要合成測試與exact-SHA CI。一次連續完成診斷與交付；結果出來後停止等待使用者決定是否授權第二階段完整策略回測。不透過Slack。GitHub發布不代表原Codex已啟動。
