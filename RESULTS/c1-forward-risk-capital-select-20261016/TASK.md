# FORWARD.1 → RISK → CAPITAL → SELECT

task_id: c1-forward-risk-capital-select-20261016
status: COMPLETE

2026-10-16原對話Do job受理；原C_AIStock_1唯一Writer／共用計算者，main e721d2e，INPUT blob23d52ab699a135793516947a35c4677dbd75d374。一次授權16階段，停於SELECT.5；不執行INTEGRATE、FORWARD.2～.5、LIVE、C2/C3，不改Champion／FREEZE、002或舊結果，不送Slack。

## Routing、Skills與範圍

研究／程式SOL_HIGH，實際宿主模型／effort無觀測證據記未知；無Astra/Max/Pro或新Jev需求。Skills：research、optimize、performance、validation、execution-planner。只用003原生輸入／帳務，新增版本與RESULTS在本repo，cache/logs在DATA/local。原P1～P4、0050及精確特徵按身份引用，不重跑舊搜尋／696格。

一位獨立唯讀helper pit_freshness_review（請求gpt-6.1-sol/high，實際宿主未另觀測）只審003少量PIT來源，未載陣列／帳戶、未改檔、未跑回測；主Writer獨占全部新程式與計算。其餘並行不必要。

## 有限研究與驗收

共同比較2017–2025、同1m連續帳戶、P3兩政策固定基準、10bps OHLC、實際含ETF／整零／未成交≤15票。目標先九年嚴格勝0050再最大倍數；MDD／集中只報告。各Job獨立加在P3，不跨Job整合。先存DECLARATION，再算有限單變量；RISK.5僅按既定歷史分數從RISK.2選一個新規則，測配對漸進恢復，不擴張。

每Job保留最高新候選與P3/P4參考／負例。全部三Job歷史選擇先凍結，才做5/25bps／OLHC及2026已曝光診斷；同一連續帳戶前綴測試明示核心／族回看偏誤與2017–2019冷啟動。輸出所有新主案例完整逐日單／成／持倉／現金／NAV／成本，成本敏感度compact；選定與否定結論分開。

## 階段checkpoint

| 階段 | 狀態 | 證據／接續 |
|---|---|---|
| FORWARD.1 | COMPLETE | 核P3/P4、原manifest及PROSPECTIVE hash、已曝光10/12邊界；不讀新前瞻 |
| RISK.1～.5 | COMPLETE | 市場、個股、投組回吐、集中及配對恢復；所有退出當下即定義再進場 |
| CAPITAL.1～.5 | COMPLETE | 資金拆解、15票quota、跨日退出、未預留ETF停泊、相對強弱買力順位 |
| SELECT.1～.5 | COMPLETE | PIT可識別性、長袖套新進確認／名單穩定、快狀態橋接、前綴與成本／診斷 |

helper核實：目前註冊風險feature cache沒有issuer營收age／YoY／available_at，fixed targets不能倒推財務vintage；不假造freshness門檻回測。SELECT.1將保存來源查核與可識別性負結論，繼續其餘價格／量新差異，不以補raw卡住。

下一步：保存FORWARD身份與有限DECLARATION、實作新版本／合成時序資金測試，再逐階段計算並checkpoint。一般bug自行修；無增益繼續，不要求逐段GO。

FORWARD.1完成：FORWARD_IDENTITY.json綁定原manifest／Champion／P3／P4／PROSPECTIVE，17計算來源驗證PASS，未讀新前瞻；DECLARATION已保存，尚無新模擬。

CAPITAL.1唯讀拆解完成：BASELINE_CASH.csv。P3盤前經濟現金21.25%但未預留買力3.78%；結算經濟現金34.74%但未預留3.11%，大部不是可重複配置的閒置。SELECT.1來源負結論存PIT_AUDIT.md，未要求新raw或改PIT。

RISK歷史單變量／規定恢復對照已完成；結果保存在DATA/local/outputs/c1-forward-risk-capital-select-20261016/HISTORICAL.json，未讀新2026。接續下一Job；沒有跨Job整合。

CAPITAL歷史單變量／規定恢復對照已完成；結果保存在DATA/local/outputs/c1-forward-risk-capital-select-20261016/HISTORICAL.json，未讀新2026。接續下一Job；沒有跨Job整合。

checkpoint: FORWARD.1 COMPLETE；evidence=FORWARD_IDENTITY.json；cases=。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: RISK.1 COMPLETE；evidence=HISTORICAL.json；cases=88092c84804d059efaf234e8,6d51eae3a839c4d9afebd118,e0276d1be3ff6c60535f0f39,8dd6c699dbc76f50f4a74902。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: RISK.2 COMPLETE；evidence=HISTORICAL.json；cases=494fda2a004341a23905e205,778f131c7a6d90ae0369ee28,59d80c6def37f220675b78bf,8997ea04a55c120ca452bb41。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: RISK.3 COMPLETE；evidence=HISTORICAL.json；cases=b762aec4c6f25cc5aca596f1,4b27a697c822f7c5acbcc2f5,c02d64cd2a9a7d9c2d5a07be,a0479ba53fcfa9d11b8fd0b7。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: RISK.4 COMPLETE；evidence=HISTORICAL.json；cases=76a7158f855a47fd15e1a9ac,06368dade8f83140af8d5077,2326d1cacc0828b1eafec721,ed3e3fc2202a6d67aaefa535。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: RISK.5 COMPLETE；evidence=HISTORICAL.json；cases=04185d16c870a0008f79b42d,d5f5dae24c45ff4ce3b6533d。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: CAPITAL.1 COMPLETE；evidence=BASELINE_CASH.csv；cases=。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: CAPITAL.2 COMPLETE；evidence=HISTORICAL.json；cases=811d52c976c66c82f6f79abc,b0f6fc4907d12fceb7bd54b4,b1f257af278dfb24a8de388c,2ed088a7d44d8af728fa04d8。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: CAPITAL.3 COMPLETE；evidence=HISTORICAL.json；cases=a3de744b58d5e82502b98e59,281f5395afef9c0e3cb5ac47,5864a3abbfa2192e2152df92,7aa07b918e4510c4cecce38d。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: CAPITAL.4 COMPLETE；evidence=HISTORICAL.json；cases=2fac60a3993255204dff88ce,a59635e601fe8b0913e8cfb4,11037f384e9b26b47db7dc3b,e4af77d4f05398956506bcce。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: CAPITAL.5 COMPLETE；evidence=HISTORICAL.json；cases=18319d3a1213e03840f0dd3c,3db3f7293cc65db96569e863。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: SELECT.1 COMPLETE；evidence=PIT_AUDIT.md；cases=。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

