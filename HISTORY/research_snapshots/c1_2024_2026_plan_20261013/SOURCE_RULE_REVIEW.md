# C1：2024／2026 規則與來源時序查核

日期：2026-10-13。本筆記只讀現有源碼及小型 metadata；未讀大型陣列、wallet／holdings，未重建 features／targets、未回測、未補資料、未修改凍結規則。年度報酬與個股損益歸因由主分析提供；以下把「源碼事實」與「待數值驗證的推論」分開。

## 精確來源索引

後文 `S編號:行號` 均指下列本地原始檔；連結開啟指定起始行。

| 代號 | 原始來源 |
|---|---|
| S1 | [C1_FIXED_RULE.json](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_corrected_20261013/C1_FIXED_RULE.json:4) |
| S2 | [signals_cash.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_independent_cash/signals_cash.py:40) |
| S3 | [signals70_stage2.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/research_70x/signals70_stage2.py:6) |
| S4 | [signals70.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/research_70x/signals70.py:75) |
| S5 | [src/signals.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/src/signals.py:5) |
| S6 | [contingent_cash.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_independent_cash/contingent_cash.py:9) |
| S7 | [engine_corrected.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_corrected_20261013/engine_corrected.py:258) |
| S8 | [engine_forward.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_forward_corrected_20261013/engine_forward.py:258) |
| S9 | [revenue_asof.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/research_70x/revenue_asof.py:15) |
| S10 | [revenue_cache_adapter.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_independent_cash/revenue_cache_adapter.py:15) |
| S11 | [revenue_asof_manifest.json](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/research_70x/revenue_asof_manifest.json:10) |
| S12 | [TARGET_IDENTITY.json](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_forward_corrected_20261013/TARGET_IDENTITY.json:2) |
| S13 | [run_forward.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_forward_corrected_20261013/run_forward.py:64) |
| S14 | [run_c1.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/c1_corrected_20261013/run_c1.py:124) |
| S15 | [src/data.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/src/data.py:74) |
| S16 | [src/forward_data.py](C:/Users/User/Desktop/OPEN_AI/AI選股/research_output/src/forward_data.py:210) |

## 凍結訊號的實際偏好

**事實。** C1 為 mixture／m10_20_60、lookback60、個股 trend60、0050 market_trend60、n6、period1、營收 i1_i2、buffer3_fixed、partial、score 權重、power .75；市場 on 曝險1，off .95，現金目標 buffer0；activity none。[S1:4–23]

原始混合分數為 `.5*log(1+mom10)+.35*log(1+mom20)+.15*log(1+mom60)`。因此 85% 的混合係數在10／20交易日，但入選另要求 mom60>0、個股 action-adjusted index>=MA60、60日觀測覆蓋、有效當日close／volume、價格>=5、20日平均成交金額>=2000萬、波動可計算且無shock。並非要求 mom10>0，也未要求原始混合分數>0；流動性先截為最多500候選，再按分數排序。[S3:9；S2:49–51、62–64、74、85–86；S5:14、17–22]

市場 on 的判斷是0050的 action-adjusted index>=其60交易日平均，不是當日開盤或全市場廣度；各股波動在此只作可計算性檢查，C1並非 inverse_vol 權重。[S3:63–72；S2:50、75、100–111；S1:17]

**i1_i2 的事實。** `available` 是營收 age介於0到120個日曆日；`confirmed` 再要求本期YoY與前期YoY有限、本期>0且本期>前期。C1沒有用營收金額、絕對獲利或產業權重。[S4:90–94；S2:76–82]

營收重算分數的公式是 `factor*(.5+pct)^1.3`，其中 pct是原始動能分數在符合個股ok條件者的百分位；confirmed因子 `1.4^1.3*1.25`，fresh未confirmed因子 `.5^1.3*.75`，missing／stale因子1；市場 on 另有提高高動能百分位相對分數的乘數。**i1_i2 是加減分，不是硬性 confirmed 入選門檻**；只有 `confirmed70` 才額外收緊ok條件。它也不是對 YoY 數值連續加權。[S2:76–82]

因而「fresh但未confirmed」相對 missing／stale會被降權；**過期後取消降權，不會自動出場**。這是公式的機械推論，不代表已證明它造成2026虧損。最終個股權重還會在chosen內做分數標準化再exp，所以營收原始因子不等於持倉倍數。[S2:79–82、103–111；S4:93–94]

