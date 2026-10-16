# c1-integrate-preopen-jev-20261016

狀態：COMPLETE；2026-10-16 原 C_AIStock_1／同一 Writer 接受本對話 Do。INPUT blob bc4f9b813ead327042ef9855cab902e5a97c7053；base 657359750d1187cc6f1c61bd9f93c5b6c7dd77e2。

目的：完成 INTEGRATE.1～.5，僅 preopen；有限消融／RISK×CAPITAL整合與 Jev 按需自動選路最小修補。選優為2017–2025逐年嚴格勝0050數，次為連續帳戶倍數；MDD、集中只報。1m／10bps／OHLC／實際15票共同口徑。2026截至10/12已曝光，歷史凍結後才診斷。

唯一修改／帳務計算者：原 C_AIStock_1；本輪不用 helper：介面與消融共享上下文，有限改動由同一人處理預期較省轉述；不另派工。請求 gpt-6.1-sol/high，實際宿主 model/effort/token UNKNOWN（無宿主回執）；helper=0/token=0。Jev 建議不證明宿主已切換。
Skills：research、optimize、performance、validation、execution-planner；typesafe-ai（現有入口修補）、合成回歸先失敗後修復。

讀：003既有精確來源／cache／receipt；原raw與002遞迴唯讀。寫：新 CODE/c1_integrate_20261016、MODEL同版本、RESULTS本任務、tools/dispatch.py及必要測試／報告工具、既有導航文件。Runtime只DATA/local。舊FREEZE/策略/帳戶/報告不可修改；不啟動LIVE、FORWARD.2～.5、C2/C3、Champion推廣或下一Job。

## 同一任務計畫與checkpoint

- INTEGRATE.1 COMPLETE：核精確基準與來源，宣告有限消融／交叉矩陣。
- INTEGRATE.2 COMPLETE：隔離 quota票位與parking、risk退出與恢復；既有相同case復用。
- INTEGRATE.3 COMPLETE：最小risk×capital，同帳戶／一次batch；SELECT無證據不擴網格。
- INTEGRATE.4 COMPLETE：歷史選優凍結，再成本／路徑／條件式前綴／2026診斷。
- INTEGRATE.5 COMPLETE：可重現程式／MODEL／全KPI和帳戶，來源／PIT／帳務／合成／package／exact-SHA CI，push main。
- Jev COMPLETE：先合成現況反例，最小入口修補；最終入口一次真API，15秒，無重試，失敗fallback；不重寫credential loader、不輸出key。

進度：已確認remote只有INPUT／STATE更新並ff-only至1179ea7。下一步讀FRCS源碼與精確receipt，不重跑44舊案例。

Checkpoint接續：JEV_BEFORE確認缺口；6項新增auto-routing與14項原dispatch測試PASS，無live呼叫，復用不重測。研究合成測試已RED（新模組未建立）；有限7新主案例已宣告DECLARATION，原4基準復用。所有新消融／組合先歷史；latched僅負控制、不列候選。無背景Python／重複執行者。

INTEGRATE.1 COMPLETE：4精確基準、7新case與消融順序宣告。新planner／latched合成4測試PASS；不改FRCS/P3原碼。準備執行新歷史，2026尚未載入。

第一parking_off已算完完整帳戶463.378352×；寫receipt時scorer命名錯誤。只修後處理名稱，從已存metrics/annual補receipt原身份，不重跑；RECOVERY與原源碼bytes已存。策略、帳務、2026範圍未改。接續其餘6case。

歷史 parking_off：463.378352167×／9/9；receipt de013f437603c215ac13900b。

歷史 expanded_original：464.352535531×／9/9；receipt ae1716adc964f8eafeda4d3f。

歷史 quota6_original：464.701325102×／9/9；receipt ff54c5aa972d4ae657545111。

歷史 quota6_off：480.836293334×／9/9；receipt 9d83a5dffb8937c65e94732b。

歷史 risk_latched：2.599806879×／4/9；receipt dd7728d46fa486eeb8e1fcfe。

歷史 risk_quota6：504.371052084×／9/9；receipt cacf41a49a6ef6d17a5db068。

