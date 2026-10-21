# C1 資金利用率與有效曝險：研究決策 checkpoint

**保留原版，沒有選出新候選。** 18個保存帳戶的資金守恆核對已完成；兩個新歷史策略完整帳戶均降低現金、卻降低複利，故否決，不進交互、穩健性或新2026診斷。歷史最佳仍risk_quota6/X_local161.430735倍／8勝；原F0為144.210275倍，先前F0橋接149.656069倍保留原研究身份，均未同時達成2026高於0050目標。沒有改Champion、FREEZE或研究門檻。

## 現金是什麼：同時點守恆

本金1m、35bps單邊總摩擦、Preopen、原OHLC／整零股／T+2、每日≤15實際票。2017–2025為一個連續帳戶；2026為截至10/12的186觀察日fresh單年，已曝光診斷。無新行情或財務來源。

定義盤前經濟現金C0＝銀行＋應收−應付，確認買力K、當批BUY預留R、未成BUY預留Ru、已成實際本金加費用B、當日SELL扣費後款S。**收盤現金C1＝(C0−K)＋(K−R)＋Ru＋(R−Ru−B)＋S**。五項依序為未能投入的既有現金、未預留買力、未成交預留、成交價差節餘、當日新賣款。保存order狀態判未成，fills判實際款；逐日先核金額守恆，再共同除當批盤前NAV後取平均。

| period | days | cash_eod | cash_priornav | unavailable_carry_fraction | unreserved_fraction | unfilled_reservation_fraction | filled_price_saving_fraction | new_sale_net_fraction | target_cash |
|---|---|---|---|---|---|---|---|---|---|
| 2017-2025 | 2194 | 22.4120% | 22.5106% | -0.0000% | 5.3429% | 5.7882% | 0.0601% | 11.3194% | 7.9807% |
| 2025 | 243 | 19.7642% | 19.8495% | -0.0000% | 3.2507% | 5.1638% | 0.0469% | 11.3881% | 6.3352% |
| 2026 | 186 | 22.8913% | 23.0929% | -0.0000% | 2.6816% | 9.0520% | 0.0715% | 11.2879% | 4.9536% |

表中五分量可加成cash_priornav，**不能加成分母不同的cash_eod**。target_cash是原Controller目標預留，會與實際現金分量重疊，不能再加成第六項。原F0歷史有61個冷啟動無目標日；排除後平均收盤現金20.1931%、目標現金5.3491%、未預留買力約2.6358%，不把暖機期硬投資。原完整期間22.41%仍如實保留。

研究Preopen淨買力K在這些帳戶逐日等於C0（數值誤差除外），所以T+2沒有形成額外不可用分量；這只屬當前日帳可用買力假設，**不是券商預約單或上午10點交割的實盤認證**。當天新賣款在盤前尚未成交，不能預支；下一批可用不等於必須再等T+2或T+3。銀行、應收與應付的gross餘額不能各自當被鎖定資金相加。

2026最主要的同時點分量是當天新賣款約11.29%盤前NAV及未成交預留約9.05%，真正未預留約2.68%；不是22.9%全由主動留現或交割卡住。Ru只是預約時被分配而最後未成交的金額，收盤不再另凍結，隔日按原規則重新配置。R與合格需求、票位不足可以同時成立，不能相加。所有18帳戶金額守恆最大誤差低於1e-5元，來源及分母見[DIAGNOSIS](DIAGNOSIS.json)／[日表](capital_daily.csv.gz)／[交叉表](capital_cross.csv)。

## 哪一段限制投入

原F0的2026目標平均曝險95.05%，目標現金4.95%；合格原BUY目標誤差約32.07%NAV、原限價加費後需求31.86%，確認買力23.26%，逐日正資金缺口平均11.23%。同時未預留仍2.68%，原因是原排序、可提交／整零拆票、數量floor、門檻、parking與資金不足互相作用；不是單一靜態差額。原Planner平均未提交eligible intents約0.806，但這同時含BUY/SELL及取整／資金／排程結果，未取得個別原因時不能全部算15票壓制。2026沒有碰15票上限的日期；歷史有，詳日表。固定硬上限未碰到也不表示內部配票不重要。

