"""Final descriptive analysis of frozen, verified records; no strategy changes."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent
sys.path.insert(0,str(OUT))
from run_study import read,write,sha,stamp
from run_forward import freeze_check

def table(headers,rows):
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|']+['|'+'|'.join(map(str,r))+'|' for r in rows])
def pct(x):return f'{100*x:.2f}%'
def num(x):return f'{x:.2f}'
def label(x):
    return ('盤前確認買力' if x['settings']['funding']=='preopen' else '已交割現金')+('＋局部風控' if x['settings']['risk'] else '最大投報')

def main():
    frozen=freeze_check();v=read(OUT/'VERIFIED.json');assert v['passed'] and v['ledger_count']==22
    pub=read(OUT/'PUBLISHED_ROWS.json');fw=read(OUT/'FORWARD_ROWS.json');allrows=read(OUT/'ALL_HISTORY_ROWS.json')
    pub.sort(key=lambda x:(x['settings']['funding'],bool(x['settings']['risk'])))
    benchmark=read(OUT/'BENCHMARK_HISTORY_REUSE.json');bf=read(OUT/'BENCHMARK_FORWARD_REUSE.json')
    records=[];annual=[];profit=[];cash=[];riskdiags=[]
    daily={x['name']:pd.read_csv(Path(x['folder'])/'daily_account.csv',float_precision='round_trip') for x in pub}
    baseline=next(x for x in read(OUT/'REUSE_CATALOG.json')['entries'] if abs(x['metric']['asset_multiple']-219.64492279621692)<1e-9)
    for x in pub:
        name=label(x);m=x['metrics'];f=Path(x['folder']);d=daily[x['name']]
        records.append(dict(strategy=name,name=x['name'],period='2017-2025',**m))
        a=read(f/'annual_returns.json');annual.extend(dict(strategy=name,year=y,return_=r) for y,r in a.items())
        attr=pd.read_csv(f/'stock_attribution.csv',dtype={'code':str});attr['strategy']=name;profit.extend(attr.head(10).to_dict('records'))
        prior=np.r_[1e6,d.nav[:-1]]
        cash.append(dict(strategy=name,net_cash_weight=m['idle_cash_fraction_mean'],bank_cash_preopen_weight=float(np.mean(d.bank_cash_preopen/prior)),
           confirmed_preopen_weight=m['mean_confirmed_buying_power_fraction'],primary_reserved_weight=float(np.mean(d.primary_buy_reservation/prior)),
           parking_reserved_weight=float(np.mean(d.parking_buy_reservation/prior)),unreserved_preopen_weight=m['mean_unreserved_buying_power_fraction'],
           settled_free_close_weight=float(np.mean(d.strict_settled_available/d.nav)),total0050weight_from_holdings=float(pd.read_csv(f/'holdings.csv.gz',dtype={'code':str}).query("code == '0050'").groupby('date').weight.sum().reindex(d.date,fill_value=0).mean()),
           parking_buy_days=int((d.parking_buy_reservation>0).sum()),parking_release_tickets=int(d.parking_sell_intents.sum()),
           stale_mark_peak_date=str(d.loc[(d.stale_mark_value/d.nav).idxmax(),'date']),stale_mark_peak_weight=m['stale_mark_fraction_max']))
        y=next(z for z in fw if z['settings']==x['settings']);records.append(dict(strategy=name,name=x['name'],period='2026-01-02..2026-10-12',**y['metrics']))
    records.append(dict(strategy='0050',period='2017-2025',**benchmark['metrics']));records.append(dict(strategy='0050',period='2026-01-02..2026-10-12',**bf['metrics']))
    ba=read(Path(benchmark['folder'])/'annual_returns.json');annual.extend(dict(strategy='0050',year=y,return_=r) for y,r in ba.items())
    pd.DataFrame(records).to_csv(OUT/'final_kpi_comparison.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_comparison.csv',index=False);pd.DataFrame(profit).to_csv(OUT/'profit_contributors.csv',index=False)
    pd.DataFrame(cash).to_csv(OUT/'cash_decomposition.csv',index=False)
    caprows=[]
    for mode in ['preopen','settled']:
        for cap in [15,20,25,30]:
            exact=[x for x in allrows if x['settings']['funding']==mode and x['settings']['cfg']['max_orders']==cap]
            best=max(exact,key=lambda x:x['metrics']['asset_multiple']);sel=next(x for x in frozen['selected'] if x['action_limit']==cap and x['settings']['funding']==mode)
            caprows.append(dict(funding=mode,allowance=cap,exact_cap_tested_configs=len(exact),exact_cap_best_multiple=best['metrics']['asset_multiple'],
                 exact_cap_best_max_submitted=best['metrics']['max_daily_orders'],exact_cap_best_name=best['name'],
                 retained_best_multiple=sel['metrics']['asset_multiple'],retained_operating_cap=sel['settings']['cfg']['max_orders'],retained_name=sel['name']))
    pd.DataFrame(caprows).to_csv(OUT/'action_limit_comparison.csv',index=False)
    for group,rows in [('historical',pub),('2026',fw)]:
        for x in rows:
            if not x['settings']['risk'] or x['settings']['bps']!=10 or x['settings']['path']!='OHLC':continue
            s=x['settings'];b=next(z for z in rows if z['settings']['funding']==s['funding'] and not z['settings']['risk'] and z['settings']['bps']==10 and z['settings']['path']=='OHLC')
            f=Path(x['folder']);d=pd.read_csv(f/'daily_account.csv');base=pd.read_csv(Path(b['folder'])/'daily_account.csv');r=pd.read_csv(f/'risk_daily.csv')
            active=r.risk_active.to_numpy(bool);ret=d.nav.to_numpy()/np.r_[1e6,d.nav[:-1]]-1;bret=base.nav.to_numpy()/np.r_[1e6,base.nav[:-1]]-1
            orders=pd.read_csv(f/'orders.csv.gz');sell=orders[(orders.side=='SELL')&orders.date.isin(r.loc[r.risk_active,'date'])]
            cap=r.risk_cap.to_numpy();up=np.flatnonzero(np.diff(np.r_[1.,cap])>1e-8)
            false_up=sum(any(cap[k]<cap[t]-1e-8 for k in range(t+1,min(t+6,len(cap)))) for t in up)
            market_up=r.market_recovery.to_numpy(bool)  # Also core-price-positive; narrower than all index rebounds.
            riskdiags.append(dict(period=group,strategy=label(x),risk_days=int(active.sum()),
               risk_sell_tickets=len(sell),risk_sell_unfilled=int((sell.status!='FILLED').sum()),
               mean_target_exposure=float(r.target_exposure.mean()),mean_actual_exposure=float(d.exposure.mean()),
               exposure_above_target10pct_days=int((d.exposure-r.target_exposure>.10).sum()),
               risk_price_recovery_days=int((active&market_up).sum()),
               sum_return_difference_on_risk_price_recovery_days=float(np.sum((ret-bret)[active&market_up])),
               missed_positive_baseline_sum=float(np.sum(np.maximum(bret-ret,0)[active&(bret>0)])),
               reentry_steps=len(up),reentry_reversed_within5sessions=int(false_up),
               missed_return_scope='descriptive daily-return differences;NOT counterfactual recoverable compound profit'))
    pd.DataFrame(riskdiags).to_csv(OUT/'risk_execution_diagnostics.csv',index=False)
    hist=[x for x in records if x['period']=='2017-2025'];forward=[x for x in records if x['period']!='2017-2025']
    sens=read(OUT/'SENSITIVITY_ROWS.json')
    st=[]
    for x in pub:
        if x['settings']['risk']:continue
        s=x['settings'];pool=[x]+[z for z in sens if z['settings']['funding']==s['funding']]
        st.append([label(x)]+[num(next(z['metrics']['asset_multiple'] for z in pool if z['settings']['bps']==bps and z['settings']['path']==path)) for bps,path in [(5,'OHLC'),(10,'OHLC'),(25,'OHLC'),(10,'OLHC')]])
    basepath=ROOT/'c1_corrected_20261013/history'
    st.append(['0050']+[num(read(basepath/f'benchmark0050_{b}bps'/'metrics.json')['asset_multiple']) for b in [5,10,25]]+['未另算；原buy&hold基準'])
    keytable=table(['策略','倍數','CAGR','最大回撤','波動率','Sharpe','Calmar'],[[x['strategy'],num(x['asset_multiple']),pct(x['cagr']),pct(x['max_drawdown']),pct(x['annualized_volatility']),num(x['sharpe']),num(x['calmar'])] for x in hist])
    yearcols=[label(x) for x in pub]+['0050'];ad=pd.DataFrame(annual).pivot(index='year',columns='strategy',values='return_')
    year_table=table(['年']+yearcols,[[y]+[pct(ad.loc[y,c]) for c in yearcols] for y in ad.index])
    forward_table=table(['策略','2026單年截至10/12','最大回撤','平均帳面現金'],[[x['strategy'],pct(x['total_return']),pct(x['max_drawdown']),pct(x['idle_cash_fraction_mean'])] for x in forward])
    cap_table=table(['資金政策','筆數上限','同cap測試設定數','同cap最佳倍數','該設定最多實際票','允許沿用窄cap最佳倍數'],[[x['funding'],x['allowance'],x['exact_cap_tested_configs'],num(x['exact_cap_best_multiple']),x['exact_cap_best_max_submitted'],num(x['retained_best_multiple'])] for x in caprows])
    cash_table=table(['策略','帳面淨現金','盤前确认買力','主買單預留','停泊買單預留','尚未預留買力','收盤已交割淨可用'],[[x['strategy']]+[pct(x[k]) for k in ['net_cash_weight','confirmed_preopen_weight','primary_reserved_weight','parking_reserved_weight','unreserved_preopen_weight','settled_free_close_weight']] for x in cash])
    activity=table(['策略','委託票','成交票','年化雙邊換手','平均現金','單股最高權重','top3最高權重','最長已修復曆日','最長水下曆日','截止仍有未修復'],[[x['strategy'],x['order_count'],x['trade_count'],num(x['turnover_annual']),pct(x['idle_cash_fraction_mean']),pct(x['max_single_weight']),pct(x['max_top3_weight']),x['recovery_days'],x['longest_underwater_days'],x['unrecovered']] for x in hist])
    ptable=table(['策略','股號','淨獲利NT$','占總淨利','占全部正獲利'],[[x['strategy'],x['code'],f"{x['net_pnl']:,.0f}",pct(x['share_net_profit']),pct(x['share_positive_profit'])] for x in profit if x['code'] in [z['code'] for z in profit if z['strategy']==x['strategy']][:3]])
    # Render standard plots from existing records; no calculation/search is changed.
    sys.path.insert(0,str(ROOT/'cache/plot_packages'))
    import os
    os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'cache/matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(11,7),sharex=True)
    paths=[('C1 preopen',daily[next(x['name'] for x in pub if x['settings']['funding']=='preopen' and not x['settings']['risk'])]),
           ('C1 preopen + local risk',daily[next(x['name'] for x in pub if x['settings']['funding']=='preopen' and x['settings']['risk'])]),
           ('C1 settled',daily[next(x['name'] for x in pub if x['settings']['funding']=='settled' and not x['settings']['risk'])]),
           ('0050',pd.read_csv(Path(benchmark['folder'])/'daily_account.csv'))]
    for name,d in paths:
        xx=pd.to_datetime(d.date);nav=d.nav.to_numpy();axes[0].plot(xx,nav/1e6,label=name);axes[1].plot(xx,100*(nav/np.maximum.accumulate(np.r_[1e6,nav])[1:]-1),label=name)
    axes[0].set_yscale('log');axes[0].set_ylabel('Asset multiple (log)');axes[0].legend();axes[1].set_ylabel('Drawdown (%)')
    for ax in axes:ax.grid(alpha=.25)
    fig.suptitle('2017-2025 research simulation | NT$1m | 10bps/side | OHLC');fig.tight_layout();fig.savefig(OUT/'historical_nav_drawdown.png',dpi=150);plt.close(fig)
    maxpre=next(x for x in pub if x['settings']['funding']=='preopen' and not x['settings']['risk']);m=maxpre['metrics']
    cost_table=table(['策略','5bps/OHLC','10bps/OHLC','25bps/OHLC','10bps/OLHC'],st)
    rolling=read(OUT/'ROLLING_ROWS.json');rolling_table=table(['資金政策','允許票數','連續帳戶倍數','最大回撤'],[[x['funding'],x['action_limit'],num(x['metrics']['asset_multiple']),pct(x['metrics']['max_drawdown'])] for x in sorted(rolling,key=lambda x:(x['funding'],x['action_limit']))])
    risk_table=table(['期間','風控版','風險日','風險日SELL未成交/總票','實際曝險超目標10pp日','再進場/5日反轉','漏掉正基準日報酬差總和'],[[x['period'],x['strategy'],x['risk_days'],f"{x['risk_sell_unfilled']}/{x['risk_sell_tickets']}",x['exposure_above_target10pct_days'],f"{x['reentry_steps']}/{x['reentry_reversed_within5sessions']}",pct(x['missed_positive_baseline_sum'])] for x in riskdiags])
    report=f'''# C1聯合執行、現金與局部風控研究：定案

完成本輪1＋2再3。以2017–2025總資產最大化選出的研究主線為盤前確認買力版 **287.25倍**；僅已交割現金版 **129.58倍**。均從NT$1,000,000起跑，2194交易日、每邊10bps、同一OHLC研究成交路徑。原SELL=前收219.64倍探針已納入，主線增加30.78%期末財富。它是本輪有限搜尋的最佳，沒有證明全策略空間最優。

局部風控盤前版219.65倍，最大回撤37.07%，相較主線42.98%改善5.91個百分點，期末財富犧牲23.53%。最大投報目標下保留287.25倍主線，風控版留作可明確選擇的取捨，不按2026結果重新選策略。

## 完成範圍與票數公平比較

544粗格、108精格、54現金、8局部風控階段案例，合併去重{len(allrows)}個歷史設定；精格及後兩階段使用歷史top seeds，均未以2026選參數。COARSE_JOBS等檔保存完整參數格。固定選股核心未重新搜尋；研究改的是價帶、意圖數、排序、誤差門檻、退出票價、現金停泊及壓力期覆蓋。

{cap_table}

「同cap」指程式的實際票數上限等於該值；每天不必用滿。允許≤上限的最終選擇可以沿用窄cap：本輪四組均選actual15cap。上限20/30的最佳設定實際最高16票，已跨過15；這些有被測試，並非所有組都固定8筆。更寬上限没有在本有限搜尋內勝過15設定，不能推導寬上限或不同選股核心永遠無效。各階段搜尋池與精格seed不同，因此同cap結果未必單調；允許沿用窄cap的公平最佳集合才單調。

主線preopen的8是選出的經濟意圖budget，實際整張/零股拆票最多15；settled選15經濟意圖、實際最多15票。未成交委託及ETF票一樣計入；持倉沒有15檔限制。完整設定在FREEZE.json，action_limit_comparison.csv給出各組獨立測試證據與最終復用關係。

## 2017–2025 KPI與逐年比較

{keytable}

{year_table}

{activity}

年化換手是所有BUY＋SELL成交額／當日盤前NAV的日值總和再除曆年長度；61.02是6102%的雙邊值。Sharpe無風險率0、波動252日年化。recovery_days只指已修復事件最長曆日；未修復事件在longest_underwater_days、unrecovered另列，不把截止當修復。完整事件日期在各drawdown_episodes.json。

![歷史淨值與回撤](historical_nav_drawdown.png)

## 現金活化：有執行改善，沒有完成低現金目標

{cash_table}

所有分母為相應NAV的逐日平均；盤前欄用priorNAV，收盤欄用當日NAV，故不應跨時点直接相减。盤前確認買力=主買單預留＋停泊買單預留＋尚未預留買力；預留額不可再次投資，當日未成交賣單不可當買力。

主線帳面淨現金22.06%，較219.64版20.90%**增加**，不是降低；尚未預留的確認買力3.06%，收盤已交割且扣應付款的可用現金4.52%。ETF停泊平均權重仅0.196%，171個交易日有停泊BUY委託，不能把高複利全部歸功於現金活化。未成交主買單占用預留，不能盤中撤單重分配；退出後資金時序也會形成現金。

相較219.64版，委託20901→19930、成交14813→13794，成交票減6.88%，但年化雙邊換手57.34→61.02，並未降低成交金額換手；手續成本隨路徑規模改變，不能只比絕對NT$费用。價格、排序、容忍帶與停泊合併優化的效果不是單一因子歸因。cash_decomposition.csv保存各政策盤前、收盤及ETF實際值，研究結果坦白保留未解決的閒置資金問題。

## 成本與成交路徑敏感度

{cost_table}

兩個最大投報版本25bps均在本模型超過70倍，settled僅71.67倍，安全幅度很薄。bps是既有抽象每邊成本，並非已完整匹配券商手續費、賣出稅與容量衝擊。OLHC改用低點先到的同一宣告路徑，並非真實逐筆紀錄。成本敏感度全是同凍結參數，未重選贏家。

## 集中度與主要獲利股票

{ptable}

盤前主線261檔正貢獻；top1占總淨利11.78%、top3占30.39%，占全部正獲利分別5.46%／14.08%。仍有單股最高52.19%、top3同時最高81.87%的曝險風險；不能因獲利來源多就稱低集中。股號與完整正/負貢獻、每日持倉、峰值權重都已交付。沒有事後將2330、2317、2454指定為持股或針對年份加規則。

## 凍結後的2026：單一年、已曝光診斷

FREEZE.json先保存（UTC {frozen['recorded_at']}），再保存FORWARD_DECLARATION，才讀2026價格。固定10種情境涵蓋4個最大投報/局部風控帳戶及兩主線成本/路徑敏感度。截止**2026-10-12**、186交易日，每個fresh NT$1,000,000，2025-12-31仅空持倉報價anchor，非2017–2026累計或繼承舊帳戶。

{forward_table}

新主線preopen＋80.29%略高於0050＋76.73%，但MDD41.41%仍遠差0050的15.36%；OLHC主線＋75.09%會落後0050，不能稱穩定勝出。舊219.64SELL版OHLC2026＋83.00%也高於新主線；本輪依歷史複利選主線，不按2026反選。settled新主線＋25.77%較舊80版＋41.29%惡化，證明歷史最佳不等於當年度最佳。

preopen局部風控2026＋84.27%、MDD33.87%，這項新假說改善2026保護但仍高回撤。2024主線21.53%、局部風控19.68%、settled16.68%、settled風控20.59%，均落後0050的48.63%，原先2024問題沒有全面解決。多年最高複利大部分仍來自2020／2021強勢段。

2026在以前研究已看過，這一輪封存只保證未用它選本輪參數，**不恢復全新樣本外身分**；沒有看結果後改算法。真正新驗證從凍結規則後、尚未看過的新交易資料开始，現有截止日後不得自行宣稱已有驗證。

## 風控與再進場執行診斷

風控正常時精確保留C1權重；壓力時才減码。price_light：市場低於MA60且20日跌逾5%，或自己的20日落後市場逾5%且事件回撤逾10%，曝險上限75%；市場60日回撤逾15%或自身回撤逾18%且相對弱勢，降至50%。新帳戶自身20期報酬不足21个priorNAV點時為未知。

再進場需市場/核心影子價格都站MA20、兩者10日報酬正，連續2次確認後增25百分點；此價格恢復**優先於**仍成立的慢市場與wallet弱勢條件，可能提早再進入風險尚高市場。滿曝險才重置事件峰值，未知訊號不當解除。正常停泊恢复，壓力期禁新增停泊；减码與再買都受同一帳戶、固定盤前票數、未成交與成本約束。影子价格只是因果訊號，非可交易績效。

risk_execution_diagnostics.csv列風險日SELL未成交、目標/實際曝險、再進場5交易日內被反轉的次数，以及在基準正報酬風險日漏掉的逐日報酬差總和。它是描述性機會成本，非可收回的複利收益；部分減碼未成交仍留在帳上，没有假设一天全撤。

{risk_table}

報酬差總和為逐日正差加總，會大於100%，不是某個帳戶跌掉同等百分比；也未扣除其他日因風控避免的損失。2026風險日/SELL含空持倉anchor（anchor無風險），平均曝險在該診斷CSV含anchor，單年KPI表已剔除anchor。

## 年度滚動檢驗

{rolling_table}

每年2020–2025只讀2017至上一年末的粗格前綴NAV選參數，年度切换沿用同一現金、未交割、持倉、峰值帳戶，沒有逐年重置本金。粗格544設定是事前指定；全樣本top seed的精格/現金/風控沒有放進滾動候選池，避免把未來篩出的池冒稱因果選擇。這項驗證不獨立證明287.25倍全樣本調優可泛化。

表中倍數/CAGR仍包含2017–2019固定baseline暖機，2020才選參數；不是2020重新以1m起跑的六年績效。2017–2025與C1核心都已研究過，也不能冒稱這些已知年份全新OOS。

## 資料、實盤限制與下一個改善方向

完全復用既有價格、PIT營收targets、公司事件與研究成交抽象。營收按既有available_at与120日有效期；2026沒有新營收vintage，舊資料失效轉中性；2025末上市池凍結。财報不新增未校准的訊號。不把未知G訊號當GREEN；本輪為價格局部風控，未重新建G資料。

合成除權報酬單位不等於已認證實際股數/現金股息入帳；曾有fractional殘留。缺價carry可能使估值與減碼滯後：主線2025-02-06缺當日有效收價持倉市值占NAV達91.82%，這是既有資料缺口／模型限制，不是已確認停牌。未用缺價的舊mark假装成交；仍需實盤确认事件權益、行情缺漏與broker預約買力。

preopen可用**以前已成交且不晚於本次付款日到期**的應收款，扣除既有应付後檢查所有後續日期無負餘額；不用今天未成交預計賣款。settled只用已交割銀行款扣全部待付款。這兩個是研究資金政策，日级T+2餘額PASS不代表銀行10:00前款項或券商預約額度已经认证；沒有借貸、外部補本金或盤中修改批次。

普通OHLC代理零股、精確排隊、整股/零股流動性及放大到上億元的可成交容量未獲資料支持，照用户允许方式列为假設，不為補raw data停工。**所有績效是研究模擬，不能冒稱實盤可實現。**

本輪已完成，沒有再啟動額外研究。下一個最有针对性的假说是讓未成交買單的預留事前分配更有效、降低52%單股峰值，并用少量中長週期信號減少2024强指數/弱C1错配；须另以2017–2025有限格測試，可能犧牲主線複利。單純更多票、長期低波替換或更強全程減碼已不足以兼顧目標，不承諾改後一定更好。

## 程式、重現與更新

RULES.md列兩種資金主線與局部風控完整規則及命令。先run_study --phase history（已完成identity复用）→run_finalize --phase rolling→freeze→run_study --phase publish→run_forward→verify_delivery→analyse_results；已完成結果按SHA复用，不重新搜尋或重播PASS帳戶。所有写入仅本目录，來源及Initial_Files全唯讀。

evaluate_frozen.py接受更新的panel、PIT targets、交割calendar，使用已凍結設定，不調參；input日期/股號必须显式绑定，输出新continuations子目录。可选fresh起始日期，或用完整2017起始資料按同一連續帳戶重播到新截止；它不會默默把新舊fresh wallet拼接。新資料仍須遵循原PIT語意，重播和成交是研究用途，不能直接當broker指令。

published含4个主線/風控完整orders、fills、holdings、daily_account、settlements、pending、annual、drawdown與stock attribution；forward含10情境同樣完整明細与单年metrics；rolling8个连续年度選擇帳戶。更寬上限同規則共用相同明細；LEDGER_INDEX.json指向每組。sensitivity為歷史6情境日帳／KPI，不冒稱有完整成交重播。

9個執行邊界＋5個更新輸入邊界測試PASS；3個旧default逐日等價锚點PASS；獨立数学帳務重播22個完整帳戶PASS，驗固定票数/整数股、预留买力、未来交割無赤字、价格路径/activation、费用、净值、归因、年度KPI；所有compact案例驗hash與日NAV指标，這部分未逐筆重播。VERIFY與manifest保留源身份；帳務PASS不等於broker/行情/容量認證。
'''
    (OUT/'REPORT.md').write_text(report,encoding='utf-8')
    rules='''# 已凍結C1規則與更新入口

完整機讀參數：FREEZE.json.selected／risk_references；action_limit=15/20/25/30均對應同funding最終actual15cap設定。不要將legacy cfg.funding_mode=contingent解讀成今日預計賣股融資；真正執行政策由外層settings.funding控制。

固定選股核心沿用C1_FIXED_RULE.json与原signals_cash.targets：m10/20/60動能係數0.5/0.35/0.15，基礎n6每日更新，營收i1_i2按available_at、120日fresh檢查，不fresh中性。price>=5、流動性>=20m、causal domestic universe500；股票與市場MA60、市场弱势目标95%；target rank buffer3固定保留top18旧target，权重score^0.75。实际持仓可超18，退出未成交及事件尾数照帐。

preopen最大投報：outer实际15票、最多8经济意图、BUY前收×0.99、一般SELL前收×1.005、原BUY误差2%NAV/SELL1%NAV，sell_first；退出target=0标的优先，exit SELL前收×1.0、退出误差0.2%NAV。已有正target且至少1研究单位持仓采用稳定误差门槛BUY3%/SELL1.5%，新进标的仍2%。预留主買單后，原target總曝險>=90%且0050無原target时，0050停泊上限20%NAV，保留2%NAV buffer，BUY前收×1.0；全部整数拆票后仅用已确认未预留买力，仍计入8意图/15票。主target资金需求足够时先出售所需停泊部位，这些计划卖款不预付本批BUY。

settled最大投報：outer实际15票、最多15经济意图、BUY前收×0.985、一般SELL×1.015、原误差2%/1%，sell_first，退出优先且exit SELL×0.99/退出误差0.2%。无ETF停车及额外stable_gate。

价格BUY向下、SELL向上舍入台股价格tick；优先拆整张1000与整数零股，实际全部票<=cap，多余票不提交。价带按tick取整，涨跌停采用昨收±10%研究边界，非已认证实际除权参考价。2017–2020-10-25零股盘后收盘代理，之后盘中零股自09:10合成时钟启用；队列/零股OHLC/容量为研究假设。每晨由昨收、旧仓和待交割决定一次整批；不得用当日OHLC、action或volume调整计划，事件/缺昨价只在成交层标STALE取消。

资金：SettlementBook T+2按包含春节交割专用日的calendar；preopen existing confirmed receivables arriving<=buydue minus liabilities, settled bank minus all pendingpayables。没有当日尚未成交SALE给买单融资。book逐一future due-day余额>=0；真实银行日内付款次序、券商preopen购买力仍待确认。

price_light参考：正常权重与上述规则相同，仅风险active才降曝险75%/50%；判据、2日确认、25百分点恢复与事件峰值重置见REPORT/LocalRisk代码与RISK_DESIGN_ASSUMPTIONS。未知wallet20不填0；价格恢复优先于慢风险，新ETF停泊风险期禁用。它不是最大複利定案。

重現命令（PowerShell，在AI選股根目錄）：

```powershell
$env:PYTHONPYCACHEPREFIX=Join-Path (Get-Location) 'research_output/cache/pycache'
python research_output/c1_execution_activation_20261014/run_study.py --phase history
python research_output/c1_execution_activation_20261014/run_finalize.py --phase rolling
python research_output/c1_execution_activation_20261014/run_finalize.py --phase freeze
python research_output/c1_execution_activation_20261014/run_study.py --phase publish
python research_output/c1_execution_activation_20261014/run_forward.py
python research_output/c1_execution_activation_20261014/verify_delivery.py
python research_output/c1_execution_activation_20261014/analyse_results.py
```

更新入口：evaluate_frozen.py --help。输入panel.npz包含codes,dates,open/high/low/close,volume,actions及原语意字段；targets.npz必须含targets,dates,codes，日期股号与panel绑定；calendar JSON含dates且覆盖末交易后两交割日。targets须由相同固定signal_config与available_at财报/营收历史产生，不可以今天公布值回填过去。全部新cache与calendar也必须放research_output。--start YYYY-MM-DD选择fresh账戶首交易日并保留前报价anchor；提供的panel没有前一報價列時明确拒絕，假日起日取首個較晚交易日；未指定则从整个panel开始连续模拟。完整再跑延长日期是更新simulation，不重新优化；输出到本轮continuations/新名称，拒绝覆写。

各完整明细csv.gz可由pandas.read_csv读取，股票code需dtype=str保留0050。指标命名/费用/停泊含义以REPORT和cash_decomposition为准。NEW输入分析结果在其metadata标独立验算pending，不冒称本轮已验证。
'''
    (OUT/'RULES.md').write_text(rules,encoding='utf-8')
    index=[]
    for group in ['selected','risk_references']:
        for x in frozen[group]:
            h=next(z for z in pub if z['name']==x['name']);f=next(z for z in fw if z['settings']==x['settings'])
            index.append(dict(group=group,funding=x['settings']['funding'],action_limit=x['action_limit'],actual_operating_cap=x['settings']['cfg']['max_orders'],setting_name=x['name'],historical_folder=h['folder'],forward_folder=f['folder']))
    write(OUT/'LEDGER_INDEX.json',index)
    write(OUT/'ANALYSIS_COMPLETE.json',dict(completed_at=stamp(),freeze_sha256=sha(OUT/'FREEZE.json'),verifier_sha256=sha(OUT/'VERIFIED.json'),
       selected_count=8,unique_selected=2,unique_risk_references=2,total_unique_history=len(allrows),retuning=False))

if __name__=='__main__':main()
