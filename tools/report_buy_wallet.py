"""Report fixed wallet evidence only; no simulation or price-panel access."""
from pathlib import Path
import sys,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'RESULTS/c1-buy-fill-wallet-20261016'
def load(n):return pd.read_csv(D/n,dtype={'code':str})
def pct(x):return f'{100*x:.2f}%'
def table(h,rows):return '| '+' | '.join(h)+' |\n|'+'|'.join(['---']*len(h))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def main():
    k=load('kpi_comparison.csv');a=load('annual_comparison.csv');cash=load('cash_decomposition.csv');scene=load('scene_summary.csv');pair=load('path_pair_summary.csv');top=load('top_profit_stocks.csv');names=['P3','CAPITAL_quota6','RISK_probe','risk_quota6','risk_quota6_original']
    def row(n,period,scenario):return k[(k.name==n)&(k.period==period)&(k.scenario==scenario)].iloc[0]
    hist=[];fwd=[];risk=[];decisions=[];capital=[];concentration=[];price=[]
    for n in names:
        b=row(n,'historical','F0');i=row(n,'historical','IDEAL');f=row(n,'historical','F1');wealth=f.asset_multiple/b.asset_multiple-1
        hist.append([n,f'{b.asset_multiple:.6f}',f'{i.asset_multiple:.6f}',f'{f.asset_multiple:.6f}',pct(wealth),f'{int(b.wins_vs_0050)}/9 → {int(f.wins_vs_0050)}/9'])
        for scenario,z in [('F0',b),('F1',f)]:risk.append([n,scenario,pct(z.cagr),pct(-z.max_drawdown),f'{z.recovery_days:.0f}',f'{z.longest_underwater_days:.0f} / {z.unrecovered}',pct(z.annualized_volatility),f'{z.sharpe:.3f}',f'{z.calmar:.3f}',int(z.trade_count),f'{z.turnover_annual:.2f}'])
        bf=row(n,'2026','F0');ff=row(n,'2026','F1');ii=row(n,'2026','IDEAL');bm=row('0050','2026','BENCHMARK');fwd.append([n,pct(bf.total_return),pct(ii.total_return),pct(ff.total_return),f'{100*(ff.total_return-bf.total_return):+.2f}pp',f'{100*(ff.total_return-bm.total_return):+.2f}pp'])
        y0=a[(a.name==n)&(a.period=='historical')&(a.scenario=='F0')&(a.year==2025)].iloc[0];y1=a[(a.name==n)&(a.period=='historical')&(a.scenario=='F1')&(a.year==2025)].iloc[0]
        decisions.append(dict(name=n,f0_multiple=b.asset_multiple,ideal_non_executable_multiple=i.asset_multiple,f1_multiple=f.asset_multiple,f1_wealth_change=wealth,f0_wins=int(b.wins_vs_0050),f1_wins=int(f.wins_vs_0050),f1_qualified=False,f0_return2025=y0.total_return,f1_return2025=y1.total_return,f1_excess2025=y1.excess,ideal_f1_wealth_ratio=i.asset_multiple/f.asset_multiple,conclusion='F1 historically worse; IDEAL non-executable, not an attainable upper bound; no new qualified strategy',next_decision='prioritize entry price/quality versus fixed1.00; trace capital and holding/exit interactions before choosing changes',not_identified='cannot add paired flows or mark returns into causal portfolio pp'))
        for scenario in ['F0','F1']:
            z=cash[(cash.name==n)&(cash.period=='historical')&(cash.scenario==scenario)].iloc[0];g=scene[(scene.name==n)&(scene.period=='historical')&(scene.scenario==scenario)&(scene.side=='BUY')]
            capital.append([n,scenario,pct(z.economic_cash_fraction),pct(z.failed_reservation_prior_nav),pct(z.unreserved_buying_power_preopen),pct(g.failed_nominal.sum()/g.submitted_nominal.sum()),f'{int(g.filled_tickets.sum())}/{int(g.tickets.sum())}'])
            m=row(n,'historical',scenario);g=top[(top.name==n)&(top.period=='historical')&(top.scenario==scenario)].sort_values('rank').head(3);concentration.append([n,scenario,pct(m.max_single_weight),pct(m.max_top3_weight),pct(m.top3_net_profit_share),pct(m.top3_positive_profit_share),'/'.join(g.code.astype(str).str.zfill(4))])
        z=pair[(pair.name==n)&(pair.period=='historical')&(pair.scenario=='F1')];price.append([n,int(z.both_filled_pairs.sum()),int(z.new_only_pairs.sum()),int(z.f0_only_pairs.sum()),f'{z.paired_buy_price_cost.sum():,.0f}'])
    pd.DataFrame(decisions).to_csv(D/'next_decision.csv',index=False)
    yearly=[]
    for year in range(2017,2026):
        values=[]
        for n in names:
            z=a[(a.name==n)&(a.period=='historical')&(a.year==year)].set_index('scenario');values.append(pct(z.loc['F0','total_return'])+' → '+pct(z.loc['F1','total_return']))
        yearly.append([year]+values)
    special=[[x['name'],pct(x['f0_return2025']),pct(x['f1_return2025']),f"{100*x['f1_excess2025']:+.2f}pp"] for x in decisions]
    scenes=[]
    for (n,period,scenario,entry),g in scene[(scene.side=='BUY')].groupby(['name','period','scenario','scene']):scenes.append(dict(name=n,period=period,scenario=scenario,scene=entry,filled_ticket_rate=float(g.filled_tickets.sum()/g.tickets.sum()),failed_nominal_fraction=float(g.failed_nominal.sum()/g.submitted_nominal.sum()),ticket_count=int(g.tickets.sum())))
    pd.DataFrame(scenes).to_csv(D/'scene_rates.csv',index=False)
    bmh=row('0050','historical','BENCHMARK');bmf=row('0050','2026','BENCHMARK')
    lines=[
    '# C1成交後完整帳戶：F0、IDEAL與F1',
    '**結論：普遍把首次建倉掛價提高到1.00，歷史成交改善但複利變差。** 五個F1歷史帳戶皆低於各自F0，仍8/9勝同成本0050、2025仍失敗，沒有新9/9合格的可執行研究候選。2026 F1五套均改善並超過0050，但該年早已曝光，不能用此反選方案或掩蓋歷史負結果。沒有替換Champion，也沒有執行後續M/I/MI、H2或優化網格。',
    '**IDEAL不是可實現策略。** 它在當日普通最低價高於原限價時仍假設以原限價買到，直接給予當日行情以外的便宜入價；複利巨大只表明這個理想假設影響很大，不能說能靠改善成交追回全部差距，也不是保證收益上界。新增買到虧損股仍可能使其他樣本更差。',
    '本輪只新增20個完整帳戶（歷史10、2026診斷10），12份F0/0050原35bps精確receipt直接引用；原696/44格、35bps12帳戶與20診斷不重跑。五套共用來源與程式，跨候選同股日期高度重合，不當五次獨立統計驗證。',
    '## 公平口徑、場景與規則',
    '同起始NT$1,000,000；2017–2025連續帳戶不中斷、不逐年重設；2026另以fresh1m從2026-01-02至10/12、186交易日，只診斷。單邊35bps包含總摩擦，不另加稅。只Preopen，BUY/SELL含未成、ETF及整零拆票合計≤15票，非持倉上限；同OHLC／venue／PIT／公司行動／缺價與T+2模型，無當日未成SELL預支、無重複預留。本輪不新增其他成本／路徑掃描，舊10/25bps可由原35bps成本報告回查。',
    'F0為原五候選與同引擎35bps0050。IDEAL只放寬有效、已預留BUY的普通全天low>limit；日內可觸但指定零股時段不符、事件／stale／缺價／停牌／鎖價與資金資格照原排除。原可成交BUY保留原較便宜的成交價格，SELL逐行沿原引擎。assumed_fill、普通OHLC／當時路徑報價、low-minus-limit及名目價差逐票保存；不是券商回報。',
    'F1只在原Planner的band決定後、股數／資金分配／拆票前，把所有盤前first_entry BUY改為參考價×1.00，合法tick向下取整；加碼、已知恢復、parking及原風控／持有／獲利／出場規則不改，不只套事後未成或未來贏家。',
    '場景在結果前固定：parking_intent優先；probe已知restore>0且(restore<1或當日增加)且目標>0為risk_recovery；其餘盤前qty≤1e-8為first_entry，否則add_existing。殘留零股／合成小數qty>1e-8仍為既有部位；清倉後再次零持股可再first_entry。0050若是主目標而非parking亦沿同分類，真正parking保持原價。判斷seam與原診斷一致，在當日actions處理前；不是一生首次買股。',
    '每個新帳戶依實際持倉、現金、待交割、prior NAV逐日重算原Controller／Planner。沒有固定F0未來交易清單、把漏買標記收益加回NAV，或改成5/10/20日固定退出。原外生訊號與features/cache按身份共用；持有依賴的後續交易隨新帳戶改變。',
    '## 2017–2025：實際完整研究帳戶',
    table(['候選','F0倍數','IDEAL倍數：不可執行','F1倍數','F1期末財富相對F0','F0→F1勝0050'],hist),
    f'同成本0050為{bmh.asset_multiple:.6f}倍、CAGR{pct(bmh.cagr)}。IDEAL五套9/9只在理想化成交前提下成立，不放進可執行候選選優；F0／F1皆無9/9合格，未放寬門檻。',
    table(['候選','版本','CAGR','MDD幅度','已完成最長修復日','最長水下日／期末未修復','年化波動','Sharpe','Calmar','成交票','年換手'],risk),
    'Sharpe rf=0、波動採252交易日；CAGR採實際日曆日。修復日為日曆日，recovery_days只計已完成修復，longest_underwater包含未修復段；未修復不是0日。IDEAL的完整相同KPI亦在kpi_comparison.csv，沒有因數字過大省略。總投報率＝倍數−1；費用、經濟現金、已交割／應收／應付等全欄保存在比較CSV及逐日帳。',
    '### 逐年實際報酬：各格為F0 → F1',table(['年']+names,yearly),
    'IDEAL及0050逐年值、各版超額／勝出判定見annual_comparison.csv；未依年度更換方案。',
    '### 2025特列：原缺口沒有被F1補回',table(['候選','F0報酬','F1報酬','F1對0050超額'],special),
    '同35bps0050為+36.8507%；risk_quota6原約−0.2843pp，F1變成約−8.0981pp。整體歷史與每年一起看，不為補0.28pp設年度例外。',
    '## 成交、資金與帳戶路徑代價',
    table(['候選','版本','平均經濟現金/NAV','日均未成預留/前NAV','日均未預留買力/前NAV','未成/BUY名目','已成BUY票/BUY票'],capital),
    'F1確實提高BUY成交比例、降低未成預留，平均經濟現金也下降約1.2～1.3pp，卻沒有帶來更高歷史複利；「閒置資金少」與「績效好」不能畫等號。日均預留流量不是經濟現金存量，不與未預留／反覆需求金額加總當本金。全年交易／費用差會受不同NAV規模影響，不能只比費用絕對金額認定效率。',
    table(['候選','相同日股venue皆成','僅新帳戶成','僅F0成','共同股數的BUY價差成本流量NT$'],price),
    '配對鍵為date×code×venue，只作實際路徑描述：共同成交股數取兩者min，價差為新VWAP−F0 VWAP；新增／消失成交與股數另列path_pair_summary.csv。這不是隨機對照，股數受兩個帳戶資產規模及後續路徑影響，不能將價差流量、少買／多買、持有／出場硬拆成可加總的收益pp。正價差指出有追價代價，未證明它單獨解釋全部複利減少。',
    'candidate×first_entry/add_existing/risk_recovery/parking的票數、名目、成交／未成、費用與assumed筆數見scene_summary.csv／scene_rates.csv。F1雖只改首次建倉規則，之後加碼、出場、資金與票位仍隨新持倉變化；其他場景結果改變不是偷偷改了其規則。原SELL函式保持，不代表新帳戶SELL清單必須和F0相同。',
    '## 集中度與主要獲利股票',
    table(['候選','版本','最高單股權重','最高前三權重','前三股/淨獲利','前三股/正獲利','主要淨獲利前三代碼'],concentration),
    '最高單股仍約62.6%～62.8%，沒有因F1而解決集中。top_profit_stocks.csv列各帳戶前十股票的淨利、淨獲利占比與正獲利占比；完整逐股值與權重分布在各wallet。淨利分母扣了虧損股，可能超100%，須與正獲利分母一起看，不能以不同分母掩蓋依賴少數股票。',
    '## 2026單年截至10/12：已曝光診斷',table(['候選','F0報酬','IDEAL：不可執行','F1報酬','F1相對F0','F1相對0050'],fwd),
    f'同期35bps0050為{pct(bmf.total_return)}。F1為+79.90%～+83.88%，高於各自F0及0050；不能因這個已曝光年度重新挑winner、調價或重定義狀態。歷史十帳戶及來源身份先HISTORICAL_FREEZE，之後才執行相同十個2026診斷；沒有按結果補測新價位或H2。此表不是2017–2026連續累積，2026年化CAGR亦不當作已完成全年報酬。',
    '## 下一個決策點：先研究哪個瓶頸',
    table(['方向','本輪證據','未知／下一步範圍'],[['買法／入場品質，優先','五F1歷史財富均降、共同成交價差正；2025仍失敗','固定首次1.00不直接採用。若另授權，先以事前條件比較選擇性定價與入場品質，F0及F1都當對照；不要按2026重挑映射。'],['資金×持有／退出鏈，次要診斷','成交與經濟現金改善但複利降，後續路徑有新增及消失成交','保留原帳戶，追查改變成交後的資金排擠與最終持有／退出；未識別哪項是因，不先提早停利／認賠或開消融網格。'],['訊號提前／新風控','本輪沒有改訊號或狀態','尚無證據直接支持提前；需先區分訊號延遲、價格代價與股票品質。IDEAL巨大不是提前訊號會成功的證據。']]),
    '僅保留兩個後續問題：①事前可得條件能否讓定價選擇性地優於F0與固定F1；②改變買到後的資金／持有／退出鏈哪裡造成差異，是否值得單項修改。不是預選winner、已授權M/I/MI或H2，不啟動牛熊分類／訊號提前／出場優化。完整各候選決策資料見next_decision.csv。',
    '## 本輪Actions最小省額修補',
    'push及PR只忽略README、固定INPUT/STATE、CURRENT/ROADMAP、各TASK/REPORT與研究索引等八個精確敘事路徑；CODE/tests、模型、來源、JSON/CSV帳戶證據、依賴、workflow與混合變更仍觸發。保留單job、原固定action SHA、contents read、測試及package；加入workflow_dispatch、同workflow/ref取消過期跑次與requirements pip cache，沒有新增job/matrix/排程/artifact上傳或加購。YAML區塊與15路徑情境已核對，本機126測試／帳務成果復用。',
    '本輪以包含研究及CI修補的成果source SHA跑一次既有CI；實際run、成功／billing阻擋等證據見[同TASK](TASK.md)及JOB_STATE，不以先前54分鐘快照冒充即時餘額或杜撰節省百分比。純文件closure採[skip ci]並引用source CI，沒有要求或宣稱closure自身完整CI PASS。若billing拒跑，發布與本機PASS仍交付、CI如實標BLOCKED_BILLING，不反覆重試或提高預算。',
    '## 來源、驗證與可重現入口',
    'DECLARATION綁12份原35bps候選／0050receipt及原H1；每個新receipt綁來源程式、原候選params／recipe／settings、PIT與price/input/calendar hash、情境與成本。LEDGER_INDEX只索引20新帳戶，REUSED_REFERENCES指回原帳戶，不複製原價格面板或基準。原CODE／MODEL／FREEZE／RESULTS與002／Initial_Files／TW_Stock/DATA皆不修改；所有新runtime/cache位於003 DATA/local。',
    '原函式在隔離namespace建立有限工作副本：IDEAL只改favorable判斷及記錄，simulate共用原code object，SELL及SettlementBook未改；F1只在原Planner股數計算前插入band hook，沒有模組全域monkey patch。唯一排錯是舊validation-only discarded結果的大額浮點assert：2ULP約NT$0.00000024超原絕對1e-7，隔離副本改max(1e-7,8ULP)，不改實際買力／預留／成交金額；合成測試仍拒絕0.01元超支。未完成嘗試不當新結果或重跑原研究。',
    '獨立verify_buy_wallet重建新帳戶逐股quantity／synthetic actions、現金流、gross應收／應付／T+2、盤前買力／預留、NAV／股貢獻、年度／MDD／波動／Sharpe，並核F1場景與IDEAL flags／價差、原來源不變；不讀原price panel、不跑策略。必要合成、package、exact-SHA CI與實際結果見TASK／VERIFIED；helper0、Jev API0／無key讀取，請求SOL_HIGH、實際host model/effort/root token UNKNOWN。',
    '```powershell\npython CODE/run_c1_buy_wallet.py --phase historical\n# 相同身份已有receipt直接REUSE；保存原HISTORICAL_FREEZE，再執行已曝光2026\npython CODE/run_c1_buy_wallet.py --phase 2026\npython tools/publish_buy_wallet.py\npython tools/report_buy_wallet.py\npython tools/verify_buy_wallet.py\npython tools/run_tests.py\npython tools/verify_package.py\n```',
    '首次從零重現時，歷史命令產生DATA/local/outputs/.../HISTORICAL_FREEZE.json，須以相同bytes保存至本RESULTS路徑後才能執行2026；目前已保存，不覆寫或重新挑參數。指定程式／輸入相同的完成receipt會REUSE，發布只複製本輪新帳戶。',
    'PIT available_at／first-vintage未全面認證、2026舊營收來源失效、合成公司權利／小數units、缺價carry曾單日超92%NAV、普通OHLC代零股與排隊、T+2與銀行10點、容量均沿原限制，未被本輪解決。IDEAL額外含行情外的假設便宜買入，assumed_gap_notional是反覆交易名目差流量而非可實現套利或可加回NAV的利潤。沒有新raw補抓、逐筆容量驗證、實盤承諾或Champion替換。',
    '**本任務完成到完整結果與瓶頸決策點即停止；後續研究仍待使用者決定。**']
    (D/'REPORT.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8',newline='\n');print('BUY WALLET REPORT SAVED; no strategy search')
if __name__=='__main__':main()