歷史合格BUY本金誤差平均27.14%、門檻以下正誤差約2.12%；2026門檻以下約1.97%。這些是持倉與目標的差，並非可直接投資的空白現金，和五項現金分量不互斥。原代表F0歷史缺可選Planner/Controller/risk trace，本輪沒有重跑它；只把外生固定probe/cash Controller權重共用重建一次／期（此分支不依賴帳戶NAV，固定dummy NAV無作用），與所有15份可用保存target_exposure逐日匹配，再由保存持倉與盤前carry marks計算原需求。未重播帳戶／成交／資金；[重建核對](TARGET_RECONSTRUCTION.json)及共用context hash可追溯。0050只用其實際帳務分量，C1目標推導欄全部N/A。

## 市場、目標品質與新鮮度

市場與股票標籤只用決策前已完成觀測，UNKNOWN不當解除風險。UP_CONFIRMED為原UP連續兩次，UP_FIRST_OR_UNCONFIRMED為單次UP，不是事後谷底；target品質用原STRONG權重與原財務120日fresh判斷。下表cash_reference_daily_sum＝Σ(−盤前cash/NAV×0050當日gross報酬)，只量化該分類下的現金參考拖累／保護；**是每日貢獻算術和，不是期間投報、可執行反事實或可追回alpha**。

| period | market_phase | days | cash | target_cash | cash_reference_daily_sum |
|---|---|---|---|---|---|
| 2026 | DOWN | 10 | 32.1238% | 11.4281% | -8.5394% |
| 2026 | MIXED | 23 | 29.6172% | 9.7087% | -1.4794% |
| 2026 | UP_CONFIRMED | 146 | 20.9908% | 3.2938% | -14.0867% |
| 2026 | UP_FIRST_OR_UNCONFIRMED | 7 | 27.2433% | 14.6993% | -1.1062% |
| historical | DOWN | 539 | 22.0055% | 7.6356% | -2.3573% |
| historical | MIXED | 338 | 20.9672% | 6.4516% | -8.6755% |
| historical | UNKNOWN | 120 | 61.8347% | 54.0117% | -9.1765% |
| historical | UP_CONFIRMED | 1102 | 18.8395% | 3.9336% | -18.2973% |
| historical | UP_FIRST_OR_UNCONFIRMED | 95 | 21.5016% | 4.1796% | -1.9626% |

上行／恢復留現的參考拖累與下行保護分開，不能因整期0050大漲就把所有防守現金取消，也不能用平均現金×全期0050報酬估機會成本。逐年×市場階段×freshness×候選的完整表在[STATE_QUALITY_CASH_REFERENCE](STATE_QUALITY_CASH_REFERENCE.csv)。同股跨日／跨帳戶高度重疊，沒有當獨立樣本或宣稱顯著性。

2026原F0在UP153天平均收盤現金約21.47%（priorNAV口徑；收盤NAV口徑由日表另列），DOWN10天約32.08%、MIXED23天約29.97%亦為priorNAV口徑。目標現金對應約3.82%／11.43%／9.71%，所以市場較弱時保留現金確有政策與交易流同時作用，不能一概算資金利用失效。

原財務fresh-known在2026/10/12為0/962；此輪未更新值／available_at／120日定義。原F0全年期平均fresh目標權重約33.05%、STRONG目標權重91.36%，但這些共時關聯不能證明財務陳舊造成落後，STRONG也不是未來獲利認證。財務更新需要新的當時可得來源身份，未以倒填或更新財報製造新留樣，也不讓這個限制阻斷資金研究。

## 歷史先宣告的唯一新機制與否決

