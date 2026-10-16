"""Read published wallets only; no market input loading or simulations."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'RESULTS/c1-p4-walkforward-20261016'
def read(p):return json.loads(p.read_text(encoding='utf-8'))

def main():
    rows=[];profits=[];tickets=[];prefix=[]
    p3=ROOT/'RESULTS/c1-p3-max-compound-annual-20261015'
    for task,label in [('c1-p2-annual-alpha-20261015','P2'),('c1-p3-max-compound-annual-20261015','P3')]:
        val=read(ROOT/'RESULTS'/task/'VALIDATION.json')
        model=read(ROOT/('MODEL/c1_p3_annual_20261015/strategies.json' if label=='P3' else 'MODEL/c1_p2_annual_20261015/strategies.json'))
        for r in val:
            if not r.get('full'):continue
            rolling=bool(r['fingerprint'].get('schedule'))
            if label=='P2' and (r['recipe'] or {}).get('kind')!='slow':continue
            if label=='P2' and r['recipe'].get('mix') not in [.3,.35]:continue
            folder=ROOT/r['folder'];name=label+'_'+r['funding']+('_rolling' if rolling else '_fixed')
            d=pd.read_csv(folder/'daily_account.csv');c=pd.read_csv(folder/'controller_daily.csv')
            o=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str});f=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str})
            h=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str});g=pd.read_csv(folder/'p1_diagnostics.csv')
            for year in ([2024] if r['period']=='historical' else [2026]):
                mask=d.date.str.startswith(str(year));q=d[mask];before=d[d.date<str(year)];start=float(before.nav.iloc[-1]) if len(before) else 1e6
                prior=d.nav.shift(1).fillna(1e6);cq=c[c.date.isin(q.date)];oq=o[o.date.isin(q.date)];fq=f[f.date.isin(q.date)];gq=g[g.date.isin(q.date)]
                ratio=lambda k:float((q[k]/prior.loc[q.index]).mean())
                last=h[h.date==q.date.iloc[-1]].set_index('code').value
                first=h[h.date==before.date.iloc[-1]].set_index('code').value if len(before) else pd.Series(dtype=float)
                flows=fq.assign(net=fq.notional.where(fq.side=='SELL',-fq.notional)-fq.fee).groupby('code').net.sum()
                pnl=last.subtract(first,fill_value=0).add(flows,fill_value=0).sort_values(ascending=False)
                residual=float(pnl.sum()-(q.nav.iloc[-1]-start));assert abs(residual)<max(1e-5,start*1e-10)
                for code,v in pd.concat([pnl.head(10),pnl.tail(5)]).items():profits.append(dict(strategy=name,year=year,code=code,pnl=float(v),contribution_on_start_nav=float(v/start)))
                for (side,status),n in oq.groupby(['side','status']).size().items():tickets.append(dict(strategy=name,year=year,side=side,status=status,count=int(n)))
                long_col='long_fraction' if 'long_fraction' in cq else 'slow_fraction'
                rows.append(dict(strategy=name,year=year,return_=float(q.nav.iloc[-1]/start-1),start_nav=start,end_nav=float(q.nav.iloc[-1]),
                  economic_cash=float((q.cash/q.nav).mean()),exposure=float(q.exposure.mean()),
                  long_fraction=float(cq[long_col].fillna(0).mean()) if long_col in cq else None,
                  long_active_days=int((cq[long_col].fillna(0)>0).sum()) if long_col in cq else None,
                  confirmed=ratio('confirmed_buying_power_preopen'),reserved=ratio('planned_buy_commitment'),unreserved=ratio('unreserved_buying_power_preopen'),
                  orders=len(oq),fills=len(fq),fill_rate=len(fq)/max(1,len(oq)),fees_on_start=float(fq.fee.sum()/start),
                  tracking_gap=float(gq.target_tracking_gap.mean()),eligible_unsubmitted=float(gq.eligible_unsubmitted.mean()),
                  attribution_residual=residual,folder=r['folder']))
    search=read(p3/'SEARCH.json');model=read(ROOT/'MODEL/c1_p3_annual_20261015/strategies.json')
    for funding in ['preopen','settled']:
        roll=read(p3/(funding+'_ROLLING.json'));scores=next(x for x in roll['proof'] if x['year']==2024)
        p3fixed=next(r for r in search if r['id']==model['strategies'][funding]['search_id'])
        selected=next(r for r in search if r['id']==scores['chosen'])
        for role,r in [('P3_fixed',p3fixed),('P3_prefix_2024',selected)]:
            a=r['annual'];bm=read(p3/'HISTORICAL_SELECTION.json')['benchmark'];train=[str(y) for y in range(2017,2024)]
            prefix.append(dict(funding=funding,role=role,id=r['id'],recipe=json.dumps(r['recipe'],sort_keys=True),
              in_original_rolling_family=any(s['id']==r['id'] for s in scores['scores']),train_wins=sum(a[y]>bm[y]+1e-12 for y in train),
              train_multiple=float(pd.Series([1+a[y] for y in train]).prod()),return_2024=a['2024']))
    DEST.mkdir(exist_ok=True)
    for n,r in [('attribution_2024_2026.csv',rows),('attribution_stock_pnl.csv',profits),('attribution_ticket_status.csv',tickets),('attribution_prefix_2024.csv',prefix)]:pd.DataFrame(r).to_csv(DEST/n,index=False)
    print(pd.DataFrame(rows).drop(columns=['folder','start_nav','end_nav','attribution_residual']).to_string(index=False))
    print(pd.DataFrame(prefix).to_string(index=False))
if __name__=='__main__':main()
