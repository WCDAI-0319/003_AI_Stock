# C1 P4 前綴泛化與可執行候選

task_id: c1-p4-walkforward-20261016
status: COMPLETE

2026-10-16 原對話使用者直接 Do job 已受理；原 C_AIStock_1、唯一 Writer，未另派工、未送 Slack。基底1990684，固定INPUT blob9c7ae2308a5209b4a3ccdfb671ffb1a72a14bdf3。請求routing SOL_HIGH；宿主實際模型／effort未提供可觀測證據，記未知。Skills：research、optimize、performance、validation；固定profile跳過Jev。無新增Agent。

## 完成標準與界線

- P3固定464.457499／227.247265倍、P2、既有滾動與0050全部引用，不重跑既有搜尋或696格；原Champion／FREEZE及原結果不改。
- 先唯讀歸因2024及已曝光2026，再預先宣告有限歷史前綴實驗；冷啟動與全歷史研究族的偏誤明列。
- 只新建P4程式／版本／帳戶，2017–2025同一1m連續帳戶、10bps、兩買力、盤前一次、實際≤15票；不預支未成交賣款。5/25bps在歷史選擇固定後驗證。
- MDD／集中度僅報告。2026至10/12僅診斷，不用它選參；新資料不足不作完成阻礙。
- 所有寫入在本checkout；runtime/cache/logs限DATA/local。不讀002，不動Initial_Files或TW_Stock/DATA。無新治理／第二Writer。
- 交付規則、逐年前綴／績效／資金成交／成本／診斷表、完整新帳戶、合成差異測試、帳戶核對、Push main及exact-SHA CI。

## 計畫與進度

1. 已核對正式INPUT／STATE、AGENTS、SPEC、現行狀態／索引及P3原報告；clean main由8031e93快轉1990684。
2. 接續：唯讀歸因原P2／P3完整帳戶，保存ATTRIBUTION與有限實驗DECLARATION，再寫前綴選擇器及合成因果測試。
3. 僅計算新連續帳戶；每個前綴訓練截止、選擇分數與冷啟動保存，歷史選擇鎖定後才做新增2026診斷及成本敏感度。
4. 匯出與驗證、報告可信度／失敗候選；提交003 main，核對精確SHA CI並結案。

## 階段一／二完成

唯讀歸因四張CSV已保存。2024固定P3 winner不在原滾動族，原族挑到high0.5/power0.75；新固定high0.75/power1.25。差異主要在族與配置；成交率約77.3%／68.2%近乎一致，不能把差異全歸咎未成交。2026固定P3長配置平均15.99%、43日啟用；兩買力現金21.78%／34.57%，P2為18.14%／29.47%，已曝光診斷不作選參。

四種前綴方法已按DECLARATION完成，共8新連續帳戶、6合成測試PASS。選定preopen stable360.035240倍9/9、settled expanding160.518169倍9/9。delayed與recent3仍各8/9，完整保留。新族包括已全歷史選出的P3 winner，這是研究條件式前綴驗證，不能說成2017起真實OOS或證明族可預先發明。

歷史FREEZE SHA256 c435dc878bdfaeae0783264dc7798c4bcf8c9c1e4d0fa7aaca2dbfef8dc4b7ce；已保存RESULTS，新增P4模擬尚未載入2026。2026選擇只讀截至2025年報酬。下一步固定此選擇／schedule做5/25bps及2026單年診斷，之後不換參數。

## 階段三／四完成；DELIVERY_PENDING_CI

- 成本固定schedule：preopen5/10/25bps431.410827／360.035240／166.509486倍；settled203.532182／160.518169／84.837171倍，全部9/9。未在不同成本重新選年規則。
- 歷史凍結後2026選擇均為P3固定規則，fresh1m至10/12：+70.0926%／+15.0904%，仍落後0050+76.7285%。新增wrapper的daily/orders/fills/holdings與P3原2026逐欄精確相等；不是獨立alpha證據，沒有為失分重選。
- 14新帳戶（10完整／4成本compact），26,700日列；原P1/P2/P3/0050均引用、未重跑舊搜尋。完整新帳戶及MODEL、REPORT、年表、前綴分數／選擇、歸因與PROSPECTIVE均存檔。
- 82項測試PASS、14帳戶獨立來源／前綴／買力／訂單／NAV／交割／股票歸因與年度複利PASS；package原726來源／17計算檔／4profiles／既有帳戶PASS，originals_checked=False，未碰002。
- 本輪補到9/9但族偏誤仍在，沒有找到證據足夠替換P3的更可信新alpha；P3歷史固定最優、原Champion／FREEZE全保持。正式manifest只有10/12，無後續綁定輸入；真正未見前瞻觀察0，已凍結策略／來源及接續比較方法，不新增raw門檻。
- 下一步：提交／Push003 main，核對exact-SHA CI；不另派工或送Slack。完成後保存SHA／CI回執，無待執行研究。

## COMPLETE／發布回執

- 研究成果已Push main：`0cb58145daaa2a552a7314453bf19fe447990943`，exact-SHA GitHub CI success／PASS：[run38851134129](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38851134129)。本地82項測試、14帳戶與package檢查PASS。
- 後續只提交本TASK／中央完工回執及成本敏感度比較口徑文字說明（含報告產生器文字），不改策略計算／FREEZE／帳戶；最終HEAD CI在正式回合結束前另核實。
- P4補上條件式前綴9/9，未宣稱真正OOS；2026仍未改善，P3固定歷史最優與原Champion保持。所有必要交付及資料／實盤限制已保存，無待執行研究，無需新增GO。
- 原正式對話直接受理並回報，未另派工、送Slack或新增治理。