[DECLARATION](DECLARATION.json)在任何新simulation前保存。代表家族risk_quota6依修復歷史排名固定，非依2026。新規則capital_safe_trim_hold只在原市場UP2、個股local_safe（原core與long硬guard均known/pass、probe恢復1且未blocked、沒有inherited risk）、目標仍>0且超額持有時，若確認買力足以涵蓋全部合格原BUY需求＋原目標現金，才略過其可選部分減碼。真正目標移除、硬風控／未知退出與原X額外缺席確認不改；所有買價／股數公式、買力、委託上限與原目標權重不改，不預支賣款。

這不同於deadband改全體調整門檻、X/funding_veto改零目標退出，或ETF橋接／提高買價。原歷史X保存訂單中符合嚴格資金與安全條件約136票／65天，支持一個有限因果對照，並非預先認定有正收益。實作是原IntegrationPlanner的獨立工作副本只多一個valid-mask，原檔不改；[COPY_IDENTITY](COPY_IDENTITY.json)與inactive真實Planner訂單等價測試保存。

| scenario | old_multiple | new_multiple | wealth_change | old_mean_cash | new_mean_cash | old2025 | new2025 |
|---|---|---|---|---|---|---|---|
| F0 | 144.210275 | 142.944277 | -0.8779% | 22.4120% | 22.3336% | 31.3761% | 32.7734% |
| X_local | 161.430735 | 155.208810 | -3.8542% | 22.0440% | 21.9214% | 33.2370% | 34.4629% |

兩者仍8/9，2025雖局部提高至32.7734%／34.4629%，仍輸0050約36.8507%，其他年份路徑代價使全段複利下降。F0最大回撤46.56%→46.76%，X45.45%→45.81%；並沒有用回撤排序。成交F0 11,542→11,461，X11,399→11,303；實際全期費用下降，但部分也來自後續NAV與股數較低，不把費用差當可獨立追回利益。

結論是這個「看似不急用錢就少賣」規則不值得保留，**不是所有減碼都無價值或所有持有都應更快退出**。它只使平均現金下降0.0784／0.1226pp，卻損失期末財富0.8779%／3.8542%；降低現金不等於提高有效曝險。原目標輪動／減碼的後續持有與資金路徑有作用，不能只看當批不缺現金。年度與市場代價見[完整KPI](KPI.csv)、[年度](ANNUAL_RETURNS.csv)、[新資金日表](NEW_CAPITAL_DAILY.csv.gz)／[新交叉](NEW_CAPITAL_CROSS.csv)。

另外四方向有明確排除理由，未為湊滿預算硬跑：歷史觸價機率排序主要兩bucket只4/9年同向，不能把過去20日1%低價觸及率當穩定有效預測；舊提價／確認天數／bridge／deadband／funding_veto及組合正負例已做，不換名字重掃；改用當天尚未成交賣款會改硬Preopen假設；買價／股數微調能對應的已成價差節餘歷史僅約0.0601%NAV，沒有主要現金源的證據。財務陳舊只診斷，不擅自更新來源。完整排除與原案例差異在DECLARATION。

## 2026與雙目標

沒有歷史正項，依事前條件不做交互、額外相鄰條件穩健性或任何新2026候選。這不是漏跑：只有正證才可進下一驗證階段，預算是上限。以下**全部復用前案同來源／同成本／同截止結果**，不是本輪新策略2026績效：

| name | scenario | mechanisms | total_return | excess_pp | max_drawdown | idle_cash_fraction_mean |
|---|---|---|---|---|---|---|
| 0050 | benchmark | baseline | 76.2916% | +0.0000 | -15.3622% | 0.0910% |
| risk_quota6 | F0 | baseline | 50.2106% | -26.0810 | -41.8837% | 22.8913% |
| risk_quota6 | X_local | baseline | 37.1533% | -39.1383 | -42.5115% | 22.9950% |
| risk_quota6 | F0 | cash_bridge | 54.2301% | -22.0614 | -41.0971% | 22.7154% |
| risk_quota6 | F0 | deadband | 50.8493% | -25.4423 | -41.6156% | 22.9397% |