## 保留、日頻與曝險

**事實。** buffer3_fixed先從 `carried>0` 的前一期**目標名單**找仍在目前排名前 `n*3=18` 的股票，優先保留最多6檔，再以非保留候選補滿。保留者仍必須在當日safe／mom60／MA60等ok條件內；前18是經過條件與流動性截取後的排名，不是全市場排名。它不讀取實際 wallet holdings，未成交的新目標也可能成為下一期的保留名單。[S2:44、49–60、74、85–90]

period1使每個市場資料列均刷新排名、候選與權重。fixed分支每日先清空carried，再依當日chosen分數，使用 `exp(clip((score-mean)/std*.75,-2,2))` 正規化分配budget；不會保留既有自然漂移權重，亦無此分支的單股14%／15%上限。它可降低名單替換，**不保證低調倉頻率**；實際換手須以訂單與成交驗證，不能由period1推定每天6檔都換掉。[S2:47、61、87–90、97–111；S1:22]

market off只把名目budget由1減至.95。如果6個候選仍滿足條件，off目標仍95%股票；partial再乘chosen_count/6，因此3檔為47.5%、0檔為0。partial不補0050，也不從secondary較寬条件補股票；候選不足會留現金，但不會把剩餘股票總額重新補回95%。這些是**目標曝險**，不是實際成交後曝險。[S2:91–96、111、118–121；S1:19、23、34]

## 風險訊號與實際退場的兩道時鐘

**事實。** 規則close時計算目標；歷史與forward引擎在次日盤前使用 `targets[t-1]` 和既有marks／inventory，不使用當日OHLC來改順位、數量或限價。close有效才更新marks／last_seen。[S7:285–301、321–322；S8:287–303、323–324]

即使目標已降至0，SELL仍是 `prior_mark*1.02`，只有賣出誤差>=NAV的1%才進訂單；BUY門檻2%，priority balanced交錯SELL／BUY，再截取primary intent。這不是跌破風險線即市價退出的規則。下跌日若日內最高价也達不到向上2%的賣限價，模擬路徑不能成交；連續弱勢可能多日等待，反彈日才退出。SELL tick向上取整還可能稍提高限價。[S1:24–31；S6:15–17、24–42；S7:109–119、180–191、219–225]

**8與15的區別。** 目前源碼保留舊 implementation 的8個economic intents，再拆整張／零股為外層最多15張票；這是既有研究實作設定，**不是使用者給定8筆限制**。balanced排序可能使較小SELL未排入8個intent；拆單又可能消耗15票，使較後意圖部分／完全未排入。小於1% NAV的殘留賣誤差、向下取整數量、零股時段、限價未達、bar無效／鎖價也各自可能延遲退出，不能一律歸為交易次數不足。[S1:28、35、43–47；S6:24–42；S7:122–148、157–185、219–225、263、288–300]

preopen／settled購買縮量由盤前可用資源與整批buy reservation決定，未讀當日賣出結果才擴張buy；這可能讓風險退出與新目標建倉不同步。main採preopen，settled為保守情境；前者仍依賴模型的已知應收信用，並非券商功能已認證。[S1:41–49；S7:84–93、291–305；S8:293–307]

## 2024與2026不能視為相同營收環境

**2024事實。** 歷史營收按公司 `available_at`排序，searchsorted取decision_date之前（含當日）的最新紀錄，age是decision_date減available_at，不逆向補未來值。歷史fixed targets沿用hash核對的既有快取。來源承認為 modeled publication／可能含回溯修訂的PIT proxy，不能升格為原始公告版本認證。[S9:24–39、76–78；S11:11–13；S14:124–131]

**2026事實。** forward adapter僅重複歷史cache最後一列YoY／priorYoY／available_at，age隨新的日曆日增加；沒有載入2026營收或 current snapshot。forward程式採用此adapter及原訊號，既有／重建一次的target均核對先前forward與歷史prefix hash，並未宣稱2026取得fresh新版營收。[S10:1–5、25–40、50–59；S13:64–94]

