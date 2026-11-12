"""Reconcile each candidate's buy lots and compare its own realized outcomes."""
from pathlib import Path
import importlib.util
import pandas as pd,numpy as np
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-winrate-dynamic-multidirection-20261112'
spec=importlib.util.spec_from_file_location('saved_fifo',R/'RESULTS/tw-193-entry-return-distribution-20261111/replay_fifo.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def main():
 groups={}
 for name in ['passthrough','A1','A2','E1']:
  folder=L/(name+'_OHLC_35bps');m.LED=folder;m.OUT=folder;m.main()
  lots=pd.read_csv(folder/'entry_lots.csv.gz',dtype={'code':str});fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str});buys=fills[fills.side.eq('BUY')][['date','code','ticket_id','signal_date']];x=lots.merge(buys,left_on=['entry_date','code','entry_ticket'],right_on=['date','code','ticket_id'],validate='one_to_one')
  def row(g):
   closed=(g.status=='CLOSED').all();cost=g.entry_cost.sum();proceeds=g.proceeds.sum();return pd.Series({'closed':closed,'cost':cost,'proceeds':proceeds,'pnl':proceeds-cost if closed else np.nan,'realized_return':proceeds/cost-1 if closed else np.nan})
  groups[name]=x.groupby(['signal_date','code']).apply(row,include_groups=False).reset_index()
 rows=[]
 for name in ['A1','A2','E1']:
  j=groups['passthrough'].merge(groups[name],on=['signal_date','code'],how='outer',suffixes=('_base','_candidate'),indicator=True);j['year']=j.signal_date.str[:4].astype(int)
  for (year,category),g in j.groupby(['year','_merge'],observed=True):
   row={'candidate':name,'year':year,'category':str(category),'groups':len(g)}
   for suf in ['base','candidate']:
    t=g[g['closed_'+suf].fillna(False).astype(bool)];p=t['pnl_'+suf];row.update({suf+'_closed':len(t),suf+'_win':int((p>0).sum()),suf+'_loss':int((p<=0).sum()),suf+'_entry_cost':t['cost_'+suf].sum(),suf+'_net_pnl':p.sum(),suf+'_big_winners_100pct':int((t['realized_return_'+suf]>=1).sum())})
   rows.append(row)
 pd.DataFrame(rows).to_csv(O/'buy_group_realized_pnl.csv',index=False,lineterminator='\n')
if __name__=='__main__':main()
