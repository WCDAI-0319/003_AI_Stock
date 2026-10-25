# 最早70%歷史前綴：A與匹配父項

事前固定的 **2017-01-03至2023-04-20**、1,535個交易日上，A的扣成本期末倍數與CAGR較高，最大回撤深度也略低。這是從兩個已保存、已曝光的歷史帳戶NAV導出的局部穩健性證據，不是真正未見／新樣本外，也不自動採納A、修改Champion或開下一輪。

| 指標 | 候選A | 匹配父項 | A減父項 |
|---|---:|---:|---:|
| 扣成本資產倍數 | 49.671293969 | 48.574640104 | +1.096653865 |
| 扣成本累積報酬 | 4867.129397% | 4757.464010% | +109.665387百分點 |
| CAGR | 86.030153% | 85.371198% | +0.658956百分點 |
| 最大回撤深度（正數） | 53.077946% | 53.333453% | -0.255507百分點 |
| 期末經濟NAV／新台幣 | 49,671,293.969152 | 48,574,640.103999 | +1,096,653.865153 |

MDD只呈現取捨，沒有套用「不得惡化」採納門檻。差值均A減父項；MDD深度的負差表示回撤較淺。完整原始比例／signed MDD見[COMPARISON.json](COMPARISON.json)，以上百分比僅呈現格式轉換。沒有計算新的0050帳戶或用局部區間宣稱專案9/9或整體目標達標。

## 同單事前凍結

本次task `c2-prefix70-paired-20261026`，native turn `01a17550-b36d-7f10-9b03-193f35c94cd1`，原C2唯一Writer。accepted INPUT blob `14ff253783291ba6ffd2d69f56445fcff5b09382`，固定發布85a467e；真受理1353afb已先正常push／讀回，沒有沿用47或50回執。

原歷史共同交易日2017-01-03至2025-12-31共N=2,194日；兩帳戶完整date軸逐行相同，且完全等於原historical_panel日期，嚴格遞增、無2026。不是把有缺失的軸取交集來刪日。依固定規則n=(70×2194)//100=1,535，兩端含入，d1=2017-01-03、dn=2023-04-20。沒有依績效選年、改百分比或移動切點。

[FREEZE.json](FREEZE.json)於2026-10-25T23:09:38.168017+00:00持久保存；TASK同步保存凍結紀錄，早於前綴NAV／報酬比較。階段一只解析日期及身分／來源；兩個source receipt的全期間資料為既有曝光，沒有讀前綴績效選切點。COMMON_TRADING_DATES保存可復核完整序列；原日曆具備前綴末日之後至少兩個交割支援日期。精確日期、hash與來源均在本單交付物，不改INPUT。

## 精確身分、來源與初始化

| 身分 | account ID | 保存receipt SHA-256 |
|---|---|---|
| A：known_weak_buy_veto／drift_deadband_F0／OHLC | `a6a751acb76aa81e048802d0` | `f577e73ac938746edb01b10436f8eec4f7ff1ba275b28db25066d361cc7a84a4` |
| 父項：core_membership_drift+deadband／F0／OHLC | `5e605028fedda8858d743c5e` | `85f5b99d8f6dfd12b773ab7e2ae9efa808be3734c15f08e032113820817e13c3` |

父項直接由A fingerprint.parent_id／parent_receipt_sha256解析，非猜測、非native F0或OLHC替代。固定研究來源332ebe985b527800a156263fb1e5b274c1b7d183；A原工作目錄為RESULTS/c2-select-freshness-quality-20261022/ledgers/，父項為RESULTS/c1-autonomous-roadmap-20261021/ledgers/。本單沒有覆寫原帳戶或將六個舊帳戶稱作六個獨立機制。

雙方同historical_panel、raw targets及calendar hash，使用同一保存core drift context、recipe、初始本金NT$1,000,000、preopen買力、OHLC、15張含整零票上限與原deadband stable_gate0.05。原engine以SettlementBook(1,000,000)、零持股及相同開始日初始化，沒有於區間尾重設或清倉。兩條NAV第一日皆為1,000,000。原資料manifest／日曆、規則producer／引擎／performance版本hash見[SOURCES.json](SOURCES.json)；財務first vintage仍UNKNOWN。

實際每邊35bps（0.0035）、來回70bps，不另疊稅。保存fingerprint內繼承的catalog settings.bps=10是原結構欄位，實際case.bps=35及原producer simulate傳入0.0035決定本次已保存帳戶成本，沒有改算法或誤用10bps。A只增加原已知WEAK正BUY資格閘門，父項保留原規則；本單不重建或修改任何一方。

## 復用方式與本次新導出