小metadata記錄最後營收可用日期為2025-12-11，2026-10-12 cutoff fresh issuer數為0。從固定 `age<=120` 推得，最晚紀錄於2026-04-10仍在邊界，2026-04-11起所有沿用紀錄均過期；各公司可能更早過期。**這是日曆／規則推論，不是本輪重新計算數據**。過期後仍可由價格選股，故不能把它說成營收硬門檻導致2026全部現金。[S11:10；S12:8–9；S4:93–94；S2:79–82]

歷史股票市場／class0 eligibility也是available_at歷史asof；forward則使用最後2025 eligibility加有效quote／volume，沒有2026新上市及分類刷新。兩年的可選市場集合不完全同義。[S15:74–88；S16:217、224、243–244]

個股缺價時，訊號safe會剔除，但帳務仍用上次mark；若前一交易日沒有該股有效close，integer訂單列為STALE_MARK，不會以久遠mark假裝可成交。公司行動參考比只是假設的合成單位，來源日期無市場列會延至下一個觀測session、保留original／effective時間；有效日既定單列STALE_ACTION，再由該日close生成下一日決策。**缺價、事件日及營收過期三者不可混寫成同一種「訊號慢」。**[S2:49–60；S5:7–17；S16:225–237；S8:308–324；S7:176–185]

## 由兩年失敗機制出發的分析／研究計畫

以下均為**待主分析數值驗證的推論與未實施的研究方向**，不是已確認年度損失原因，也不是本輪新的回測或策略選擇。

| 假說及年度差異 | 先用既有共用結果驗證 | 證據支持後才值得研究的機制 |
|---|---|---|
| 2024即使營收具歷史asof更新，短動能排序／6檔集中／固定每日重新配重，可能在輪動或高位反轉受損；前18保留又可能拖慢領先股替換。[S2:64、74、87–111；S3:9] | 將大虧損episode拆成入選後回吐、未退出舊領先股、權重重配與費用；比較名單換手和同名調權，不只看總turnover。 | 入選與保留使用不同強弱判準；將權重調整頻率與風險退場頻率分開；保留降權／集中度控制，先逐一檢驗，不做年份／輸家黑名單。 |
| 两年若market off期間仍有足夠候選，.95 floor可能對大跌防護不足；若候選縮少，partial則可能在反彈缺席。[S2:74–96] | 將虧損期分為on／off、chosen數足／不足，以及目標與實際曝險；先判斷損失是持股跌、空倉錯過或兩者。 | 在具因果證據的條件下研究市場廣度／快速趨勢／曝險滯後規則；同時衡量反彈再進場代價，不因看見單年下跌直接把floor改0。 |
| 兩年都有「已判應退出卻要求向上2%成交」的執行摩擦；daily target並不等於daily成功退場。[S6:24–42；S7:219–225] | 主分析只用既有orders／fills把每次目標退出拆為未入batch、UNFILLED、STALE、殘餘；量測等待天數與期間PnL，與8intent／15ticket分開。 | 區分風險退出和一般再平衡的盤前限價／優先級，先研究成交機率與價格成本的取捨；必須維持盤前數量價格固定，不假設當日能自由重下單。 |
| 2026有2024未同等存在的資料狀態漂移：各股revenue到期後回中性，fresh負面因子反而解除；全部到期後是動能＋保留機制，而非原來有營收區辨的排序。[S4:93–94；S2:79–90；S10:32–40；S12:8–9] | 在既有features／targets或共用主分析表上按fresh confirmed／fresh unconfirmed／missing stale與expiry時點拆排名、目標權重及PnL；本subagent不讀大表、不重算。不要將四月前後報酬差直接解讀為因果。 | 明確定義missing與stale降級策略，避免「負面到期轉中性」無聲改變；研究真正可用且具發布時序的更新營收，與價格-only政策分開評估。不得把事後2026snapshot回填成當時fresh。 |

排序建議：先辨識「選股／持有」、「目標調整費用」、「已發退場未成交」及「2026來源狀態漂移」各自貢獻，再決定少數研究機制。2024與2026不是兩個獨立未見樣本：forward宣告已曝露2026、非virgin holdout，2026為fresh100萬wallet且只比年初至cutoff，故後續改善不能宣稱已保留盲驗證。[S13:28–34；S1:52–57] 本輪不給新參數、不改現有baseline、不把單年歸因推論當已驗證改善。
