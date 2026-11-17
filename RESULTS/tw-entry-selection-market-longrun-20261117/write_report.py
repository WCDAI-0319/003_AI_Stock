from pathlib import Path
import json,hashlib
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
k=pd.read_csv(O/'KPI.csv',dtype={'profile':str});t=pd.read_csv(O/'TIME_VALIDATION.csv');surface=pd.read_csv(O/'PARAMETER_SURFACE.csv');reg=json.loads((O/'FROZEN_OUTER_REGISTRY.json').read_text(encoding='utf-8'));plan=json.loads((O/'INTERACTION_TRAINING_PLAN.json').read_text(encoding='utf-8'));new=k[~k.mechanism.isin(['B0','0050'])];best=new.sort_values(['win_rate','cagr'],ascending=False).iloc[0];a=json.loads((O/'AUDIT.json').read_text(encoding='utf-8'));arch=pd.read_csv(O/'ARCHITECTURE_COMPARISON.csv',dtype={'profile':str});opp=pd.read_csv(O/'EXECUTION_AND_OPPORTUNITY.csv');exceptions=pd.read_csv(O/'position_exceptions.csv',dtype={'profile':str});prefix=pd.read_csv(O/'TRAINING_PREFIX_EQUIVALENCE.csv');panel=json.loads((O/'PANEL_IDENTITY.json').read_text(encoding='utf-8'));budget={r['family']:r for r in plan['preflight']}
def pct(x):return '—' if pd.isna(x) else f'{100*x:.2f}%'
def table(d,fields,labels):
 lines=['| '+' | '.join(labels)+' |','|'+'---|'*len(labels)]
 for row in d.to_dict('records'):lines.append('| '+' | '.join(pct(row[f]) if f in ['cagr','mdd','win_rate','mean_cash','delta_cagr','winrate'] else f'{row[f]:.3f}' if isinstance(row[f],(float,np.floating)) else str(row[f]) for f in fields)+' |')
 return '\n'.join(lines)
