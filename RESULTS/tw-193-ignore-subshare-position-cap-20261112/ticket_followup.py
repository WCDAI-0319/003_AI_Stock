"""Same-code next observed ticket in opposite account is a lead, not causality."""
from pathlib import Path
from bisect import bisect_right
import pandas as pd
O=Path(__file__).resolve().parent
out=[]
for scenario in ['plain','L','M','H']:
 x=pd.read_csv(O/f'ticket_pair_{scenario}.csv.gz',dtype={'code':str});
 for presence,source,other in [('ONLY_UNLIMITED_ACCOUNT','unlimited','15'),('ONLY_15_ACCOUNT','15','unlimited')]:
  candidates=x[x[f'quantity_{other}'].notna()].sort_values('date');by={k:g for k,g in candidates.groupby(['code','side','venue'])}
  for z in x[x.presence.eq(presence)].itertuples(index=False):
   g=by.get((z.code,z.side,z.venue));nxt=None
   if g is not None:
    g=g[g.date>z.date]
    if len(g):nxt=g.iloc[0]
   date=str(nxt.date) if nxt is not None else '';lag=(pd.Timestamp(date)-pd.Timestamp(z.date)).days if date else None
   out.append(dict(scenario=scenario,date=z.date,code=z.code,side=z.side,venue=z.venue,only_account=source,order_qty=getattr(z,f'quantity_{source}'),order_status=getattr(z,f'status_{source}'),observed_filled_notional=getattr(z,f'filled_notional_{source}'),next_other_account_order_date=date,next_other_account_calendar_days=lag,next_other_account_status=nxt[f'status_{other}'] if nxt is not None else '',next_other_account_qty=nxt[f'quantity_{other}'] if nxt is not None else None,delay_attributed='UNKNOWN',counterfactual_pnl='UNKNOWN'))
pd.DataFrame(out).to_csv(O/'different_tickets_next_observed.csv.gz',index=False,compression={'method':'gzip','mtime':0},lineterminator='\n');print('different tickets',len(out))
