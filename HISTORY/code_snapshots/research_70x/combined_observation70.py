"""Metrics only: append locked history and already-exposed continuation NAV.

No simulation, parameter selection, target changes or period-target substitution.
"""
import json
import sys
from pathlib import Path
import pandas as pd
import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
sys.path.insert(0,str(ROOT/'src'))
from engine import performance
from data import sha, write_json
from report import table


def main():
    verified=json.loads((OUT/'VERIFIED70.json').read_text())
    assert verified['accounting_passed'] and verified['ledger_sets_checked']==36
    rows=[]
    for label in ['Candidate1','Candidate2','Candidate3','0050']:
        for bps in [5,10,25]:
            hp=OUT/'history'/label/f'cost_{bps}bps'
            fp=OUT/'forward/continuation'/label/f'cost_{bps}bps'
            h=pd.read_csv(hp/'daily_account.csv'); f=pd.read_csv(fp/'daily_account.csv')
            assert str(h.date.iloc[-1])<str(f.date.iloc[0])
            d=pd.concat([h,f],ignore_index=True)
            m=performance(d.date,d.nav,1_000_000)
            years=m['elapsed_calendar_days']/365.25
            m.update(order_count=int(d.order_count.sum()),trade_count=int(d.fill_count.sum()),
                max_daily_orders=int(d.order_count.max()),max_holdings=int(d.holding_count.max()),
                turnover_gross=float(d.turnover.sum()),turnover_annual=float(d.turnover.sum()/years),
                fees_paid=float(d.fees.sum()),mean_exposure=float(d.exposure.mean()),
                max_single_weight=float(d.concentration.max()),max_top3_weight=float(d.top3_weight.max()),
                mean_hhi=float(d.hhi.mean()))
            a=pd.concat([pd.read_csv(x/'stock_attribution.csv',dtype={'code':str})
                         for x in [hp,fp]]).groupby('code',as_index=False).net_pnl.sum()
            a=a.sort_values('net_pnl',ascending=False).reset_index(drop=True)
            positive=float(a.loc[a.net_pnl>0,'net_pnl'].sum()); net=float(a.net_pnl.sum())
            assert abs(net-(d.nav.iloc[-1]-1_000_000))<.01
            a['share_positive_profit']=a.net_pnl.clip(lower=0)/positive
            a['share_net_profit']=a.net_pnl/net
            m.update(top1_positive_profit_share=float(a.head(1).net_pnl.clip(lower=0).sum()/positive),
                     top3_positive_profit_share=float(a.head(3).net_pnl.clip(lower=0).sum()/positive),
                     positive_contributors=int((a.net_pnl>0).sum()))
            folder=OUT/'combined_observation'/label/f'cost_{bps}bps'
            folder.mkdir(parents=True,exist_ok=True)
            d['daily_return']=np.r_[d.nav.iloc[0]/1_000_000-1,d.nav.to_numpy()[1:]/d.nav.to_numpy()[:-1]-1]
            d['drawdown']=d.nav/np.maximum.accumulate(np.r_[1_000_000,d.nav.to_numpy()])[1:]-1
            d.to_csv(folder/'daily_account.csv',index=False)
            a.to_csv(folder/'stock_attribution.csv',index=False)
            write_json(folder/'metrics.json',m)
            write_json(folder/'provenance.json',dict(
                historical_daily_sha256=sha(hp/'daily_account.csv'),
                exposed_continuation_daily_sha256=sha(fp/'daily_account.csv'),
                selection_freeze_sha256=sha(OUT/'FREEZE70.json'),
                metrics_only_no_replay=True,used_for_selection=False,
                original_2017_2025_target_met=verified['target_met'],
                extended_observation_above70=m['asset_multiple']>=70,
                virgin_holdout=False))
            rows.append(dict(candidate=label,cost_bps=bps,start_date=str(d.date.iloc[0]),
                             end_date=str(d.date.iloc[-1]),**{k:v for k,v in m.items()
                             if k not in ['annual_returns','drawdown_episodes']}))
    frame=pd.DataFrame(rows)
    frame.to_csv(OUT/'combined_observation/kpi_comparison.csv',index=False)
    main_cost=frame[frame.cost_bps==10]
    display=main_cost[['candidate','asset_multiple','cagr','max_drawdown','max_single_weight',
                       'top1_positive_profit_share','top3_positive_profit_share']]
    pct=lambda x:f'{x*100:.2f}%'
    content=['# 2017–2026/10/12 接續觀察（追加期間，非原研究期達標）',
      '這是已凍結規則的2017–2025台帳接續已接觸2026模擬，僅串接淨值與歸因、重算指標，沒有新增回測、調參或改策略。',
      f"原2017–2025 Candidate1為{verified['achieved_asset_multiple']:.6f}倍，70倍目標仍未達；延伸到2026/10/12的觀察另列，不能用它代替原研究期。",
      table(display,dict(asset_multiple=lambda x:f'{x:.4f}',**{k:pct for k in display.columns if k not in ['candidate','asset_multiple']})),
      table(frame[['candidate','cost_bps','asset_multiple','cagr','max_drawdown']],
            dict(asset_multiple=lambda x:f'{x:.4f}',cagr=pct,max_drawdown=pct)),
      '100萬元本金、每邊10bps主成本，5/25bps敏感度；同一帳務與合成權益／OHLC觸價成交假設。2026不是全新樣本外，全部數字為研究模擬，並非實盤績效。',
      '每組metrics、合併逐日NAV與stock_attribution保存於combined_observation；訂單／成交／完整持倉重用history與forward/continuation，provenance列出來源SHA，無重複執行。']
    (OUT/'COMBINED_OBSERVATION70.md').write_text('\n\n'.join(content)+'\n',encoding='utf-8')
    print(main_cost[['candidate','asset_multiple','cagr','max_drawdown']].to_string(index=False))


if __name__=='__main__':main()