base=k[k.mechanism.isin(['B0','0050','R','S'])]
lines=[f'''# 事前選股×進場×市場：完整研究結果（修正版 v2）

本單完成 {len(surface)} 個修正版訓練設定／{surface.trading_equivalence_sha256.nunique()} 條不同經濟路徑、{len(reg['cases'])} 個凍結候選×000/001/011＝{len(new)} 個完整帳，連同精確復用的B0／0050共{len(a)}帳獨立核對。研究僅2017–2025；2026價格／報酬未讀取，正式紙上帳、排程、Champion及LIVE未變更。

**75%完整持倉淨勝率未達成。** 本輪新候選最高是{best.mechanism}/{best.profile}：{pct(best.win_rate)}，已完全退出{int(best.closed)}筆，Wilson描述區間{pct(best.win_wilson_low)}～{pct(best.win_wilson_high)}，CAGR {pct(best.cagr)}，MDD {pct(best.mdd)}。未找到合格高勝率臂，因此不製造雙策略配置比例；193也沒有被證明為上限。這是固定資料／成交代理下的探索結論，並非實盤認證。

## 相同本金、費稅及成交情境

000為原OHLC／合成零股研究假設；001為更正事件時鐘＋10bps價格壓力、無成交量上限；011再加盤前可見量與實際當日量5%容量限制。不是三種已認證的實際成交率。買賣佣金各0.1425%，最低整股20／零股1元；賣股票稅0.30%、0050稅0.10%；沒有用35bps覆蓋或重複加稅。每帳100萬元連續複利、T+2盤前已確認買力、無每日票數上限；未成交賣款不借給當日早盤買單。

{table(base,['mechanism','profile','multiple','cagr','win_rate','closed','mdd','mean_cash'],['策略','情境','期末倍數','CAGR','完整持倉淨勝率','已退出筆數','MDD','平均現金'])}

0050持續持有，沒有已完全退出週期，因此其完整週期勝率為空值，不能用年度上漲比例替代。完整候選、費用／換手／盈虧比／尾部／未平倉值／回復時間及區間見[KPI](KPI.csv)、[相對0050](PAIRED_0050.csv)與[相對B0](paired_comparisons.csv)。

## 可以討論的具體結論

修正版R在000的CAGR20.36%／MDD−40.04%，相對0050 19.24%／−33.95%只在樂觀成交模型取得較高複利，回撤較深。001／011的R降至16.13%／14.92%，低於同成本0050約19.22%／19.03%。市場切換S的年化只有0.79%／1.58%／0.12%，平均現金約70%～80%，不適合直接當可賺錢的避風港臂。

四項特徵相對純RS20+MA20：R的000／001年化約增加3.78／2.82個百分點，011反而減少1.56個百分點，並非跨成本穩定改進。R接US半額在001提高年化至17.66%、回撤收窄到−29.67%，但011年化降至9.50%；US資訊有作用，這個用法仍不能直接採納。R接Williams在011把淨勝率由40.04%提高至41.22%、回撤由−32.37%改善為−29.02%，年化由14.92%降至14.52%，距75%目標仍遠。

R/011有73筆已完結報酬≥20%的週期，B0有50筆，卻不代表更多總利潤：兩者部位規模、現金路徑、週期長度及未平倉贏家不同。R/011平均現金64.11%，與B0的28.98%差很大；B0期末未平倉市值占NAV67.22%，R約0.70%。R仍漏掉B0 50筆已完結大贏家中的19筆有意義曝險重疊；S漏26筆。此處是描述性證據，不能把全部CAGR差唯一歸因於某個機制。研究結論是本輪方法尚不足以替換193或構成合格高勝率臂，不是證明193是最高可能收益。

## 從共同母體到獨立策略

共同母體{panel['eligible_stock_dates']:,}股票日、2040欄位股票代碼、2194個交易日。限原歷史eligible且當日有效量價、四碼非0開頭股票；最後無下一封存內交易日的2025/12/31排除。這不是今日飆股清單倒推，但原歷史全上市PIT名冊／完整native排名仍UNKNOWN。

固定20／60標記從下一台股開盤參考價起算，扣公開比例費稅；未聲稱當時實際買到開盤。訓練共同purge最後60個session，最後可用起點2021/10/06，標籤均在2021末成熟；2022診斷另隔60個session。缺量價／權益因子或未成熟標記保留UNKNOWN。重疊股票日、大盤同日共振與多重比較不能當獨立樣本；Wilson區間也不替代依存性調整。

RS20／RS60／MA20趨勢／MA60趨勢在事前規則下支持（至少4/5年份、60%時間塊同向）；它們高度相關，不是四個獨立訊息來源。加速度／量比／成交額變化／流動性未過支持。營收YoY及變化有代理支持，但first-publication未核，因此分報且不放主score；外資流量欠當期母體／發布時鐘，不納主策略。US SOX／COMP絕對及相對訊息用003自有來源、08:25台灣/DST與休市對齊，缺新session不補0，來源歷史首發仍UNKNOWN。

四項支持特徵是在2021末才學得，故只從2022第一個決策啟用；2017–21使用事前固定RS20＋MA20基線。另跑R_SIMPLE／S_SIMPLE全程只用該基線，避免把訓練後才學得資訊放回2017。字典與交叉見[FEATURE_DICTIONARY](FEATURE_DICTIONARY.json)、[訓練支持](TRAINING_FEATURE_SUPPORT.csv)、[股票穩定性](FEATURE_STOCK_STABILITY.csv)、[時間塊](FEATURE_TIME_BLOCKS.csv)、[二階交互](SECOND_ORDER_CROSSES.csv)、[市場/US分組](MACRO_INTERACTIONS.csv)、[原完整持倉分組](COMPLETED_EPISODE_CROSSES.csv)。

原B0可核target→order→model fill與排除原因分列[共同漏斗](COMMON_OPPORTUNITY_FUNNEL.csv)／[已知原因](KNOWN_EXCLUSION_REASONS.csv)，native排名不可還原處不猜原因。新核心從共同池自行選股，不是只攔B0舊單；[新漏斗](NEW_CORE_FUNNEL.csv)分資料/分數/市場/確認/無slot/正target/退出冷卻，交易端資金、品質及容量原因留各帳orders，不把未下單都說成排名問題。[贏家保留](COMMON_WINNER_RETENTION.csv)是事後重疊股票日診斷；[買入批次](FILLED_COHORT_CROSSES.csv)是固定期淨標記，兩者都不冒稱完整持倉勝率。

## 凍結的設計與有限參數面

R獨立按當日已知score百分位、相對強度及code排序，候選→下一觀測確認→真正成交才HOLD→退出目標→完全退出後冷卻→可再入。S依0050趨勢／波動／eligible廣度，UP採先前20日高點突破、其它有效狀態採MA20附近回落後回升；市場未知不新增，存量沿最後已知預算。UP全額／其它半額；殘股仍留NAV，退出不是成交保證。

原12粗格＋3固定單層中點；修錯後仍在同一有限範圍，不新增家族。R/S參數依修正版2017–21完整週期勝率優先、均值及CAGR次序選擇，詳[FROZEN_OUTER_REGISTRY](FROZEN_OUTER_REGISTRY.json)。兩核心共有退出是跌破MA60或RS20負連2觀測；新退出為持有至少10個TW session、已發生淨買賣現金＋剩餘市值相對買入成本≤−5%，未扣尚未發生的假想清算費；實際賣出費稅仍逐筆扣。新核心stable buy error均2%，B0仍原5%；差異不全歸因排名。

R確認/立即×市場適應/不適應2×2、R/S共用/新退出、US及Williams有/無都各自重算帳戶，沒有套B0舊單。US沿固定5日q40半額，先查買意圖實際交集。Williams每名5%～15%在觀察到的基礎訓練買意圖不bind，只可宣稱該期間無作用，不能推論未來；固定中間10%，組合額度依各候選自身訓練盤前已知存量風險正值中位數：R {pct(budget['R']['total_risk_median'])}、S {pct(budget['S']['total_risk_median'])}。暖機、存量先占、同股整零與pending共享預留，未成交賣單不先釋額。全參數與等價路徑見[PARAMETER_SURFACE](PARAMETER_SURFACE.csv)，真觸發見[INTERACTION_TRAINING_PLAN](INTERACTION_TRAINING_PLAN.json)，配對與非加性交互見[INTERACTIONS](INTERACTIONS.csv)。

## 時間、代價及不能識別的部分

{table(t[t.account.isin(['B0_000','0050_000','R_000','R_SIMPLE_000','S_000'])],['account','segment','multiple','cagr','winrate','closed_by_exit'],['策略','期間','期間倍數','期間CAGR','當期退出勝率','當期退出筆數'])}

期間帳保留跨窗持倉，勝率按退出日分窗，不能把跨窗持倉提早當訓練標籤。2022–23為時間診斷、2024–25為固定敏感度；歷史本已多次曝光，且本次修正前v1外層已看過，所以v2亦不稱fresh unseen OOS。未以外層勝率改參數。價格四訊號相對純基線的增量、退出與市場減曝險的代價，必須看同成本配對，不能只挑最好的一年。

[獨立選股證據](ARCHITECTURE_COMPARISON.csv)記錄B0無target時的新買入；[機會／現金](EXECUTION_AND_OPPORTUNITY.csv)記錄空倉、退出/冷卻、重新進場與B0大贏家漏失。漏失重疊不是已可回收的利潤，不知道原資金唯一來源處仍UNKNOWN。逐年5百分點的完整持倉分布見[ANNUAL_EPISODE_RETURN_BINS](ANNUAL_EPISODE_RETURN_BINS.csv)，不混年度帳戶收益。

本輪最多盤中{int(k.max_intraday_ge1.max())}檔>=1股；有{len(exceptions)}個帳戶×日期的收盤超15紀錄。15是盤前新買准入規則，合成權益把不足1股餘額推過1股的例外留[明細](position_exceptions.csv)，不刪殘股或偷看當日權益。實股權益／現金付款／PIT財務／零股排隊仍未認證；[權益曝險](rights_materiality.csv)及[局部敏感度](rights_sensitivity.csv)只是模型內材料性，不能當真正損失上下界。

## 驗收、來源與重現

獨立核對{len(a)}帳：NAV＝現金＋持股、買賣現金流／費稅最低費、限價及OHLC、訊號早於成交、T+2盤前可用買力、011容量、15檔准入、合成權益後盤中股數及完整episode。新核心own tracker與獨立episode逐筆一致。{len(prefix)}個full000的訓練前綴NAV/費用逐值等於原訓練；[AUDIT](AUDIT.json)、[account identities](account_identities.json)、[前綴證據](TRAINING_PREFIX_EQUIVALENCE.csv)保留hash。實際券商成交紀錄未提供，本文所有成交均模型模擬。

來源審查兩個重要問題已修：退出計數在新實際episode歸零、HOLD殘股恢復先保留未來slot。兩項均RED→GREEN，再重跑全有限範圍；v1 wallet未覆寫，v1 registry/map/surface明標SUPERSEDED，正式結論只引用v2。[REVIEW](REVIEW.json)保留原生完成事件與採納；審查者未讀外部費稅模組的UNKNOWN由父Agent獨立帳務核對補上，兩層不混。沒有未處理的重要審查意見或另行ruling。

運行順序：build_opportunities.py→build_us.py→diagnose_panel.py→supplement_diagnostics.py→activate_score.py；固定母體與標記身份見PANEL_IDENTITY.json/US_SOURCE_IDENTITY.json。修正版重現由rerun_corrected.py執行既定粗格/細調/交互/凍結/三成本；為避免覆寫，它拒絕既有帳，已有完成結果依hash復用。再audit_full.py→postprocess_full.py→architecture_diagnostics.py→opportunity_diagnostics.py→compare_results.py→complete_diagnostics.py→write_report.py。巨量面板、原始快取、逐日帳與日誌在忽略的DATA/local/{O.name}；Git保存程式、摘要、來源hash與結論，不把GitHub上的metadata當原始帳本檔案已雲端備份。

597項全測及既有package身分檢查、精確source CI與遠端讀回依TASK/STATE的最終驗收紀錄；package不替代本單帳務審查或策略證明。中央紙上INPUT／STATE及已接受本單INPUT blob固定，沒有跨Repo寫入。下一個研究家族／採納策略不屬本單自動發布範圍。
''']
(O/'REPORT.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n');print('REPORT WRITTEN',len(a),'accounts; revised data only')
