"""Prioritize real tape and corporate-action evidence only where a verdict flips."""
import json

import numpy as np
import pandas as pd

from replay import OUT, ROOT


def main():
    ids=json.loads((OUT/'NEW_ACCOUNTS.json').read_bytes())
    frames={}; orders={}; holdings={}
    for k,record in ids.items():
        if not k.startswith(('RF_','XF_')):continue
        p=ROOT/record['path']
        frames[k]=pd.read_csv(p/'daily_account.csv',dtype={'date':str}).set_index('date')
        orders[k]=pd.read_csv(p/'orders.csv.gz',dtype={'date':str,'code':str}).groupby('date')
        holdings[k]=pd.read_csv(p/'preopen_state.csv.gz',dtype={'date':str,'code':str}).groupby('date')
    z=np.load(ROOT/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False)
    days=z['dates'].astype(str);universe=z['codes'].astype(str);actions=z['actions'];i={v:j for j,v in enumerate(days)};j={v:k for k,v in enumerate(universe)}
    assert days[-1]=='2025-12-31'
    rows=[]; cases=[('full','000','001','2017-01-01'),('2024-25','001','011','2024-01-01')]
    for window,a,b,start in cases:
        delta={}
        for profile in (a,b):
            c,d=frames['RF_'+profile],frames['XF_'+profile]
            cn=c.nav.shift(1).fillna(1e6);dn=d.nav.shift(1).fillna(1e6)
            delta[profile]=np.log(d.nav/dn)-np.log(c.nav/cn)
        edge=(delta[b]-delta[a]).loc[start:'2025-12-31']
        assert delta[a].loc[edge.index].sum()*delta[b].loc[edge.index].sum()<0
        for day in edge.abs().nlargest(10).index:
            for profile in (a,b):
                for mechanism in ('RF','XF'):
                    acct=mechanism+'_'+profile; g=orders[acct]; h=holdings[acct]
                    q=g.get_group(day) if day in g.groups else pd.DataFrame(columns=['side','venue','status','code'])
                    inv=h.get_group(day) if day in h.groups else pd.DataFrame(columns=['code','prior_units','prior_mark'])
                    events=[]
                    for r in inv[inv.prior_units.gt(0)].itertuples(index=False):
                        factor=actions[i[day],j[r.code]]
                        if abs(factor-1)>1e-12:
                            events.append((r.code,abs(r.prior_units*r.prior_mark*(factor-1))))
                    rows.append(dict(window=window,date=day,account=acct,log_edge_change=edge.loc[day],
                       ticket_count=len(q),odd_ticket_count=int(q.venue.eq('ODD').sum()),
                       buy_codes='|'.join(sorted(set(q.loc[q.side.eq('BUY'),'code']))),
                       sell_codes='|'.join(sorted(set(q.loc[q.side.eq('SELL'),'code']))),
                       model_status='|'.join(f'{name}:{n}' for name,n in q.status.value_counts().sort_index().items()),
                       same_day_held_actions='|'.join(code for code,_ in events),
                       indicative_absolute_unit_factor_value=sum(value for _,value in events)))
    d=pd.DataFrame(rows);d.to_csv(OUT/'FLIP_TAPE_PRIORITIES.csv',index=False,lineterminator='\n')
    print('PASS',len(d),'affected account-days; held-action leads:',int(d.same_day_held_actions.ne('').sum()))


if __name__=='__main__':
    main()