完整三家族六baseline＋前案全部正負候選＋新兩歷史結果在[TARGETS](TARGETS.csv)，24個帳戶引用。2017–2025最大化／至少70倍與近期年勝優先、新2026超額目標分列，8/9不冒稱9/9，2026仍未達。CAGR、修復天數／未修復、波動、Sharpe（原零無風險率）、Calmar、交易／換手／成本／集中亦在KPI及各原metrics。新候選未做成本／路徑掃描，不冒稱有穩健性正證。

## 決策與交付

保留原X作歷史最好研究對照，原F0及先前兩F0局部正項維持各自身份；沒有用已見2026改選Champion。主要現金來源已定位在未成交與每天換手新產生的賣款，不是無目標或T+2扣款一個因素。新部分減碼延後的低成本試驗已否決，不能再把「少賣一點就活化資金」當未驗方案。

下一個具體問題建議：**原核心目標的換檔與權重更新，哪些替換在事前可辨識且足以支付35bps單邊／70bps來回成本？** 應先檢驗目標更新的淨經濟價值，再決定是否值得改原核心的配置生成，而不是繼續重掃買價、退出確認或強制滿倉。這和舊long basket確認或SELL門檻不同；本輪只給可查證缺口，不啟動下一個策略搜尋或改選股模型。需新財務來源／硬資金假設或Champion/LIVE才回真正取捨。

本輪2次unique歷史simulation、0重跑、0舊帳戶simulation、0新2026、0新raw；診斷18個保存帳戶，共用外生目標／狀態context一次／期，原source hash與cache保留。兩個新帳戶完整訂單／成交／持倉／現金／淨值／交割與必要Controller／Planner／資金／退出trace保存，[LEDGER_INDEX](LEDGER_INDEX.json)引用22舊＋2新；[EXPORT_CHECK](EXPORT_CHECK.json)。新兩帳戶以原獨立validator逐日保存成交核帳全部PASS，不是策略回測；[ACCOUNTING_VALIDATION](ACCOUNTING_VALIDATION.json)。新7項邊界先RED後GREEN，合理全測**240項PASS／84.960秒**，原package PASS，[TEST_RESULTS](TEST_RESULTS.json)。

唯一既有SolHigh helper只讀10個code/TASK/declaration做隔離方法審查，未重讀共享資料。其[原報告](METHOD_REVIEW.md)指出0050部分target欄誤帶C1值；root已把全部9欄設N/A、精確保留其他數值，沒有改0050帳務或績效，[修正](DIAGNOSTIC_CORRECTION.json)／[回收採納](METHOD_INTEGRATION.json)。同一實際followup空回傳保持null，以後續真實FINAL完成事件回收，不捏造ACK。主與helper requestedSolHigh；observed model/effort/tokens/cost UNKNOWN；Jev唯一配置略過、不讀key／呼叫API。

本輪是已界定研究checkpoint，沒有改帳務／稅費／PIT／凍結引擎或做實盤認證。精確排隊、零股／公司行動合成單位、券商日內買力、財務vintage與源資料缺口沿原限制，分類相關不當因果。開始與結束均在原Writer；此原生上下文沒有可驗Slack channel/thread_ts，沒有發送或冒稱Slack回報，不因此中斷本地工作。

接續／驗證：`python -B tools/capital_diagnosis_20261021.py`有保存結果時只核輸出hash復用；`python -B CODE/capital_study_20261021.py --phase historical`只核凍結保存case，`--phase forward`復用空清單不載入exp，`--phase verify`核全部保存數值receipt。即使VERIFIED不存在也不重開已完成case；STARTED但無payload明確fail closed，輸出payload在durable manifest之外。生產來源完整綁定且舊帳戶不覆寫；缺ignored重型cache需按manifest恢復，不能換新來源冒充同輸入。來源與總驗證見[SOURCE_INDEX](SOURCE_INDEX.json)／[VERIFIED](VERIFIED.json)。Git精確成果source、CI實際狀態與原Writer停止見[TASK](TASK.md)／[CI_STATUS](CI_STATUS.json)，不把本機PASS當雲端PASS，不重送前案CI或付費。
