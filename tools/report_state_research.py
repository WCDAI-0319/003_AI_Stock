"""Reproducible comparisons from complete ledgers; no simulation or raw panel reads."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE/state_entry_exit_20261017'))
import study_state as s
from state_execution import choose
D=s.DEST
def csv(p):return pd.read_csv(p,dtype={'code':str},float_precision='round_trip',low_memory=False)
def table(headers,rows):return '| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def pct(v):return f'{100*v:.2f}%'
def write(name,rows):pd.DataFrame(rows).to_csv(D/name,index=False)
def main():
    hist=s.rt.read(D/'HISTORICAL.json');fwd=s.rt.read(D/'FORWARD_DIAGNOSTIC.json');refs=s.rt.read(D/'REUSED_REFERENCES.json');freeze=s.rt.read(D/'HISTORICAL_FREEZE.json');index={r['id']:r for r in s.rt.read(D/'LEDGER_INDEX.json')}
    selected={r['name']:r for r in freeze['selections']};names=list(selected);allrows=hist+[r for r in refs if r['period']=='historical' and r['name']=='0050']+[r for r in refs if r['period']=='2026']
    def folder(r):return ROOT/index.get(r['id'],r)['folder']
    kpi=[];annual=[];cash=[];scenes=[];tops=[];exitrows=[];state=[];segments=[];rolling=[]
    for r in allrows:
        p=folder(r);daily=csv(p/'daily_account.csv');orders=csv(p/'orders.csv.gz');fills=csv(p/'fills.csv.gz');attr=csv(p/'stock_attribution.csv');base=dict(name=r['name'],scenario=r['scenario'],period=r['period'],id=r['id']);bm=next(x for x in refs if x['name']=='0050' and x['period']==r['period'])
        wins=sum(v>bm['annual'][y]+1e-12 for y,v in r['annual'].items())
        kpi.append(dict(base,**r['metrics'],wins_vs_0050=wins,ticket_fill_rate=len(fills)/len(orders) if len(orders) else np.nan,selected=r['name'] in selected and r['scenario']==selected[r['name']]['scenario']))
        for year,value in r['annual'].items():annual.append(dict(base,year=year,total_return=value,benchmark_return=bm['annual'][year],excess=value-bm['annual'][year]))
        cash.append(dict(base,economic_cash_fraction=float((daily.cash/daily.nav).mean()),bank_cash_fraction=float((daily.bank_cash/daily.nav).mean()),receivables_fraction=float((daily.receivables/daily.nav).mean()),payables_fraction=float((daily.payables/daily.nav).mean()),preopen_reserved_fraction=float((daily.planned_buy_commitment/daily.nav).mean()),unreserved_confirmed_fraction=float((daily.unreserved_buying_power_preopen/daily.nav).mean())))
        for a in attr.head(10).to_dict('records'):tops.append(dict(base,**a))
        if r['period']=='historical' and r['name']!='0050':
            for start,end in [('2017','2019'),('2020','2022'),('2023','2025')]:segments.append(dict(base,start=start,end=end,total_return=float(np.prod([1+r['annual'][str(y)] for y in range(int(start),int(end)+1)]))-1))
        if not r.get('reused'):
            study=csv(p/'study_daily.csv');audit=csv(p/'ticket_audit.csv.gz');cash[-1].update(target_cash_budget_fraction=float((study.target_cash_budget/study.prior_nav).mean()),funding_gap_fraction=float((study.funding_gap/study.prior_nav).mean()),below_gate_demand_fraction=float((study.below_gate_buy_value/study.prior_nav).mean()),eligible_but_unsubmitted_names_mean=float((study.eligible_buy_names-study.submitted_primary_buy_names).clip(lower=0).mean()),no_eligible_primary_buy_days=int((study.eligible_buy_names==0).sum()))
            for keys,g in audit.groupby(['side','scene','market','stock','reason'],dropna=False):scenes.append(dict(base,**dict(zip(['side','scene','market','stock','reason'],keys)),tickets=len(g),filled_tickets=int(g.filled.sum()),reserved=float(g.reserved_cash.sum()),actual_notional=float(g.actual_notional.sum())))
            exits=audit[(audit.side=='SELL')&(audit.scene=='target_removed')]
            exitrows.append(dict(base,deferred_position_sessions=int(study.deferred_exit_names.sum()),deferred_value_over_prior_nav_sum=float((study.deferred_exit_value/study.prior_nav).sum()),risk_active_fraction=float(study.risk_active.mean()),target_removed_tickets=len(exits),target_removed_filled_tickets=int(exits.filled.sum()),exit_fill_rate=float(exits.filled.mean()) if len(exits) else np.nan,exit_limit_not_touched=int((exits.reason=='LIMIT_NOT_TOUCHED').sum())))
            if r['name']==names[0] and r['scenario']=='M':
                states=study.market_state.to_numpy();changes=np.flatnonzero(states[1:]!=states[:-1])+1
                for v,g in study.groupby('market_state'):state.append(dict(period=r['period'],state=v,sessions=len(g),fraction=len(g)/len(study),confirmed_sessions=int(g.market_confirmed.sum())))
                state.append(dict(period=r['period'],state='TRANSITION_DIAGNOSTIC',sessions=len(changes),fraction=np.nan,confirmed_sessions=int(((states=='UP')&~study.market_confirmed.to_numpy()).sum()),reversal_within5_sessions=int(sum(changes[k]-changes[k-1]<=5 and states[changes[k]]==states[changes[k-1]-1] for k in range(1,len(changes))))))
    for n in names:
        group=[r for r in hist if r['name']==n]
        for y in range(2020,2026):
            train=[str(a) for a in range(2017,y)];best=choose(group,freeze['benchmark'],train)
            rolling.append(dict(name=n,train_end=y-1,evaluate_year=y,scenario=best['scenario'],train_wins=sum(best['annual'][a]>freeze['benchmark'][a]+1e-12 for a in train),test_return=best['annual'][str(y)],benchmark_return=freeze['benchmark'][str(y)],excess=best['annual'][str(y)]-freeze['benchmark'][str(y)],account='same fixed-wallet carried state; not a stitched walk-forward strategy'))
    for name,rows in [('kpi_comparison.csv',kpi),('annual_comparison.csv',annual),('cash_decomposition.csv',cash),('scene_matrix.csv',scenes),('top_profit_stocks.csv',tops),('exit_chain.csv',exitrows),('state_diagnostics.csv',state),('segment_returns.csv',segments),('prefix_selection.csv',rolling)]:write(name,rows)
    def get(n,sc,period='historical'):return next(r for r in kpi if r['name']==n and r['scenario']==sc and r['period']==period)
    matrix=[];chosen=[];yr=[];fw=[];concentration=[];costrows=[];ex=[]
    for n in names:
        matrix.append([n]+[f"{get(n,sc)['asset_multiple']:.3f}" for sc in ['F0','F1','M','I','MI','X']]+[f"{get(n,'F0')['wins_vs_0050']}/9"])
        r=get(n,selected[n]['scenario']);chosen.append([n,selected[n]['scenario'],pct(r['cagr']),pct(r['max_drawdown']),r['longest_underwater_days'],pct(r['annualized_volatility']),f"{r['sharpe']:.3f}",f"{r['calmar']:.3f}"])
        yr.append([n]+[pct(selected[n]['annual'][str(y)]) for y in range(2017,2026)])
        f=get(n,selected[n]['scenario'],'2026');b=get('0050','F0','2026');fw.append([n,pct(f['total_return']),pct(f['total_return']-b['total_return']),pct(f['max_drawdown']),pct(f['idle_cash_fraction_mean'])])
        concentration.append([n,pct(r['max_single_weight']),pct(r['max_top3_weight']),pct(r['top1_positive_profit_share']),pct(r['top3_positive_profit_share']),r['positive_contributors']])
        costrows.append([n,r['order_count'],r['trade_count'],pct(r['ticket_fill_rate']),f"{r['turnover_annual']:.2f}",f"{r['fees_paid']:,.0f}",pct(r['idle_cash_fraction_mean'])])
        x=next(a for a in exitrows if a['name']==n and a['scenario']=='X');ex.append([n,x['deferred_position_sessions'],pct(x['risk_active_fraction']),pct(x['exit_fill_rate']),f"{get(n,'X')['asset_multiple']/get(n,'F0')['asset_multiple']-1:+.2%}"])
    benchmark=get('0050','F0');bmforward=get('0050','F0','2026')
    text=['# 狀態 × 入場品質 × 退出：完整帳戶研究',
      '本輪20個新增歷史帳戶沒有方案依預先設定的「逐年勝0050數、再複利」排序優於各自F0；五候選均保留原F0，未換Champion。最佳研究候選仍risk_quota6，2017–2025為151.591241倍；五套都是8/9，2025仍未勝0050。這是本輪有界設計的否定結果，不能推論所有狀態策略皆無效。',
      '## 規則與公平比較',
      '全部本金NT$1,000,000、盤前一次決策、單邊35bps總摩擦含稅費（完整一買一賣70bps，不另重複加稅）、同OHLC/venue簡化與T+2帳務，當日未成交賣單不作買單財源。每天含BUY/SELL、未成交、0050及整零拆單≤15實際票，內部8意圖沿原候選；不是持倉上限。歷史2194帳戶日，2026單年另開fresh1m、186日截至2026-10-12，不是2017–2026串接。',
      'M：0050調整座標價格≥ma60且20日動能≥0，需連續兩次已知前收觀察；I：個股調整座標價格≥ma20且20日相對0050動能≥0；MI固定AND。僅first_entry在允許時將原0.99改1.00；加碼、恢復與parking原樣，標的/股數/價在盤前確定。coverage20/60不足或非有限值為UNKNOWN、回原價；M/I均共用狀態資料可用性濾網，故不是完全獨立的資料覆蓋對照。兩次確認及零分界固定，未掃網格/年份例外。',
      'X：只在M與I均允許、非0050、實際持股而原目標歸零、原Controller未標risk_active時，第一次連續缺席目標不列SELL；第二次照原退出，不保證第二天成交。已知風控flag與UNKNOWN不延後。P3原Controller每次明列risk_active=false（其混合輪動不是硬風控標籤），probe以任一阻擋/恢復未滿標active；這是全帳戶保守繞過，可能使X無作用。不假稱已識別停利/排名退出；不加倉維持舊權重，也不給被延後賣單融資。',
      'F0/F1與0050採原receipt與hash復用，沒有重跑原研究；新20帳戶共用一份Experiment、特徵與外生訊號，各自新Controller/Planner及連續帳務，後續訂單依新持倉/現金生成。M/I/MI各5與X5；預先規定只有入場及X各自都勝F0才跑有限交互，實際0組符合，因此沒有加跑任意交叉。歷史規則/選擇先hash封存，然後2026只引用選中F0的既有同身份結果，新增2026模擬0次；未把被歷史淘汰的規則交給2026反選。',
      '## 歷史交叉矩陣（總資產倍數）',table(['候選','F0原版','F1全面1.00','M','I','MI','X','F0年度勝數'],matrix),
      f"同成本0050：{benchmark['asset_multiple']:.6f}倍，CAGR{pct(benchmark['cagr'])}，MDD{pct(benchmark['max_drawdown'])}。所有新因子與原版的完整年度/KPI在annual_comparison.csv與kpi_comparison.csv，並未只挑總倍數。",
      '## 保留策略逐年與風險',table(['候選']+[str(y) for y in range(2017,2026)],yr),table(['0050']+[str(y) for y in range(2017,2026)],[['報酬']+[pct(freeze['benchmark'][str(y)]) for y in range(2017,2026)]]),table(['候選','規則','CAGR','MDD','最長水下日曆日','波動','Sharpe','Calmar'],chosen),
      '回撤修復與未修復狀態、交易/持倉/單股全集保留於每份ledger及KPI。最長水下時間含仍未修復的episode，不等於保證之修復日。Sharpe沿原日報酬、252日年化/零無風險率；高複利不是實盤或容量保證。',
      '## 成交、現金與退出原因',table(['候選','委託票','成交票','票數成交率','年化雙邊名目換手倍','累計成本NT$','平均經濟現金'],costrows),
      'F1已有證據表明提高成交同時付出共同成交的追價成本，且新增庫存改變之後資金、賣出與再進場路徑。本輪M/I/MI用事前狀態限縮加價，仍全部低於各自F0複利，無法證明這些條件能辨認足以補償成本的新買單。成交率/少現金都不能單獨推論有效；差額是完整帳戶機制效果，不能加總場景流量當因果收益百分點。',
      table(['候選','X延後持股日數','原風控active日比例','X目標退出票成交率','X期末財富相對F0'],ex),
      'X在無probe候選延後427/432個持股交易日卻降低複利；probe候選為0次延後、結果與F0相同，屬規則未觸發而非獨立正面驗證。原因是原probe只要股票池任何股票尚被阻擋便標全域risk_active，99.09%交易日因此繞過X；不能據此否定「只排除該持股風險」的另一種退出設計，該機制本輪未測，也未為得到正結果臨時改閾值。exit_chain.csv列目標移除SELL/未觸限價/成交與延後量；原始orders/fills可連回持倉。沒有可靠退出理由欄位，無法把它進一步稱作獲利回吐或排名失效的單獨因果估計。',
      '以最佳risk_quota6為例，F0平均經濟現金22.47%、票數成交率69.76%、151.591倍；MI現金21.89%、成交70.88%、134.163倍，現金僅少0.58百分點而期末財富少11.50%。F1現金21.29%、成交72.09%、125.378倍。這些結果排除本輪規則能靠小幅提高成交解決複利問題，但未把總差額硬歸因為單一買價因素。',
      '此候選MI的2017–19財富增長為2.715倍，略勝F0的2.666倍；2020–22卻為14.546倍、低於F0的15.816倍，2023–25又為3.397倍、低於F0的3.596倍。虧損增量不只出現在2025；不應針對單一年補規則。這些分段都攜帶各自既有帳戶，僅作位置診斷。',
      'cash_decomposition.csv把經濟現金、銀行款/應收/應付、盤前已預留與可用未預留分開。新增study_daily.csv另列目標現金預算（原訊號未配置/風控）、有買入缺口但低於門檻、符合門檻需求與confirmed資金差、未提交名字；ticket_audit另列委託未觸/事件資料/venue。這些是不同時點、可重疊的操作診斷，不能相加當作現金互斥因果拆帳。未入選股票沒有持有反事實，亦無法將全部現金算成可追回損失；股數/拆票/配額限制未靠未成賣單資金融通掩蓋。',
      '## 狀態與分段穩健性',
      'state_diagnostics.csv：2193個盤前觀察中UP1197（54.58%）、DOWN539、MIXED338、UNKNOWN119（5.43%）；UP中1102次完成確認、95次仍等待。原始四態轉換284次，其中140次在5個交易日內反轉，說明固定狀態仍常反覆，兩次確認不能當成已消除震盪。只是固定價格狀態，沒有總經G即時資料認證。scene_matrix.csv按盤前市場×個股×first_entry/加碼/恢復/退出及成交原因展開，分母是實際已提交票、不是全市場股票，跨五候選同日同股重複不當獨立樣本。',
      'segment_returns.csv分2017–19、2020–22、2023–25，保持原連續帳戶；prefix_selection.csv僅使用截至前一年挑同候選的規則，再列下一年該固定帳戶報酬。各帳戶在測試年前已有不同庫存，因此它是選擇穩定性診斷，不是重設本金或拼接最佳年份的可交易walk-forward績效；本輪沒有合成這種績效。',
      '## 2026單一年：已曝光的獨立診斷',table(['候選/保留F0','2026單年報酬','相對0050差pp','MDD','平均經濟現金'],fw),
      f"0050同成本為{pct(bmforward['total_return'])}。本輪歷史規則未改善，故2026值與原版一致，沒有新版本進步宣稱。2026早已看過，即使本輪規則先封存，也不能稱其全新樣本外。單年落後仍存在，未利用此期間去挑新閾值；F1的舊2026比較亦在CSV保留但未參與採納。",
      '## 集中度、來源與限制',table(['候選','最大單股權重','最大前三持倉權重','最大獲利股/正貢獻','前三獲利股/正貢獻','正貢獻股數'],concentration),
      'top_profit_stocks.csv列各帳戶前十獲利股及淨利/正利占比，原始stock_attribution列全部。持倉峰值集中仍高，不能以正貢獻股數多就稱低集中或排除妖股/資料風險。舊輸入PIT代理、調整公司行動合成股數、缺價沿用估值、整零股時段與OHLC限價觸及都是原研究假設；晚到財報/營收不提前使用，沿既有身份，沒有新raw data認證。排隊、容量、真實券商額度/銀行入帳時間仍須實盤前確認，未因缺逐筆資料中斷研究。',
      '本輪只35bps，不重掃5/10/25bps；舊成本敏感度見RESULTS/c1-preopen-35bps-candidates-20261016/REPORT.md，同核心較低摩擦的高倍數不能與此35bps矩陣混稱。本輪没有证明更换市场状态或延后退出能修复2025/2026落后；若以后继续，须另有可检验的新因果机制，不能扩大搜寻直到出正结果。本任务不自动启动下一轮。',
      '## 重現與驗證',
      '`python CODE/run_state_entry_exit.py --phase historical` → 先复用精确receipt/必要新差异；`--phase 2026`须既有HISTORICAL_FREEZE身份一致；发布`python tools/publish_state_research.py`；报告`python tools/report_state_research.py`；独立对账`python tools/verify_state_research.py`。原始输入需按DATA目录既有本机路径配置，凭证/原行情不进repo。LEDGER_INDEX映射新20帐户；F0/F1/0050均链接原研究目录，不重复复制。',
      '独立verifier只读来源panel一次/新期间，重建公司行动股数、grossT+2应收应付、盘前可用与预留、逐股P&L/NAV及年度/回撤/波动/Sharpe，没有重跑策略。合成测试覆盖offset/未知/风控绕过/限价前资金分配/票数/历史选择；root复核原P3与probe风险flag和full[offset:]日期对齐。详见VERIFIED、LOCAL_VALIDATION，exact-SHA CI回执留同TASK。研究/本机/云端分列；CI未有exact-SHA通过前不报整体验收完成。',
      '同一L3原Writer/共享calculator，1位适任readonly helper复用两个独立scope；请求SolHigh，root/helper有效模型/effort、token、缓存与费用UNKNOWN，Jev0次，不宣称节省百分比。']
    (D/'REPORT.md').write_text('\n\n'.join(text)+'\n',encoding='utf-8');print('REPORT SAVED',len(kpi),'KPI rows')
if __name__=='__main__':main()
