"""Small comparisons derived from published accounts; no strategy changes."""
from pathlib import Path
import json,math
import pandas as pd
R=Path(__file__).resolve().parents[1];D=R/'RESULTS/c1-integrate-preopen-jev-20261016'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
def table(header,rows):return '| '+' | '.join(header)+' |\n|'+ '|'.join(['---']*len(header))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def main():
    hist=read(D/'HISTORICAL.json');refs=read(D/'REFERENCES.json');val=read(D/'VALIDATION.json');freeze=read(D/'HISTORICAL_FREEZE.json');lookup={r['name']:r for r in refs+hist};k=pd.read_csv(D/'kpi_historical.csv').set_index('strategy');f=pd.read_csv(D/'kpi_2026_diagnostic.csv').set_index('strategy');cash=pd.read_csv(D/'cash_decomposition.csv').set_index('strategy');best=freeze['selected'];name=best['name']
    interactions=[];p3=lookup['P3']['multiple'];risk=lookup['RISK_probe']['multiple']
    for cap,cross in [('CAPITAL_quota6','risk_quota6'),('quota6_original','risk_quota6_original')]:
        expected=risk*lookup[cap]['multiple']/p3;actual=lookup[cross]['multiple'];interactions.append(dict(capital=cap,cross=cross,p3_multiple=p3,risk_multiple=risk,capital_multiple=lookup[cap]['multiple'],independent_multiplicative_expectation=expected,observed_multiple=actual,interaction_wealth_ratio=actual/expected-1))
    pd.DataFrame(interactions).to_csv(D/'interaction_matrix.csv',index=False)
    rebound=[]
    for row in [lookup['RISK_probe'],lookup['risk_quota6'],lookup[name]]+[r for r in val if r['period']=='2026']:
        period=row['period'];strategy=row.get('name','RISK_probe');base=lookup['P3'] if period=='historical' else next(r for r in read(R/'RESULTS/c1-p3-max-compound-annual-20261015/VALIDATION.json') if r['funding']=='preopen' and r['period']=='2026' and r['full'])
        folder=R/row['folder'];bd=R/base['folder'];c=pd.read_csv(folder/'controller_daily.csv').set_index('date');bc=pd.read_csv(bd/'controller_daily.csv').set_index('date');a=pd.read_csv(folder/'daily_account.csv').set_index('date');b=pd.read_csv(bd/'daily_account.csv').set_index('date');m=pd.read_csv(R/'RESULTS/c1_execution_activation_20261014/ledgers/benchmark'/period/'daily_account.csv').set_index('date')
        reduced=(c.target_exposure<bc.target_exposure-1e-8).reindex(a.index,fill_value=False);market_up=(m.nav/m.nav.shift(1).fillna(1e6)-1>0).reindex(a.index,fill_value=False);mask=reduced&market_up;delta=(a.nav/a.nav.shift(1).fillna(1e6)-1)-(b.nav/b.nav.shift(1).fillna(1e6)-1)
        rebound.append(dict(strategy=strategy,period=period,reduced_target_days=int(reduced.sum()),market_up_reduced_days=int(mask.sum()),daily_return_difference_sum=float(delta[mask].sum())))
    pd.DataFrame(rebound).to_csv(D/'rebound_diagnostics.csv',index=False)
    names=['P3','RISK_full','RISK_probe','CAPITAL_quota6','parking_off','expanded_original','quota6_original','quota6_off','risk_latched','risk_quota6',name,'prefix','0050']
    rows=[[n,f"{k.loc[n,'asset_multiple']:.6f}",f"{100*k.loc[n,'cagr']:.2f}%",int(k.loc[n,'wins']),f"{100*k.loc[n,'max_drawdown']:.2f}%",f"{100*k.loc[n,'idle_cash_fraction_mean']:.2f}%"] for n in names]
    a=pd.read_csv(D/'annual_comparison.csv');annual=a.pivot(index='year',columns='strategy',values='return_');anames=['P3','RISK_probe','CAPITAL_quota6',name,'prefix','0050'];yearrows=[[y]+[f'{100*annual.loc[y,n]:.2f}%' for n in anames] for y in annual.index]
    contribution=pd.read_csv(D/'top_profit_contributors.csv',dtype={'code':str});contribution=contribution[contribution.strategy==name].head(5)
    contribrows=[[v.code,f'{v.net_pnl:,.0f}',f'{100*v.share_net_profit:.2f}%',f'{100*v.share_positive_profit:.2f}%'] for v in contribution.itertuples()]
    forwardrows=[[n,f"{100*f.loc[n+'_2026','total_return']:.4f}%",f"{100*f.loc[n+'_2026','max_drawdown']:.2f}%"] for n in ['P3','RISK_probe','CAPITAL_quota6','risk_quota6',name,'0050']]
    sens=pd.read_csv(D/'cost_path_sensitivity.csv');sensrows=[[int(v.bps),v.path,f'{v.multiple:.6f}',int(v.wins)] for v in sens.itertuples()]
    selected=k.loc[name];newfiles=list((D/'ledgers').rglob('*'));size=sum(p.stat().st_size for p in newfiles if p.is_file());files=sum(p.is_file() for p in newfiles)
    j=read(D/'JEV_LIVE.json')['route']['jev'];selected_rebound=next(v for v in rebound if v['strategy']==name and v['period']=='historical')
    lines=['# C1 preopen有限整合與Jev自動選路',
      f"最佳新增研究候選：**{best['multiple']:.6f}倍、CAGR {100*selected.cagr:.2f}%、2017–2025九年均嚴格勝0050**。相較P3最終資產+{100*(best['multiple']/p3-1):.2f}%，相較RISK probe +{100*(best['multiple']/risk-1):.2f}%。最佳規則為P3＋個股轉弱退出／漸進恢復＋quota6票位，**保留原parking gate**。原Champion及所有舊FREEZE保持；2026診斷沒有證明泛化改善。",
      '## 共同口徑與規則',
      'NT$1m、2017–2025連續帳戶（2194交易日）、主成本每邊10bps、既有OHLC代理與同來源hash。只優化preopen；settled原RISK243.049974倍僅歷史參照，沒有新settled搜尋。每日盤前一次決策、實際委託含未成交／ETF／整零拆票最多15；內部8個意圖是原策略選擇，quota版本先擴意圖、再按15實際票排程，非持倉上限。最高實際持有70個股號含殘留及合成單位。',
      'P3精確規則沿用MODEL/c1_p3_annual_20261015/strategies.json：核心與240日n6、5日更新長週期袖套，核心60日相對0050弱於-5pp且市場MA60允許時長週期75%；恢復須核心20日相對轉正且高於MA20連續3已知觀察，再每次減長週期25pp。沒有年份或贏家白名單。',
      '新增RISK：只讀前一交易日，個股20日相對0050<-15pp且低MA20，該股目標乘0，釋放現金；價格>=MA20且5日相對0050>0連續3已知觀察恢復25%，再每3次確認增加25%至100%；未知不恢復，0050不套個股退出。與P3同一Controller串接。',
      '新增Planner：先從既有確認買力做ranked_cash預留，與原相同價格、股數、拒單、T+2規則；有已獲資金BUY時，先排最多6個實際SELL child tickets，再BUY，再餘SELL；沒有可買股數時SELL可用全15票。停泊仍受原政策、未預留款／buffer／ETF20%等條件，最佳恢復原len(primary)<8 gate，非看盤後臨時加單。',
      '## 歷史全部候選與負例',table(['設定','倍數','CAGR','勝0050年數','MDD','平均經濟現金'],rows),
      'risk_latched為永久禁止已觸弱股恢復的負控制，僅2.599807倍／4勝、平均89.14%現金；不列可選策略。它說明撤出必須有再進場，並不把與probe的整段財富差當可相加的單一來源。RISK_full同一退出門檻、3次確認後一次恢復100%，464.749249倍；probe492.827168倍，顯示漸進恢復在此共同樣本有用。',
      table(['年']+anames,yearrows),
      '## 票位／停泊消融與交互',
      'P3→expanded_original（只擴可排意圖、保留原parking gate）464.457499→464.352536；再加quota6重排為464.701325，純票位在此口徑的增益很小。把parking gate改成擴大後的意圖數才到舊CAPITAL480.836293。quota6_off完整daily/orders/fills/holdings與舊quota6逐值一致，確認舊quota6此樣本實際沒有停泊交易；不能把它全解釋成更快退出或現金活化。P3直接關停泊反降463.378352，停泊效應依執行互動，不能通用地說關掉更好。',
      'RISK×quota6為504.371052倍；RISK×quota6＋原parking gate為514.436168倍。以乘法獨立假設RISK×CAPITAL/P3作對照，前者預期510.206401、實測低1.14%；後者預期493.085888、實測高4.33%。這是完整共同帳戶的條件式交互差，不是可以相加的獨立alpha或唯一因果貢獻比例。[交互矩陣](interaction_matrix.csv)保留數值。',
      'RISK×SELECT、CAPITAL×SELECT未測：原六個價格新增均未超P3；同時額外entry確認可能重複延後恢復，沒有正證據值得擴網格。只做預宣告兩個RISK×CAPITAL，未重掃696格／44舊case，未拼接年度冠軍。',
      '## 成本、前綴與2026',table(['每邊bps','路徑','倍數','勝0050年數'],sensrows),
      '前綴採2017–2019固定P3冷啟動，2020起僅前一年底以前完成年度的逐年勝數／複利選擇，所有Controller狀態按同一實際帳戶逐日更新，一次simulate持續持倉、現金及未交割，不逐年重設本金。結果476.510476倍／CAGR98.54%／9勝。固定P3本身與研究族來自全歷史，家族形成及冷啟動回看偏誤仍在；這是條件式前綴壓力檢驗，**不是純OOS或前瞻保證**。[FREEZE](HISTORICAL_FREEZE.json)綁全部前綴選擇與分數。',
      table(['2026單年至10/12','報酬','MDD'],forwardrows),
      '2026為186交易日、fresh1m單年帳戶，與2017起複利倍數分開。最佳歷史候選+64.5827%仍輸P3與0050；另一組交互+66.7232%較高，也沒有因此換歷史winner。2026早已曝光，新規則凍結後只診斷，不恢復成全新留樣。新未見觀察=0；未抓新價格、未啟動FORWARD.2～.5。[UNSEEN_IDENTITY](UNSEEN_IDENTITY.json)綁規則與10/12已見邊界，後續遵守P4 PROSPECTIVE。',
      '## 現金、退出與反彈代價',
      f"最佳平均經濟現金22.0520%，P3為21.2460%、RISK probe22.1460%；本輪**未完成降低P3閒置資金**。最佳未預留買力平均4.7905%前日NAV、主要單預留16.8964%、parking預留0.3921%。經濟現金用當日NAV，各盤前成分用前日NAV，不能把比例直接當同一分母相減。[cash_decomposition](cash_decomposition.csv)分銀行／應收／應付／確認／主要／停泊／未預留。",
      f"最佳相對P3目標降低的日數{selected_rebound['reduced_target_days']}，其中0050上漲{selected_rebound['market_up_reduced_days']}日，該日帳戶收益差算術合計{100*selected_rebound['daily_return_difference_sum']:.2f}pp；僅描述錯過反彈機會成本，不能當可收回的複利。不是用全universe blocked旗標充當實際減碼。[rebound_diagnostics](rebound_diagnostics.csv)含兩組2026；[execution_diagnostics](execution_diagnostics.csv)列待退出零目標庫存／追蹤／未排／SELL未成，未把所有SELL都冒稱風險退出。",
      '## 集中與估值限制',
      f"最佳單股最高權重{100*selected.max_single_weight:.2f}%、前三最高{100*selected.max_top3_weight:.2f}%；第一淨獲利股占總淨利{100*selected.top1_net_profit_share:.2f}%、前三{100*selected.top3_net_profit_share:.2f}%（前三占正獲利22.27%，分母不同）。集中仍高，MDD／集中按指示只報告、不改成選優門檻；未事後剔除贏家。",
      table(['股號','淨獲利NT$','占總淨利','占正獲利'],contribrows),
      '全KPI在[kpi_historical](kpi_historical.csv)：波動、Sharpe（rf0／252日）、Calmar、交易／換手、修復及未修復旗標、曝險、費用與集中；[top_profit_contributors](top_profit_contributors.csv)每組前十，完整逐股在各wallet stock_attribution.csv。最佳recovery_days435且unrecovered=true，不能把435日描述為最深回撤已完全修復；完整episodes保留。',
      '共同carry估值限制仍重大：[stale_valuation_diagnostic](stale_valuation_diagnostic.csv)最佳在2023-05-25缺價carry價值達NAV92.1649%，>20%共2日、>50%共1日；P3同日92.1345%，故不是新增規則獨有。最大carry價值約145.05m。合成公司行動單位／缺價價格不能當可成交真實股數／權利入帳證明；持倉70亦含殘留。未因本輪補新raw或暗改舊估值，數值應理解為共同代理下研究比較，不能外推資產規模與容量。',
      '## 盤前買力與PIT尚未實盤認證',
      '帳務從不使用當天未成交SELL作當批BUY信用，BUY先用既有已確認買力預留；同日已成交買賣T+2淨額交割，與券商盤前承認未交割應收款作買力、交割銀行10點可用時點，是三個不同問題。preopen研究把既有應收／應付及其交割期限計入投影可用額；券商能否在預約下單／開盤觸價前承認該額尚未完全證實。若券商只承認當時銀行餘額、收款晚於扣款／保留、款項變更或拒單，模型的preopen買單可能被拒或須另備款；不能以同日淨額規則證明預約單已獲買力核准。未啟動券商LIVE，沒有把settled差當券商可用性證據。',
      '財務來源PIT限制沿用[上輪PIT_AUDIT](../c1-forward-risk-capital-select-20261016/PIT_AUDIT.md)：available_at代理／公告時分／供應商第一版vintage未全面認證；現有註冊cache無逐股freshness，2026沿用來源舊營收且4/11後stale。新規則只使用前收已知價格特徵；未知不恢復。沒有倒填2026營收、假稱已測新的財報有效期。OHLC／OLHC、零股proxy、公司行動、銀行日內／容量仍是研究假設，不是實盤績效。',
      '## 重現、測試、Jev與成本',
      '```powershell\npython CODE/replay_c1_integrate.py --period historical\npython CODE/replay_c1_integrate.py --period 2026\npython CODE/replay_c1_integrate.py --period historical --bps 25\npython tools/verify_integrate.py\npython tools/run_tests.py\npython tools/verify_package.py\n```',
      '可攜入口先按原source/receipt讀已發布帳戶、simulations_run=0；新來源必須用獨立--input-manifest，輸出仍DATA/local，原registry不改。研究入口CODE/c1_integrate_20261016/integrate_study.py --phase historical/validate按精確身份續算。首次parking_off已完成simulation後，scorer名稱p4未定義；只修後處理frcs.p4，AST核去除復用段後與原運算相同，從已存wallet補原receipt，不重跑。RECOVERY_SOURCE／RECOVERY保留版本與原EXECUTION，不隱藏失敗。',
      f"交付13新wallet（10完整、3成本路徑compact）、24,506日列；4歷史基準與原診斷／0050按原SHA引用，沒有複製舊完整帳戶。新帳戶檔案{files}件、{size/1024**2:.2f}MiB；既有feature／long-target cache復用，新任務無新增特徵cache。單一Writer／計算者，helper=0。root token與宿主model/effort缺回執均UNKNOWN，沒有宣稱節省百分比；本任務CI次數與exact SHA見TASK。",
      f"Jev現況反例已存JEV_BEFORE；修tools/dispatch.py既有入口，只有policy啟用、multiple legal options、無固定profile、材料介面/帳務變更或明示不確定才自動建Adapter；task kind本身、普通read/status不觸發。已傳adviser／--jev保持明示路徑，固定profile／唯一選項跳過。只可建議eligible，不提升權限或開Astra/Max/Pro；失敗不重試並保留確定性profile。真實正常入口**不加--jev**觸發一次，認證/Choice schema成功，{j['model']}建議{j['choice']}、confidence{j['confidence']}、{j['usage']['input_tokens']} input/{j['usage']['output_tokens']} output、{j['latency_ms']:.0f}ms；既有gitignored local_file唯讀loader，15秒上限，未記錄key、未新增CI secret。模型建議與實際host UNKNOWN分開；未選Agent數量。",
      'Jev API契約核[官方API](https://docs.typesafe.ai/api)、[Choice](https://docs.typesafe.ai/primitives/choice)、[routing模式](https://docs.typesafe.ai/patterns/intent-routing)；只傳精簡任務摘要與兩個合法profile，沒有輸入股票／完整帳戶。測試涵蓋auto、skip、explicit、合法選項、失敗fallback、secret排除與單次呼叫；最終全測試／帳務／package／exact-SHA CI證據見TASK、VERIFIED及JOB_STATE。',
      'INTEGRATE.1～.5完成後停止：最佳只是新歷史研究候選，原Champion／FREEZE不變；2026、集中與現金未改善的負結論保留，不自動啟動新Job、FORWARD或LIVE。']
    (D/'REPORT.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    print('REPORT SAVED')
if __name__=='__main__':main()