SELECT歷史單變量／規定恢復對照已完成；結果保存在DATA/local/outputs/c1-forward-risk-capital-select-20261016/HISTORICAL.json，未讀新2026。接續下一Job；沒有跨Job整合。

checkpoint: SELECT.2 COMPLETE；evidence=HISTORICAL.json；cases=a8f32c3d8514bc9414eea65c,2618011afe38e1fa2eb37df2,b9a5d9bcda7fa2d9583455a3,113c9fdbb3e84709c0f186e1。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: SELECT.3 COMPLETE；evidence=HISTORICAL.json；cases=533e31313a7ab667412856e0,3fbf51ed04f15c20fdd128c2,cf6f7fe06724e51dd7c0e47c,e364662d4c53806f373ea11c。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

checkpoint: SELECT.4 COMPLETE；evidence=HISTORICAL.json；cases=f7c97a5fed1d9f535d0c2ca3,b5ffa9aa502f48a8e5744b4f,50511ef7fe2cd7b5dab7e06a,74b6b1c65df83f1197641094。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

全部三Job44個歷史主案例完成且選擇固定，HISTORICAL_FREEZE SHA256 32622899457574bc76aba72a4c9e8b41144f5d420b46e1d362e97f87a607e2d2，新增模擬尚未讀2026；後續只做固定案例敏感度／前綴／2026診斷，不改參數。

前綴驗證一般bug：ScheduledPlanner的self.plan資料遮住plan方法，純合成重現定位；44歷史與11已完成驗證不受影響、不重算。修正以CODE/continue_frcs_validation.py新adapter版本處理，僅新CAPITAL rolling receipt加補充sourcehash；原計算碼bytes／參數／選擇與凍結維持。新增callable回歸PASS，沿原授權繼續剩餘驗證，尚未讀新2026。

checkpoint: SELECT.5 COMPLETE；evidence=VALIDATION.json；cases=。負例／新差異詳STAGE_CHECKPOINTS.json，沿原授權接續。

## 全部交付／DELIVERY_PENDING_CI

- 16階段checkpoint全部COMPLETE；44主案例、18敏感度、6前綴、6已曝光2026，共74新wallet、56完整／18compact、150,308日列。INTEGRATE及其他未授權部分未執行。
- RISK最高新492.827168／243.049974倍各9/9；CAPITAL盤前480.836293倍有增益，settled及SELECT保留P3。MDD／集中只報告。2026新RISK+64.3563%／+6.0115%較P3差，未據此重搜；真未見觀察0。
- 修正CAPITAL排程adapter命名bug，44＋11已完成case按hash復用；新兩個CAPITAL滾動綁補充source。另對齊0050既有metrics_2026的186日，排除舊存檔錨點，未改任何策略wallet；第一次全測試由此現金平均口徑核對失敗，報告參考修正後95項全PASS。
- 95項單元／合成／receipt測試PASS（含74帳戶來源、時序、15票、預留、交割、費用、NAV、股票歸因、前綴與凍結選擇）；package原726來源／17計算檔／4profiles等PASS，originals_checked=False。CLI兩例REUSE，未重算。
- REPORT／新MODEL、全年／KPI／資金／未成／貢獻／反彈代價、有限負例與交互待辦已存。Roadmap精確標記16階段完成，FORWARD.2～.5／INTEGRATE／LIVE／C2/C3不動；原Champion／FREEZE／SPEC／舊報告／002不變。
- 僅剩Push main及exact-SHA CI；不另派工或開下階段。

## COMPLETE／發布回執

- 正式成果已Push003 main：`6941b60bd6670c9980a5ee9bd9c7e6edd1419cdb`，exact-SHA GitHub CI success／PASS：[run38870305564](https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38870305564)。本地95項測試、74新帳戶與package PASS，受影響DOC／scope檢查PASS。
- 後續僅本TASK與中央完工回執提交，無策略碼／MODEL／帳戶變動；最終HEAD CI於正式回合結束前另核實。
- FORWARD.1、RISK.1～.5、CAPITAL.1～.5、SELECT.1～.5全部完成，正負結論、PIT與泛化限制均交付。完成止於SELECT.5，原Champion／FREEZE不改；INTEGRATE、FORWARD.2～.5、LIVE、C2/C3未執行，未發布下一任務。
- 無待執行研究；原Writer本回合回報實際數字／SHA／CI，不走Slack，不重派工。
