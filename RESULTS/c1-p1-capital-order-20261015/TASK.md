# c1-p1-capital-order-20261015

## 目的與完成標準
沿用 C1 選股、輸入、2017–2025 研究期、1,000,000 本金、10 bps 主成本及 15 張實際委託上限；研究新的盤前配票／預留／退場排序。分開比較 preopen 與 settled，保留原 Champion。交付可重現新程式、有限搜尋與淘汰結果、完整選定帳戶、年度與 0050 比較、現金／未成交／集中度／成本／滾動診斷。2026 已曝光，只在歷史選擇固定後診斷。

## 執行與範圍
- 使用者本對話 Do job 是原執行者接續證據；不重新 dispatch。主 Agent 是唯一程式／帳戶計算及正式 Writer；無需新增 Agent。
- routing 要求 SOL_HIGH；必要帳務驗證採同一執行者深入核對。宿主實際模型／推理未由工具觀測，記 unknown，未申請 Astra／Max／Pro。
- Skills：research、optimize、performance、validation；合成測試先行、完成前核實證據。
- 接手 main ad839b28ebf4042ae19d0fb8d05f64019cc6cf65；INPUT blob 5b25d267dca20cf6d7ebf310efc25dad3770ff3d。
- 只新增 CODE/c1_p1_capital_20261015、tests/test_p1_capital.py、本 RESULTS 及必要 MODEL 候選與中央索引；runtime 只寫 DATA/local。Initial_Files、002、TW_Stock/DATA、原 frozen CODE／MODEL／RESULTS 全部只讀。
- 復用 DATA/SOURCE_MANIFEST、原 targets／panel／calendar、原兩基準完整帳戶、0050、696 格搜索結論與既有風控結論。共用輸入在同一程序載入一次；新差異不重跑舊網格。

## 有限計畫（先記錄、後計算）
1. 合成案例驗證：實際子票 <=15、有限確認買力、未成交賣款不能預支、價格刻度、無當日報價入口。
2. 各資金政策單變量：保留既有設定，分別試資金按誤差順位分配、截票後重分配、實際票數取代內部 intent 額度、單票價值排序、保留整張而延後不足一張尾數、持續退場 3 日才加強價格。只用盤前已知值；無年份條件。
3. 每政策只組合歷史倍數最高的兩個單變量（若不足兩個勝出則不組合）；不擴大搜尋。歷史總倍數為主選擇，滾動／年度／成本為穩健性診斷。允許原基準勝出。
4. 歷史選擇存檔後，對每政策最佳新機制作完整帳戶、5／25 bps 與 OLHC，以及按先前年度選擇的連續帳戶滾動檢查。2026 固定規則 fresh 1m 診斷，不用於選參數。
5. 保存全部結果、原檔雜湊、最小測試與 package 驗證，Push main，核實該 SHA CI。

## 進度與接續
- ADMITTED / IN_PROGRESS：已讀派工、Skills、基準及失分假說。舊 Planner 先截 intent 再按比例預留、再拆子票；本輪研究的是新配票／預留機制，不重試原參數。
- 下一步：新 Planner 合成測試，歷史小批次，保存各案例後續算。

### 歷史單變量階段完成
- 新計算 11 個單變量及 1 個必要組合；兩個原基準逐檔雜湊復用，settled/ticket_budget 因原已15 intents是恆等案例不計算。舊696格未重跑。
- preopen ranked_cash 378.862398×、MDD45.113965%，settled ranked_cash 164.316636×、MDD42.660776%；兩者按歷史倍數勝出。原基準287.248952×／129.580633×。現金只約減0.14百分點，不能宣稱解決主要閒置。
- HISTORICAL_SELECTION 已於讀取2026前存 DATA/local/outputs/c1-p1-capital-order-20261015。其 source identity 固定。本輪尚未讀取2026價格；後續只診斷。
- 合成測試57項PASS（7項新增）；首次 compact 匯出欄名寫錯 annual，修正為既有 annual_returns 後正式完成，未採用失敗匯出。
- 下一步：固定 ranked_cash 完整帳戶、成本／路徑／連續帳戶滾動、再2026診斷。不改原 Champion。

### 計算與驗證交付完成，待發布CI
- 歷史固定新候選ranked_cash：preopen378.862398×／CAGR93.5448%／MDD45.1140%；settled164.316636×／CAGR76.3723%／MDD42.6608%。未替換原Champion或修改FREEZE。
- 2024：preopen18.3896%、settled19.5490%，均輸0050；平均經濟現金僅減約0.14百分點、L1追蹤誤差略增，未達成這兩個子目標。負結果完整保留。
- 條件式滾動連續帳戶348.692455×／148.013616×；每年只用前年以前NAV選擇，新預先單變量集合與含後續組合的集合得到相同選擇，另存證明。因原核心全歷史選出，未宣稱整套真正OOS。
- 5／25bps：preopen473.788204×／156.735757×，settled196.079358×／87.005223×；OLHC378.196671×／163.310591×。
- 歷史選擇固定後的2026診斷：fresh1m、2026-01-02至10-12、186日；新preopen+90.6507%、settled+14.2114%。未依2026更改策略；非2017–2026延續帳戶。
- 新增獨立入口CODE/run_c1_p1.py、MODEL候選定義、必要tools匯出／追蹤診斷／只讀驗證程式，保護原入口。這些屬本TASK可重現交付，沒有擴建治理。
- RESULTS內24個新帳戶：6完整（歷史2、滾動2、2026 2）、18compact（搜尋12、敏感度6），24帳戶合計48,640列逐日觀察。原基準與0050引用舊封存。選定搜尋為補完整明細各重播一次；CLI另重播一次核對逐日NAV／cash完全一致。
- 最小行為／receipt測試61項PASS；verify_package --check-originals PASS：726封存身分、17原計算檔、4原設定、原22完整帳戶／2benchmark／6compact完整不變；新增24帳戶雜湊與資金／交割／NAV／歸因檢查PASS，無回測。
- 新增報告明列持股集中度、2026短期主要獲利股集中、歷史stale估值峰值92.68%／86.06%及券商交割時點未認證。沒有以補raw或新治理當完成條件。
- 下一步僅發布本次授權成果、核實main的SHA與CI；後續集中／回撤取捨留待另次指示。

### COMPLETE／發布回執
- 成果已Push main：`06b43de2e9b352834d93b5a1f773ad21071d48e5`。
- exact-SHA GitHub CI：PASS／success，run38676419401，[CI](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38676419401)。本機61項測試及package／24帳戶檢查均PASS。
- 後續本回執提交僅更新TASK／中央狀態，不修改計算、候選、研究帳戶或績效。其HEAD CI於對話最終回覆另核實，未以成果SHA冒稱未知HEAD。
- 無新增Writer／重新派工，002及資料來源只讀，原Champion／FREEZE未變。無待執行研究；後續建議已寫REPORT，不自動啟動。
