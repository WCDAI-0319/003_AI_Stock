"""Concise cost-pressure report from fixed published wallets only."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'RESULTS/c1-preopen-35bps-candidates-20261016'
def table(headers,rows):return '| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
def main():
    cost=pd.read_csv(D/'cost_comparison.csv');hist=pd.read_csv(D/'kpi_historical_35bps.csv').set_index('name');forward=pd.read_csv(D/'kpi_2026_diagnostic.csv').set_index('name');annual=pd.read_csv(D/'annual_comparison.csv');freeze=json.loads((D/'HISTORICAL_FREEZE.json').read_text(encoding='utf-8'));names=[r['name'] for r in freeze['rank_vs_0050_35']['all']]
    costrows=[]
    for name in names:
        r=cost[cost.name==name].iloc[0];costrows.append([name,f'{r.multiple_10bps:.6f}',f'{r.multiple_25bps:.6f}' if pd.notna(r.multiple_25bps) else '未計算',f'{r.multiple_35bps:.6f}',f'{100*r.cagr_35bps:.2f}%',f'{int(r.wins_vs_0050_35bps)}/9',f'{int(r.wins_vs_original_0050_10bps)}/9',f'{100*r.wealth_change_35_vs10:.2f}%',f'{int(r.rank_10bps)}→{int(r.rank_35bps)}'])
    yearly=annual.pivot(index='year',columns='name',values='return_35bps');yearrows=[[y]+[f'{100*yearly.loc[y,n]:.4f}%' for n in names+['0050']] for y in yearly.index]
    forwardrows=[[name,f'{100*forward.loc[name,"return_10bps"]:.4f}%',f'{100*forward.loc[name,"return_35bps"]:.4f}%',f'{100*forward.loc[name,"excess_vs_0050_35bps"]:.4f}pp',f'{100*forward.loc[name,"max_drawdown"]:.2f}%'] for name in names+['0050']]
    kpirows=[[n,f'{100*hist.loc[n,"max_drawdown"]:.2f}%',f'{hist.loc[n,"turnover_annual"]:.3f}',int(hist.loc[n,'trade_count']),int(hist.loc[n,'order_count']),f'{hist.loc[n,"fees_paid"]:,.0f}',f'{100*hist.loc[n,"idle_cash_fraction_mean"]:.2f}%'] for n in names+['0050']]
    best=names[0];a25=annual[annual.year==2025].set_index('name');index=json.loads((D/'LEDGER_INDEX.json').read_text(encoding='utf-8'));references=json.loads((D/'REUSED_REFERENCES.json').read_text(encoding='utf-8'));pathrows=[]
    for n in names:
        new=next(r for r in index if r['name']==n and r['period']=='historical');old=next(r for r in references if r['name']==n and r['period']=='historical' and r['bps']==10)
        no=pd.read_csv(ROOT/new['folder']/'orders.csv.gz');oo=pd.read_csv(ROOT/old['folder']/'orders.csv.gz');cols=['date','code','side','venue','quantity','limit_price','status'];equal=no[cols].equals(oo[cols])
        pathrows.append(dict(name=n,orders10=len(oo),orders35=len(no),fills10=old['metrics']['trade_count'],fills35=int(hist.loc[n,'trade_count']),identical_order_path=equal))
    pd.DataFrame(pathrows).to_csv(D/'execution_path_changes.csv',index=False)
    lines=['# Preopen五固定候選：35bps保守成本壓力',
      '**35bps下沒有符合「2017–2025九年每年嚴格勝0050」的候選；五套都8/9，均在2025落後。** 這個結論對「0050同35bps」與「原0050 10bps」兩種基準都相同。合格待選名單為空，不改門檻、策略或Champion。最高倍數失敗案例是risk_quota6（非原parking gate）151.591241倍／CAGR74.80%；原10bps最高risk_quota6_original在35bps為141.551414倍，參考排名反轉。',
      '## 成本與固定身份',
      '本金NT$1m、2017–2025連續2194交易日、preopen確認買力、T+2、OHLC、整零股／ETF／未成交共15實際票。五套從原MODEL／精確parent receipt讀取；settings、baseline recipe、舊程式及資料hash逐一綁定，沒有文字重建規則或參數搜尋。相同PIT／特徵／長目標cache共享，原10/25結果按hash復用。',
      '**單邊35bps＝買0.0035、賣0.0035；一買一賣合計70bps為近似往返摩擦。** 這是含手續費、證交稅、滑價的對稱總成本代理，不再加第二層稅費，也不當成富邦實際非對稱費率。成本直接進每張委託預留／股數／成交費用，不能拿舊淨值等比扣除推估；12新wallet的所有fills已核fee=notional×0.0035，無重複稅費。',
      '## 固定五候選與參考排序（全不合格）',table(['候選','10bps倍數','25bps倍數','35bps倍數','35bps CAGR','勝0050/35','勝原0050/10','期末資產衰減','排名10→35'],costrows),
      'risk_quota6的25bps之前沒有完整相同case；依本輪僅新算35bps的授權保留「未計算」，沒有補跑或插值。故25bps不能宣稱五候選完整排序。所有10bps均9/9，35bps均8/9；成本是唯一新情境，沒有用2026替換候選。',
      '## 0050公平比較與逐年結果',
      '0050用相同現行engine_activation、35bps、preopen／T+2／15票／OHLC與原已鎖定benchmark config重播，目標僅0050=100%、無風險Controller或停泊。35bps歷史4.856906倍／CAGR19.22%；原10bps基準4.869165倍保持原已發布身份。0050新35使用五策略共同現行engine，原10是舊benchmark來源身份，兩者分列，不冒稱另重跑10bps或把不同勝率混成一項。逐年CSV同時保留這兩個benchmark及各自超額。',
      table(['年']+names+['0050/35bps'],yearrows),
      f"2025同35bps的0050為{100*a25.loc['0050','return_35bps']:.4f}%，{best}為{100*a25.loc[best,'return_35bps']:.4f}%，差{100*a25.loc[best,'excess_vs_0050_35bps']:.4f}pp；原parking gate版本{100*a25.loc['risk_quota6_original','return_35bps']:.4f}%。其他八年仍各自超越兩個0050基準。[annual_comparison](annual_comparison.csv)含原10bps年報酬及成本前後變化，完整年度差異可核對。",
      '## 費用、成交與現金',table(['候選','35bps MDD','年化gross換手','成交票','委託票','累計費用NT$','平均現金'],kpirows),
      '高週轉候選每年gross換手約55～56倍（買賣合計），0050約0.111倍，因此長期對費率更敏感。逐候選35bps期末資產較10bps減少69.94%～72.48%，0050新35相較原10約低0.25%，但原10是較早engine身份，此跨版本差不單獨認定全由費率造成；五候選對0050的35bps比較則使用同engine。總費用是各自變動淨值路徑下的NT$金額，不能拿不同資產路徑直接推單位費率。',
      '[execution_path_changes](execution_path_changes.csv)核五套10/35訂單路徑皆不同，成交／委託數、取整／預留與後續持倉隨成本改變；這是完整實算結果，沒有使用149倍或線性外推。MDD僅報，不作篩選。完整Sharpe／Calmar／波動／修復與未修復旗標、集中／股票歸因／曝險及日帳在kpi_historical_35bps與各wallet；現金各成分見cash_decomposition，沒有把經濟現金當銀行已交割現金。',
      '## 2026已曝光單年診斷',table(['候選','原10bps報酬','新35bps報酬','相對0050/35bps','35bps MDD'],forwardrows),
      '先保存HISTORICAL_FREEZE（forward_loaded=false，合格名單為空與參考排名已固定），才計算2026-01-02～10/12、186交易日、fresh1m單年帳戶。0050同35bps為+76.2916%；五套均落後，P3最高+53.2088%，歷史最高倍數失敗案例risk_quota6為+50.2106%。不按2026改策略／排名、宣稱新OOS或把單年與2017起倍數混算。未見新觀察=0。',
      '## 假設、重現與交付',
      '沿用已揭露PIT available_at代理／公告時分與供應商首版vintage未認證、2026營收來源未全面更新、公司行動合成單位、缺價carry／零股OHLC／容量限制。原整合研究缺價carry曾單日約92%NAV，不能把代理估值當可成交真實股款。盤前BUY只預留既有確認買力，不預支當日未成交SELL；同日已成交買賣T+2淨額不能證明券商預約單／未交割應收／銀行10點日內可用均支援，券商買力未完全認證仍在。研究結果不是實盤績效，本輪未啟動LIVE或補raw。',
      '```powershell\npython CODE/run_c1_cost35.py --name risk_quota6 --period historical\npython CODE/run_c1_cost35.py --name P3 --period 2026\npython tools/verify_cost35.py\npython tools/run_tests.py\npython tools/verify_package.py\n```',
      '可攜入口先核已發布source/receipt，精確設定REUSE_PUBLISHED、simulations_run=0；全矩陣來源入口CODE/c1_cost35_20261016/study_cost.py --phase historical/2026，已有相同receipt復用、不覆寫。DECLARATION綁五個parent；HISTORICAL_FREEZE保存歷史兩種benchmark排名，best均null，best_failed明列risk_quota6。LEDGER_INDEX交付12新完整帳戶（6歷史／6已曝光2026），14,280日列；16份10／25原結果／benchmark按hash引用，未複製舊完整wallet。',
      '單一原Writer／計算者、helper0；固定流程SOL_HIGH，Jev本輪跳過（API0／credential讀取0）。實際宿主模型／effort／root token UNKNOWN，沒有為展示再呼叫Jev或偽造節省率。最小合成／完整帳務／來源／PIT／package與exact-SHA CI結果見TASK／VERIFIED／JOB_STATE。完成後停止：無35bps合格推薦、不換Champion或舊FREEZE、不啟動FORWARD.2～.5／LIVE／C2／C3或下一Job。']
    (D/'REPORT.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8',newline='\n');print('COST35 REPORT SAVED')
if __name__=='__main__':main()