查本repo保存receipt身分，相關為A、匹配父項與一個不同的首次建倉消融帳戶，沒有這一對精確日期／身分的既存exact-prefix回執。全期間績效不能當前綴結果，因此本次以原兩個保存連續帳戶的前1,535個daily_account NAV導出新指標。`exact_prefix_receipt_reused=false`，`saved_wallets_reused=2`；不是冒稱既存精確前綴結果。

原engine_activation逐日記錄當日經濟NAV，在迴圈後才彙總全期間指標，沒有期末強制清倉改寫前列NAV。沿原已驗證的先前已知決策／因果路徑，截取從共同初始化開始的保存NAV前綴，保留截至切點的持倉及應收應付經濟價值。呼叫**原封不動**的engine_cash.performance(dates, nav, 1000000, initial_date=d1)，原函式包含初始本金的drawdown及365.25／實際日曆天數CAGR；本段elapsed_calendar_days=2,298。沒有新引擎回播／前綴端清倉／獨立重設本金／重估成本。

兩個最小harness [freeze_sources.py](freeze_sources.py)、[derive_prefix.py](derive_prefix.py)只留在本新結果目錄。CODE、MODEL、原策略／帳務算法、既有tests及前案原文完全未改。PREFIX_NAV與COMPARISON保存必要可重現數列及指標；phase1／2命令各一次，exit0，沒有對新策略／帳戶計算或重複分析。

## 計數、時間與實際核驗

- 本單1個研究分析輪、0新增歷史帳戶、0新增forward／2026；兩個原保存帳戶復用，只新導出兩組前綴指標。沒有因2帳戶上限而重跑舊帳戶。
- 實質工作開始2026-10-25T23:08:08.443382+00:00；必要核驗結束2026-10-25T23:14:26.102358+00:00；兩階段與必要核驗共377.659秒，低於3,600秒上限。純文件提交／停止不再做計算。精確命令與exit見[RUN_RECEIPT](RUN_RECEIPT.json)。
- 本次來源receipt／daily CSV／共同manifest／panel及calendar身分、嚴格日期／缺日、凍結先後與指標函式hash已核。原雙方保存核帳PASS與同daily hash相配後復用，沒有重新核帳；這不是新帳戶獨立核帳PASS。
- 三項受影響toy檢查PASS：包含兩端的prefix長度及忽略後段無效值、原函式multiple／MDD／CAGR、錯誤切點拒絕。LOCAL_CHECKS與VERIFICATION列證據。沒有跑整套tests／package，不能搬前單266 tests當本次全測。
- 依本單INPUT禁止開CI，成果及停止提交使用skip ci，不開或重試Actions；沒有本次source CI PASS。原CI39946714777帳務未啟動／0steps／未PASS原樣保留，未作本單即時雲端查詢。上層收件／核收UNKNOWN。

## 證據限制與停止

本段為已曝光歷史的固定70%穩健性，與原全期間重疊，不是獨立新市場樣本，更非未見holdout。沒有做2026診斷或依2026挑規則。財務來源仍PIT_PROXY_RESEARCH_ONLY；真正首次公告timestamp／vintage／修訂史UNKNOWN；不能以價格閘門或本次正證解除。

原公司行動採研究報酬單位、ordinary OHLC代替零股成交、缺價carry、preopen／T+2／客戶日淨額結算與券商買力均保留研究抽象。本次CAGR／MDD依保存經濟NAV，不證明實際券商成交、容量或銀行10點買力；沒有補raw、猜價、倒填可得性或變更執行法。前綴無獨立engine rerun，未測其他前綴／成本／路徑／背景，也不外推實盤。

固定一組比較與必要證據已完成，研究計算停止。正證為A在這一前綴比自己的父項收益較高且回撤略淺，總管依既有目標裁定採否；本單不因MDD、局部正證自動升Champion／LIVE或啟動第二輪。前案47／50、原2輪6帳戶、原接受／停止歷史及CI欠項不改。只向原Agent／ClawCommander交必要結論、限制與來源，不轉交外層受拒原文、完整回執、raw、私聊或憑證。

成果source [95fa3cd](https://github.com/WCDAI-0319/003_AI_Stock/commit/95fa3cd7658830a79ff48ab9853fc99b66d9d15e)已正常push且本單全部交付物／STATE完整讀回一致。本單COMPLETE、writer_status=STOPPED、writer_stopped=true、completion_sha=95fa3cd7658830a79ff48ab9853fc99b66d9d15e；停止時間2026-10-26T07:16:01.717790+08:00。原生回合實際結束由宿主處理，不把目前inProgress冒稱已completed。上層正式採否／驗收仍UNKNOWN，沒有自身CI PASS或續作授權。
