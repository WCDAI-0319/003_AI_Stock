"""Summarize sizing gate and slot coincidences without treating proxies as fills."""
from pathlib import Path
import pickle
import pandas as pd,numpy as np
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-williams-entry-risk-cap-gate-20261113';out=[]
for p in sorted(L.glob('williams_*_slots15_v3')):
 if 'shadow_' in p.name:continue
 s=pd.read_csv(p/'sizing_targets.csv.gz',dtype={'code':str});d=pd.read_csv(p/'sizing_daily.csv.gz');a=pd.read_csv(p/'entry_cap_diagnostics.csv.gz',dtype={'code':str});r=pickle.loads((p/'result.pkl').read_bytes());s=s.merge(d[['date','nav_preopen']],on='date');s['error']=s.original_weight*s.nav_preopen-s.qty*s.mark;s['possible_below_2pct']=(s.error>0)&(s.error<.02*s.nav_preopen);s['possible_stable_5pct']=(s.qty>=1)&(s.error>0)&(s.error<.05*s.nav_preopen)
 z=a.groupby(['date','code'],as_index=False).agg(wanted_qty=('wanted_qty','sum'),allowed_qty=('allowed_qty','sum'),cut_qty=('cut_qty','sum'));s=s.merge(z,on=['date','code'],how='left').fillna({'wanted_qty':0,'allowed_qty':0,'cut_qty':0});s['cap_limited']=s.cut_qty>0
 try:b=pd.read_csv(p/'blocked_slots.csv.gz',dtype={'code':str});b=b[b.side.eq('BUY')][['date','code']].drop_duplicates().assign(slot_blocked=True);s=s.merge(b,on=['date','code'],how='left');s['slot_blocked']=s.slot_blocked.eq(True)
 except pd.errors.EmptyDataError:s['slot_blocked']=False
 power=pd.DataFrame({'date':r['dates'],'confirmed':r['confirmed_buying_power_preopen'],'reserved':r['primary_buy_reservation']});power['cash_nearly_reserved']=(power.confirmed>0)&(power.reserved>=.99*power.confirmed);s=s.merge(power[['date','cash_nearly_reserved']],on='date',how='left');s['year']=s.date.str[:4]
 for y,g in s.groupby('year'):
  out.append(dict(account=p.name,year=y,possible_below_2pct=int(g.possible_below_2pct.sum()),possible_stable_5pct=int(g.possible_stable_5pct.sum()),cap_limited=int(g.cap_limited.sum()),slot_blocked=int(g.slot_blocked.sum()),cap_and_slot=int((g.cap_limited&g.slot_blocked).sum()),cap_and_below2=int((g.cap_limited&g.possible_below_2pct).sum()),cap_and_cash_nearly_reserved=int((g.cap_limited&g.cash_nearly_reserved).sum())))
pd.DataFrame(out).to_csv(O/'gate_collision_diagnostics.csv',index=False)
