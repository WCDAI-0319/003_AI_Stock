"""Publish comparisons and execution/reentry diagnostics; no strategy tuning."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;BASE=ROOT/'c1_corrected_20261013';FORWARD=ROOT/'c1_forward_corrected_20261013'
sys.path.insert(0,str(OUT))
from run_research import read,write,case_directory

def markdown(rows,cols):
    return '| '+' | '.join(cols)+' |\n|'+'|'.join(['---']*len(cols))+'|\n'+''.join('| '+' | '.join(str(row.get(k,'')) for k in cols)+' |\n' for row in rows)

def summary(year,folder):
    d=pd.read_csv(folder/'daily_account.csv');mask=d.date.str.startswith(str(year))
    s=d[mask];first=np.flatnonzero(mask)[0];base=float(d.nav.iloc[first-1]) if first else 1e6
    path=np.r_[base,s.nav.to_numpy()];dd=(path/np.maximum.accumulate(path)-1).min()
    return dict(year=year,annual_return=float(path[-1]/base-1),year_max_drawdown=float(dd),mean_exposure=float(s.exposure.mean()),
                net_cash_mean=float((s.cash/s.nav).mean()),fees_pct_year_start=float(s.fees.sum()/base),orders=int(s.order_count.sum()),fills=int(s.fill_count.sum()))

def folder_for(row,forward=False):
    if forward:return OUT/'forward'/row['name']
    if row.get('reused_from'):return Path(row['reused_from'])
    for group in ['published','risk_ledgers','search']:
        f=OUT/group/row['name']
        if (f/'daily_account.csv').exists():return f
    raise ValueError(row['name'])

def risk_execution(row,folder,baseline,period):
    if not (folder/'risk_daily.csv').exists() or not (folder/'orders.csv.gz').exists():return None
    risk=pd.read_csv(folder/'risk_daily.csv');daily=pd.read_csv(folder/'daily_account.csv')
    orders=pd.read_csv(folder/'orders.csv.gz',dtype={'date':str,'code':str})
    merged=daily.merge(risk,on='date');merged=merged[merged.date>='2026-01-01'] if period=='2026' else merged
    bd=pd.read_csv(baseline/'daily_account.csv').set_index('date')
    # Paired daily-return difference on positive0050 days is descriptive;
    # it cannot be presented as directly recoverable compounded profit.
    p=pd.read_csv((FORWARD if period=='2026' else BASE)/'history/benchmark0050_10bps/daily_account.csv').set_index('date')
    ret=daily.set_index('date').nav.pct_change().fillna(0);br=bd.nav.pct_change().fillna(0);mr=p.nav.pct_change().fillna(0)
    mask=merged.risk_active.to_numpy(dtype=bool);dates=merged.date
    sells=orders[orders.side=='SELL'].merge(risk[['date','risk_active']],on='date')
    active=sells[sells.risk_active.astype(bool)]
    cuts=np.flatnonzero(np.diff(np.r_[1.,merged.target_exposure])<-.10)
    episodes=[]
    for i in cuts:
        target=float(merged.target_exposure.iloc[i]);end=len(merged)
        higher=np.flatnonzero(merged.target_exposure.iloc[i+1:].to_numpy()>target+.10)
        if len(higher):end=i+1+int(higher[0])
        reached=np.flatnonzero(merged.exposure.iloc[i:end].to_numpy()<=target+.05)
        episodes.append(dict(date=str(merged.date.iloc[i]),target=target,reached_sessions=int(reached[0]) if len(reached) else None,
                             eligible_sessions=end-i,reached_before_goal_relaxed=bool(len(reached))))
    pd.DataFrame(episodes).to_csv(folder/'exit_completion_diagnostics.csv',index=False)
    # Diagnostic file added after immutable wallet COMPLETE; not a wallet input.
    mdates=dates.to_numpy();pos=mr.reindex(mdates).fillna(0).to_numpy()>0
    delta=ret.reindex(mdates).fillna(0).to_numpy()-br.reindex(mdates).fillna(0).to_numpy()
    return dict(name=row['name'],funding=row['funding'],period=period,
       risk_days=int(mask.sum()),risk_sell_tickets=len(active),risk_sell_unfilled=int((active.status!='FILLED').sum()),
       mean_target_exposure=float(merged.target_exposure.mean()),mean_actual_exposure=float(merged.exposure.mean()),
       exposure_above_goal_10pct_days=int((merged.exposure-merged.target_exposure>.10).sum()),
       exit_reduction_episodes=len(episodes),exit_reached_before_relax=sum(x['reached_before_goal_relaxed'] for x in episodes),
       average_exit_reached_sessions=float(np.mean([x['reached_sessions'] for x in episodes if x['reached_sessions'] is not None])) if any(x['reached_before_goal_relaxed'] for x in episodes) else None,
       positive_market_risk_days=int((pos&mask).sum()),paired_daily_return_difference_sum_on_risk_market_up=float(delta[pos&mask].sum()),
       difference_sum_is_descriptive_not_recoverable=True)

def main():
    selected=read(OUT/'FREEZE.json')['selected'];families=read(OUT/'STAGE23_ROWS.json')+read(OUT/'STAGE4_ROWS.json')
    forward=pd.read_csv(OUT/'diagnostic_2026_comparison.csv');allrows=read(OUT/'STAGE1_ROWS.json')+families
    allrows=list({x['name']:x for x in allrows}.values())
    annual=[];focus=[];executions=[]
    for row in allrows:
        folder=folder_for(row);a=read(folder/'annual_returns.json')
        annual.extend(dict(name=row['name'],funding=row['funding'],cap=row['cap'],budget=row['budget'],year=y,annual_return=v) for y,v in a.items())
    for row in families:
        folder=folder_for(row);focus.append(dict(name=row['name'],recipe=row['recipe']['name'],funding=row['funding'],**summary(2024,folder)))
        ex=risk_execution(row,folder,BASE/'history'/f"integer_{row['funding']}_OHLC_10bps",'2017-2025')
        if ex:executions.append(ex)
    for row in forward.to_dict('records'):
        folder=folder_for(row,True);focus.append(dict(name=row['name'],recipe=row['name'].split('_'+row['funding'])[0],funding=row['funding'],**summary(2026,folder)))
        ex=risk_execution(row,folder,FORWARD/'history'/f"integer_{row['funding']}_OHLC_10bps",'2026')
        if ex:executions.append(ex)
    for year,root in [(2024,BASE),(2026,FORWARD)]:
        focus.append(dict(name='0050',recipe='0050',funding='preopen',**summary(year,root/'history/benchmark0050_10bps')))
    pd.DataFrame(annual).to_csv(OUT/'annual_all_historical.csv',index=False)
    pd.DataFrame(focus).to_csv(OUT/'2024_2026_focus.csv',index=False)
    pd.DataFrame(executions).to_csv(OUT/'risk_execution_diagnostics.csv',index=False)
    sens=[]
    for folder in (OUT/'sensitivity').iterdir():
        spec=read(folder/'CASE.json');sens.append(dict(name=folder.name,**{k:spec[k] for k in ['funding','cap','budget','execution','bps','path']},**read(folder/'metrics.json')))
    pd.DataFrame(sens).to_csv(OUT/'cost_path_sensitivity.csv',index=False)
    top=[]
    for row in selected:
        folder=folder_for(row);attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str})
        total=attr.net_pnl.clip(lower=0).sum();net=attr.net_pnl.sum()
        for rank,x in enumerate(attr.head(10).to_dict('records'),1):
            top.append(dict(action_limit=row['action_limit'],funding=row['funding'],name=row['name'],rank=rank,
                  code=x['code'],net_pnl=x['net_pnl'],share_positive_profit=x['net_pnl']/total,share_net_profit=x['net_pnl']/net))
    pd.DataFrame(top).to_csv(OUT/'selected_profit_contributors.csv',index=False)
    kpis=[dict(x,recipe=x['recipe']['name'],source_period='2017-2025') for x in selected]
    for funding in ['preopen','settled']:
        kpis.append(dict(name='original_'+funding,funding=funding,action_limit=15,cap=15,budget=8,recipe='baseline',**read(BASE/'history'/f'integer_{funding}_OHLC_10bps/metrics.json')))
    kpis.append(dict(name='0050',funding='preopen',action_limit=15,cap=15,budget=1,recipe='0050',**read(BASE/'history/benchmark0050_10bps/metrics.json')))
    old=ROOT/'c1_diagnosis_20261013'
    probe=pd.read_csv(old/'probe_comparison.csv');oldrows=probe[probe.period=='2017-2025'].to_dict('records')
    assert read(old/'VERIFIED.json')['passed']
    reused=[]
    for z in oldrows:
        folder=old/'cases'/z['name'];completion=read(folder/'COMPLETE.json')
        from data import sha
        assert all(sha(folder/n)==h for n,h in completion['files'].items())
        reused.append(dict(**z,source_folder=str(folder),source_verified_sha256=sha(old/'VERIFIED.json'),same_accounting_cost_period=True,computed_before_this_round=True,new_cap_optimization=False))
        kpis.append(dict(**z,action_limit=15,cap=15,budget=8,recipe='existing_probe',reference_only=True))
    pd.DataFrame(reused).to_csv(OUT/'existing_probes_reused.csv',index=False)
    write(OUT/'EXISTING_PROBE_REFERENCES.json',dict(cases=reused,read_only_reuse=True,new_simulations=False))
    pd.DataFrame(kpis).to_csv(OUT/'kpi_comparison_historical.csv',index=False)
    annual_selected=[]
    for x in selected:
        annual_selected.extend(dict(name=x['name'],action_limit=x['action_limit'],funding=x['funding'],year=y,annual_return=v)
            for y,v in read(folder_for(x)/'annual_returns.json').items())
    for x in oldrows:
        annual_selected.extend(dict(name=x['name'],action_limit=15,funding=x['funding'],year=y,annual_return=v)
            for y,v in read(old/'cases'/x['name']/'annual_returns.json').items())
    annual_selected.extend(dict(name='0050',action_limit=15,funding='preopen',year=y,annual_return=v)
        for y,v in read(BASE/'history/benchmark0050_10bps/annual_returns.json').items())
    pd.DataFrame(annual_selected).to_csv(OUT/'annual_comparison_selected.csv',index=False)
    rows=[]
    for x in selected:
        rows.append(dict(資金版='199' if x['funding']=='preopen' else '80',上限=x['action_limit'],操作cap=x['cap'],內部意圖=x['budget'],
             倍數=f"{x['asset_multiple']:.2f}",CAGR=f"{x['cagr']:.2%}",最大回撤=f"{abs(x['max_drawdown']):.2%}",
             平均閒置=f"{x['idle_cash_fraction_mean']:.2%}",實際最多票=int(x['max_daily_orders'])))
    familytable=[]
    for x in families:
        f24=next(z for z in focus if z['name']==x['name'] and z['year']==2024)
        name26=x['name'];f26=forward[forward.name==name26]
        familytable.append(dict(家族=x['recipe']['name'],資金版='199' if x['funding']=='preopen' else '80',歷史倍數=f"{x['asset_multiple']:.2f}",
             最大回撤=f"{abs(x['max_drawdown']):.2%}",年2024=f"{f24['annual_return']:.2%}",
             年2026=f"{f26.iloc[0]['total_return']:.2%}" if len(f26) else '原G缺資料' if x['recipe']['kind'].startswith('g') else '基準見下'))
    fsel=[]
    for x in selected:
        z=forward[forward.name==x['name']]
        if len(z):
            y=z.iloc[0];fsel.append(dict(資金版='199' if x['funding']=='preopen' else '80',上限=x['action_limit'],
                 **{'2024報酬':f"{summary(2024,folder_for(x))['annual_return']:.2%}",'2026報酬':f"{y.total_return:.2%}"},
                 最大回撤=f"{abs(y.max_drawdown):.2%}",平均閒置=f"{y.idle_cash_fraction_mean:.2%}"))
    report=f'''# C1：2→3→4→1完成結果

研究期2017-01-03–2025-12-31、2194交易日；2026單年為2026-01-02–10-12、186日，各新開NT$1,000,000帳戶。5/10/25bps沿用每邊敏感度，主表10bps、OHLC。沒有新增raw資料門檻。2017–2025選擇／凍結後才跑本輪2026；2026早已曝光，以下只能稱診斷。

## 本輪配票格定案（有限研究格內，非全部既有策略的最高紀錄）

{markdown(rows,['資金版','上限','操作cap','內部意圖','倍數','CAGR','最大回撤','平均閒置','實際最多票'])}

放寬上限允許保留較窄操作cap，並不要求多下單。內部意圖是策略參數，每個股買賣意圖會分成整股／零股票；使用者上限管的是全部提交票單，包括未成交。每cap均比較8/10/13/15/20/25/30不超cap者，兩資金版獨立選擇；沒有144限制。199的20/25/30若相同，是最佳規則使用票單已不超20；80若放寬仍相同，是較窄15cap規則在本研究格較優，並非全部固定8意圖。不是全球最大值或四個全新選股核心的證明。

既有研究不能忽略：原SELL前收盤×1.0探針為219.64倍、MDD41.69%、2024+16.98%、既有2026+83.00%/MDD40.40%，高於本輪配票格216.28倍。BUY前收盤×1.0為154.13倍/MDD45.18%，固定25%ETF为81.97倍/MDD34.35%。它們的原program、逐日ledger及已通過驗證全部唯讀復用，見existing_probes_reused.csv和EXISTING_PROBE_REFERENCES.json；本輪沒有把這些舊探針納入新的cap參數格，也沒有重新跑其2026。不能稱216.28為目前全部研究成果的最大回報，亦不能把219.64寫成已完成SELL1.0在20/25/30cap的優化或全部成本敏感度。若唯一判準是10bps既有歷史最大複利，219.64仍是較高的已知參考，代價是比216.28更深的回撤與20.90%平均閒置（非活化現金成功）。

## 2＋3、4的取捨

{markdown(familytable,['家族','資金版','歷史倍數','最大回撤','年2024','年2026'])}

原基準199為199.57倍/MDD37.49%、80為80.47倍/MDD37.59%。原G比例1/.8/.5/0（NA=0）有降回撤效果，但大部分簡單趨勢、慢恢復和ETF切換犧牲過多複利。本轮G使用前一台股交易日ledger：原決策clock是09:00，保守lag確保更早盤前可知；這是「原G分級＋保守時序」而非原09:00策略完全複製。原兩波恢復來源未接入；g_price_staged是本輪新價格規則，不能冒稱原G恢復機制已驗證。

0050相同歷史帳務為4.8692倍、CAGR19.25%、MDD33.95%。完整與各候選公平KPI並列見kpi_comparison_historical.csv；逐年表見annual_all_historical.csv，0050逐年沿用原基準annual_returns.json。

結論：2＋3與4可改善2026的集中回吐，但這批所有風控家族2024仍輸0050的48.63%；沒有完成兩年同時修復。portfolio_staged的199版2026為+89.52%/MDD28.15%，歷史僅39.23倍；lowvol50為+143.05%/19.90%，歷史僅12.05倍，不能因已看過的2026較亮眼而推為長期最大投報定案。長期最大投報比較保留原C1核心、本輪配票候選與既有SELL1.0，不依2026挑低波動來替換。

1的結果：擴增配票有增加複利；風險期改SELL限價前日mark×.98並先賣，199原G/15cap/8意圖由166.37降到125.94倍，並沒有「更容易賣就一定更賺」。閒置資金也尚未改善：定案199約18.06–18.18%、80約30.29%，原版為17.96%/29.07%。風控通常增加風險期現金，不能把它稱為普遍活化閒置。199已交割可自由用與淨經濟現金仍是不同帳務欄位，不因應收款多就假定可以額外下BUY。

70倍在10bps最大投報主表達成；敏感度不是全部都達成。80定案25bps為54.81倍（5bps105.66倍）；19915cap為268.28/208.60/102.14倍，19920cap為261.58/216.28/98.35倍（5/10/25bps）。未把低成本假設冒稱實際券商費用。

market族以0050 MA60、20日跌幅/波動及60日回吐控制曝險。portfolio族加實際帳戶峰值回吐及影子C1價格20日相對弱勢；wallet族改用真實wallet20日報酬相對0050。影子價格只能用作前日已知的風險訊號，不是可成交target績效。staged每5個符合恢复條件的交易日增加25pp，惡化即降低；不需要回到舊NAV峰值才可試回75%。完整門檻與狀態機見risk_rules.py，無特定年份例外。

rotate25/50在C1相對弱且市場價格恢复時把25/50%目標配置0050；相對10日恢復連續5日後每次回切25pp。lowvol50另把原C1有效標的按20日逆波動重配、單股目標25%上限，多餘配置0050。固定單一wallet，未成交仍持有，沒有事後挑段拼接。切換往往減少C1最強年份的複利，因此不能僅看2024/2026的片段利益就推廣。

lowvol50的逆波動重配是持續設定（暖機後），ETF比例才依市場狀態切換；不是僅危機期改用低波動。其實際單股曝險仍可因漂移／賣單未成交超過25%目標，不把目標上限冒稱實際硬上限。

## 2026凍結後診斷

{markdown(fsel,['資金版','上限','2024報酬','2026報酬','最大回撤','平均閒置'])}

0050同期+76.73%、MDD15.36%；原199+75.31%/41.997%、原80+41.29%/37.07%。2026比較是單一年、fresh wallet，並非2017–2026累積。所有非G家族在FORWARD_DECLARATION先列後跑，沒有按2026挑新winner。原G缺2026序列，因此不把缺訊當GREEN，也不以全現金零回撤冒充G驗證；它的2026欄為缺資料。

## 滾動及執行驗證

rolling_comparison.csv列8個同wallet年度選擇路徑；每個2020–2025年只用2017至上一年末、所有13家族共同cap15/8意圖參考池選家族，然後各cap連續執行。NAV峰值、現金、持倉不因年度換參數重置。它驗證家族選擇的因果性，沒有獨立證明全期間調出的內部意圖數最佳。2017–2025已是研究資料，原C1也是研究期選出的，不能宣稱這些已知年份為全新OOS。

rolling_comparison的倍數/CAGR仍涵蓋整段2017–2025，包含2017–2019執行baseline的暖機；從2020才開始每年選家族。它不是NT$1,000,000在2020重新起跑的獨立六年績效。各年收益另存於rolling wallet的annual_returns.json。

wallet族在新帳戶不足21個prior NAV點時把own_return20設為0，而0050/影子價格有歷史暖機；這是已凍結的初始化假設，不是前20期已測得同窗20日wallet相對強弱。其後使用真實過去20交易期wallet回報；再進場和ETF回切仍使用影子價格/MA20及10日價格條件，不能說整套恢復來自真wallet。歷史最初60日市場暖機之前不啟用這些分支，2026fresh wallet則利用既有歷史price warmup。

risk_execution_diagnostics.csv與各exit_completion_diagnostics.csv列目標/實際曝險差、風險期SELL未成交、降曝險是否在目標放寬前達成，以及大盤上漲風險日相對基準的逐日報酬差總和。最後一項是描述性的反彈機會成本，非可直接追回的複利利益；未達減碼仍留帳上，不假設一天全撤。

成本/路徑敏感度、逐年報酬、CAGR/Sharpe/Calmar/波動/修復時間/交易數/換手/HHI/單股與top3集中度在CSV及各metrics.json；回撤修復的recovery_days是已修復事件最長曆日，未修復者另有unrecovered與longest_underwater_days，不把截止日當已修復。Sharpe無風險率0，波動252日年化。selected_profit_contributors.csv列前10獲利股的净profit與正profit貢獻，net比例可能超100%（其他股票虧損），不掩蓋妖股集中風險。

## 可重現與限制

先按run_research.py的stage23→4→1→rolling→freeze→publish，再run_diagnostic_2026.py，verify_parallel.py，analyse_results.py；完成case驗SHA後直接復用，不重跑。verify_parallel保留同一凍結獨立帳務重播實作，只並行未驗證wallet、每個PASS立即存checkpoint，已通過結果驗SHA復用；價格由主程式一次載入後傳給worker，worker不重開raw價格。DECLARATION_INITIAL與EXPANDED_BUDGETS保存本輪研究期擴格歷程；最後DECLARATION與FREEZE才是定案。所有輸出在本資料夾，來源唯讀。

published為最大投報定案完整逐日票單、成交、持倉、交割/現金/NAV；risk_ledgers為各風控／切換家族的同規則明細，forward為2026診斷，rolling為年度策略選擇與連續wallet。search保留有限格日帳與績效，sensitivity保留定案5/25bps與OLHC10bps；相同規則的寬cap復用同份明細。

199可用既有已成交且付款日前到期的應收款；不使用當日尚未成交計畫賣單作盤前買力。80只用已交割資金並保留既有應付款，兩者都是研究政策，不是銀行/券商10:00/11:00或帳戶預約買力認證。既有合成除權報酬單位、odd-lot OHLC代理、未認證容量與精確排隊、缺價carry、2026營收舊資料120日到期轉中性、凍結2025上市池均保留。費用為抽象每邊bps，不能宣稱已完整匹配實際手續費/賣出税。沒有借貸、外部補錢、未來財報營收或事後指定贏家。研究績效不能冒稱實盤績效。

來源與修正證據：G_SOURCE_REVIEW.md、FEATURE_FIX_IMPACT.json、REUSE_VALIDITY.md。源碼/基準identity、逐日基準等價与獨立帳務重播見REGRESSION.json與VERIFIED.json。報告不把缺口或不支持的成交細節當作停工門檻。
'''
    (OUT/'REPORT.md').write_text(report,encoding='utf-8')
    write(OUT/'ANALYSIS_COMPLETE.json',dict(selected=len(selected),families=len(families),forward_cases=len(forward),strategy_retuned_after2026=False))

if __name__=='__main__':main()