歷史 risk_quota6_original：514.436168209×／9/9；receipt 69d4b9ceea6fd10d79354ed4。

INTEGRATE.2 COMPLETE：7新歷史與4引用；parking_off463.378352、expanded_original464.352536、quota6_original464.701325、quota6_off480.836293（與舊quota數值相同）、latched2.599807/4勝。同目標有限消融不把增益相加。
INTEGRATE.3 COMPLETE：risk_quota6 504.371052；risk_quota6_original 514.436168，均9/9。SELECT兩交叉未測理由見DECLARATION。最佳為probe＋quota6＋原8意圖parking gate；沒有改成本或資料。
INTEGRATE.4 RUNNING：歷史FREEZE已保存至RESULTS，forward_loaded=false。僅以下預宣告成本／路徑／連續前綴／兩組2026；2026不反選。
Jev COMPLETE：正常入口無--jev自動呼叫一次，SUCCESS／jev-1.13.0；SOL_HIGH confidence.78，459input/36output，672ms。既有local_file loader，無重試；實際host model/effort UNKNOWN。6新auto測試與14舊dispatch已PASS，未重寫credential。

INTEGRATE.4 COMPLETE：最佳514.436168×／CAGR100.2429%／9勝；5bps625.792246×、25bps245.006982×、OLHC512.180426×均9勝；一個連續prefix476.510476×／9勝。2026兩個已凍結交互+66.7232%／+64.5827%，仍輸P3／0050，不改winner。13新wallet／24,506日列已發布，4原歷史按receipt引用。
獨立帳戶／PIT／來源／票數／NAV／費用／未交割檢查PASS；quota6_off與原quota6之daily/orders/fills/holdings逐值相同。首次後處理scorer修復AST比對（忽略換行）證明無策略差異，原完成帳戶已復用，無重跑。共同carry限制量化：2023-05-25單日92.16%NAV，>20%2日；列報告，不暗改估值或啟動raw/LIVE。
INTEGRATE.5 RUNNING：MODEL、REPORT、各KPI／集中／cash／反彈／負例／未見身份及導航已存；可攜入口讀published winner確認REUSE_PUBLISHED／0simulation。準備全受影響測試、package、差異／secret檢查、兩次push與exact-SHA CI；原Champion/FREEZE保持。

本地驗證：106項合成／發布receipt測試PASS（19.97s）；package PASS，726搬入來源／17計算碼／4凍結profiles不變，originals_checked=false。後續擴read-only skip邊界反例（Read accounting changes／中英文status）先RED後最小修補，6項auto測試再PASS；未重算研究、沒有第二次API。研究／資料hash不受routing文字修補影響。VERIFIED與五階段checkpoint已存。
目前所有研究／程式／文件交付已完成，唯一剩餘是main提交push與exact-SHA CI、收尾回執；CI尚未宣稱PASS。

發布檢查：新integrate_study原執行版本包含CRCRLF，Python與AST／hash測試PASS。為保留已凍結來源／wallet身份，不為換行重寫或重跑；此單檔只排除blank-at-eol檢查，其餘檔案正常diff --check，沒有永久更改Git設定。

## 最終回執

五階段及Jev全數COMPLETE。已push main成果 **08f07bfe8ac957545793ce40ebbca79a9cd061e5**；exact-SHA CI **38876783955 PASS**（https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38876783955），106測試及package在該SHA通過。13新wallet／10完整／3compact、24,506日列、4歷史基準按原receipt復用。2026只在本輪歷史選擇凍結後診斷；PIT／資金／票位／集中／NAV與原來源保持已核實。Jev一次live成功、495tokens（459／36）、SOL_HIGH建議；實際host與root token UNKNOWN，helper=0。

本收尾commit只記已驗證成果，不重跑研究或live；推送後再核收尾自己的exact-SHA CI與remote HEAD／乾淨工作目錄，最終訊息回報該收尾SHA與CI。此處儲存已知的成果CI，避免為記錄自己的SHA無限新增commit。原Champion/FREEZE不變，002與原raw未寫、無Slack／下一Job／LIVE／FORWARD.2～.5。
