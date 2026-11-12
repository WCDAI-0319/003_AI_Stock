"""Match signal-date / code filled buy groups across same-cost accounts."""
from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-validation-and-trade-quality-20261112'
def read(name):
 p=L/(name+'_OHLC_fractional');lot=pd.read_csv(p/'entry_lots.csv.gz',dtype={'code':str});fill=pd.read_csv(p/'fills.csv.gz',dtype={'code':str});b=fill[fill.side.eq('BUY')][['date','code','ticket_id','signal_date']];x=lot.merge(b,left_on=['entry_date','code','entry_ticket'],right_on=['date','code','ticket_id'],validate='one_to_one')
 def agg(g):
  closed=(g.status=='CLOSED').all();cost=g.entry_cost.sum();pnl=g.proceeds.sum()-cost;return pd.Series({'closed':closed,'cost':cost,'pnl':pnl if closed else np.nan,'ret':pnl/cost if closed else np.nan})
 return x.groupby(['signal_date','code']).apply(agg,include_groups=False).reset_index()
def main():
 base=read('base');rows=[]
 for name in ['A2','E1']:
  other=read(name);d=base.merge(other,on=['signal_date','code'],how='outer',suffixes=('_base','_candidate'),indicator=True);d['year']=d.signal_date.str[:4].astype(int)
  for (year,group),g in d.groupby(['year','_merge'],observed=True):
   row={'candidate':name,'year':year,'group':str(group),'buy_groups':len(g)}
   for side in ['base','candidate']:
    t=g[g['closed_'+side].fillna(False).astype(bool)];r=t['ret_'+side];row.update({side+'_closed':len(t),side+'_winners':int(r.gt(0).sum()),side+'_losers':int(r.le(0).sum()),side+'_large_winners_100pct':int(r.ge(1).sum()),side+'_entry_cost':t['cost_'+side].sum(),side+'_pnl':t['pnl_'+side].sum()})
   rows.append(row)
 pd.DataFrame(rows).to_csv(O/'buy_group_quality_comparison.csv',index=False,lineterminator='\n')
if __name__=='__main__':main()
