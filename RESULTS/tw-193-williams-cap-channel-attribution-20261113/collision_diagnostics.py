"""Instrumented per-symbol gate, hypothetical cap, actual cap, funding and slot intersections."""
from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parents[2];L=R/'DATA/local/tw-193-williams-cap-channel-attribution-20261113';O=Path(__file__).resolve().parent;summary=[];detail=[]
for p in sorted(L.glob('williams_*_slots15_v4')):
 if not (p/'gate_observed.csv.gz').exists():continue
 g=pd.read_csv(p/'gate_observed.csv.gz',dtype={'code':str});f=pd.read_csv(p/'funding_observed.csv.gz',dtype={'code':str});b=pd.read_csv(p/'blocked_slots.csv.gz',dtype={'code':str});b=b[b.side.eq('BUY')]
 try:a=pd.read_csv(p/'entry_cap_diagnostics.csv.gz',dtype={'code':str})
 except pd.errors.EmptyDataError:a=pd.DataFrame({'date':pd.Series(dtype=str),'code':pd.Series(dtype=str),'wanted_qty':pd.Series(dtype=float),'cut_qty':pd.Series(dtype=float),'mark':pd.Series(dtype=float)})
 g=g.groupby(['date','code'],as_index=False).agg(gate_blocked=('gate_blocked','max'),below_2pct=('below_2pct','max'),cap_would_bind=('cap_would_bind','max'))
 a['cut_value_at_mark']=a.cut_qty*a.mark;a=a.groupby(['date','code'],as_index=False).agg(eligible_intents=('wanted_qty','count'),cap_limited=('cut_qty',lambda x:(x>0).any()),cut_qty=('cut_qty','sum'),cut_value_at_mark=('cut_value_at_mark','sum'))
 f=f.groupby(['date','code'],as_index=False).agg(funding_limited=('funding_limited','max'));b=b[['date','code']].drop_duplicates().assign(slot_blocked=True)
 x=g.merge(a,on=['date','code'],how='outer').merge(f,on=['date','code'],how='outer').merge(b,on=['date','code'],how='outer')
 for k in ['gate_blocked','below_2pct','cap_would_bind','cap_limited','funding_limited','slot_blocked']:x[k]=x[k].fillna(False).astype(bool)
 for k in ['eligible_intents','cut_qty','cut_value_at_mark']:x[k]=x[k].fillna(0.)
 x['year']=x.date.str[:4];x['cap_gate_counterfactual']=x.gate_blocked&x.cap_would_bind;x['cap_funding']=x.cap_limited&x.funding_limited;x['cap_slot']=x.cap_limited&x.slot_blocked;x['account']=p.name
 for (year,code),v in x.groupby(['year','code']):
  row={'account':p.name,'year':year,'code':code,'eligible_intents':int(v.eligible_intents.sum()),'gate_blocked':int(v.gate_blocked.sum()),'below2':int(v.below_2pct.sum()),'cap_would_bind':int(v.cap_would_bind.sum()),'cap_limited':int(v.cap_limited.sum()),'funding_limited':int(v.funding_limited.sum()),'slot_blocked':int(v.slot_blocked.sum()),'cap_gate_counterfactual':int(v.cap_gate_counterfactual.sum()),'cap_funding':int(v.cap_funding.sum()),'cap_slot':int(v.cap_slot.sum()),'cut_qty':v.cut_qty.sum(),'cut_value_at_mark':v.cut_value_at_mark.sum()};detail.append(row)
 for year,v in x.groupby('year'):
  summary.append(dict(account=p.name,year=year,gate_blocked=int(v.gate_blocked.sum()),below2=int(v.below_2pct.sum()),cap_would_bind=int(v.cap_would_bind.sum()),cap_limited=int(v.cap_limited.sum()),funding_limited=int(v.funding_limited.sum()),slot_blocked=int(v.slot_blocked.sum()),cap_gate_counterfactual=int(v.cap_gate_counterfactual.sum()),cap_funding=int(v.cap_funding.sum()),cap_slot=int(v.cap_slot.sum())))
pd.DataFrame(detail).to_csv(O/'collision_year_stock.csv',index=False);pd.DataFrame(summary).to_csv(O/'collision_year.csv',index=False)
