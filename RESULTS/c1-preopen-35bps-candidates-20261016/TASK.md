# c1-preopen-35bps-candidates-20261016

狀態：COMPLETE；原 C_AIStock_1 同一Writer收到本對話Do後受理。INPUT blob dc0ff833ffe7205fffb502ec1078766d06bdd9a8；dispatch c3dc2769e1a33b337520f22a410b02b006283b87；base0798ded94f3e7c9b429dbcb3b1d03c24a2235321。本機乾淨ff-only至21b72e5，remote僅固定INPUT/STATE更新。

目的：固定五候選preopen單邊35bps（買35／賣35），每邊0.0035為總摩擦、不另加稅費；相同1m、PIT、OHLC、T+2、15票、原策略參數。新歷史5＋0050共6帳戶，先凍結兩種benchmark比較排名，才2026五＋0050共6帳戶診斷。無參數搜尋／無策略規則改動，舊10／25按SHA復用，25未算者明列NOT_RUN，不插值、不補跑25。

唯一Writer／帳務計算者：原C_AIStock_1；不需helper，固定矩陣無可拆計算／選路歧義。請求SOL_HIGH（gpt-6.1-sol/high），宿主model/effort/token UNKNOWN；helper0/token0。Jev SKIPPED（本輪API0、不讀credential）；沿用既有performance／validation／execution-planner，最小合成與receipt檢查。無Slack。

讀取：003精確已發MODEL／P3／FRCS／INTEGRATE REPORT/TASK/receipts、原manifest及其既有外部cache。002、TW_Stock/DATA、Initial_Files含子目錄遞迴唯讀。寫：新CODE/c1_cost35_20261016與可攜入口、新RESULTS本任務、必要tools/tests及CURRENT_STATUS／ROADMAP／RESEARCH_INDEX／STATE；runtime限DATA/local。舊MODEL/FREEZE/研究帳戶不改；不啟動FORWARD.2～.5/LIVE/C2/C3、不實盤／不自動下一Task。

## 同一TASK checkpoint

1. COMPLETE：DECLARATION已按精確parent receipt宣告五候選／成本／公平及保守兩口徑；確認0050原config，從現行同engine重播35，原10benchmark保持。
2. COMPLETE：只算6新歷史35bps，來源／預留／交割／票數核對後凍結排名與待選名單。
3. COMPLETE：凍結後6新2026 fresh1m／186交易日診斷；已曝光非OOS，不反選。
4. COMPLETE：10/25/35、年度／成本衰減／排名變動／完整KPI與account receipt；負例與PIT/carry/券商限制保留。
5. COMPLETE：最小測試／帳務／package、push main／exact-SHA CI，正式完成即停。

歷史35bps P3：133.640245538×，receipt 7eef3b290601ae2f5556a5fa。

歷史35bps CAPITAL_quota6：139.272934022×，receipt abc8a246d3f23a468375280c。

歷史35bps RISK_probe：140.660594690×，receipt 7f84b08abcfa93cdfaf94531。

歷史35bps risk_quota6：151.591241161×，receipt 53d326999ec3c72fe46d0cf5。

歷史35bps risk_quota6_original：141.551413715×，receipt 7c2e998319596c86487b6a7c。

歷史35bps 0050：4.856906128×，receipt f49e2fe0cce5796133c7f742。

Checkpoint1 COMPLETE：五parent的原receipt檔案hash、settings、baseline_recipe逐項驗相同；benchmark原config＋1.0目標鎖定。35固定傳fee=.0035、不另加稅，原engine無修改；合成實際成交／預留與9勝選擇2測試PASS。ROUTING確定性SOL_HIGH、無Jev／credential讀取。Checkpoint2 RUNNING，只產生新35歷史帳戶。

Checkpoint2 COMPLETE：6新35歷史已完成，歷史FREEZE已寫RESULTS，forward_loaded=false。兩口徑均無9/9合格者，best=null；不得降低門檻／改策略。Checkpoint3 RUNNING：僅依已凍結五候選做已曝光2026診斷。

Checkpoint3 COMPLETE：6個新2026已曝光診斷完成。35bps：P3+53.2088%、CAPITAL+53.0692%、RISK+47.2745%、risk_quota6+50.2106%、original+47.6043%，0050+76.2916%；沒有反選或調參。
Checkpoint4 COMPLETE：12新完整wallet／14,280日列；16原10/25／benchmark references逐檔SHA復用。risk_quota6無既有25，明列NOT_RUN；同35benchmark及原10兩勝率分列。35bps全部8/9，best=null，highest failed risk_quota6 151.591241×／CAGR74.7982%；2025僅+36.5664%低於0050+36.8507%。原10最高original在35降141.551414×，排序反轉；無9/9推薦。
帳務／預留／交割／15票／費率／來源及獨立年複利驗算PASS；新程式沒重寫舊策略。為確認跨版本共用接口，補quota預設路由對原FRCS在35bps之合成逐單等值測試，覆蓋現金0／部分／充足、risk曝險與ETF既有庫存。可攜入口REUSE_PUBLISHED／0simulation。Checkpoint5 RUNNING：全受影響測試／package／文件、push main與exact-SHA CI。

交付量：246個結果檔、29.50MiB、最大檔2.20MiB；12新35完整帳戶、14,280日列，16原reference復用。無新feature cache、舊696／44／7案例未重跑。獨立驗證PASS，package PASS（originals_checked=false）；原726搬入來源、17計算碼、4凍結profiles保持。宿主model/token UNKNOWN，helper0，Jev0。準備source commit與exact-SHA CI；尚未宣稱CI PASS。

全受影響合成／receipt測試110項PASS（19.24s），package及帳務／來源／PIT／文件連結PASS。0050同35用共同現行engine公平比較；原10保留較早benchmark身份，跨版本10→35差不全歸因費用，報告已明列。無更改計算／凍結／排名。準備push成果，Checkpoint5僅exact-SHA CI與收尾待核。

## 最終回執

Checkpoint5 COMPLETE。已push main成果 8af323b2ff37cdb7b886579e7e427dd13f40703c；exact-SHA CI 38881309260 PASS（https://github.com/WCDAI-0319/003_AI_Stock/actions/runs/38881309260），110測試、package與12新35bps完整wallet／14,280日列全部通過。歷史已凍結後才2026診斷；16原reference復用、無35以外新case／無參數搜尋。兩benchmark口徑均無9/9合格者，最高倍數失敗risk_quota6 151.591241×／CAGR74.80%；2026+50.2106%低於同35bps0050+76.2916%。

原Champion/FREEZE及10/25結果保持；risk_quota6缺25如實NOT_RUN。Jev本輪0、helper0；請求SOL_HIGH、實際宿主／root token UNKNOWN。研究績效非實盤，PIT／carry／券商盤前買力與容量限制保留。無下一Task、FORWARD/LIVE、Slack或實盤操作。

本收尾提交只儲存上述已核實source SHA／CI回執；收尾自己的exact-SHA CI及remote HEAD／工作目錄在push後另核，最終訊息回報，避免為記錄自己的SHA無限新增commit。
