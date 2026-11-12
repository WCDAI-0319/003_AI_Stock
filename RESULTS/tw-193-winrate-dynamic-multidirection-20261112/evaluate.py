"""Reconcile candidate episodes with the same previous study's ledger accounting."""
from pathlib import Path
import sys,importlib.util,json
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-winrate-dynamic-multidirection-20261112';S=R/'DATA/local/tw-193-winner-loser-entry-features-20261112/analysis_with_gates.pkl.gz'
spec=importlib.util.spec_from_file_location('original_episode',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
names=['passthrough','A1','A2','E1']
def main():
 d=pd.read_pickle(S,compression='gzip');d=d[d.fwd20.notna()][['date','code','fwd20']].rename(columns={'date':'signal_date'});annual=[];metrics=[];groups={}
 for name in names:
  folder=L/(name+'_OHLC_35bps');mod.L=folder;mod.O=folder;mod.main()
  ep=pd.read_csv(folder/'position_episodes.csv.gz',dtype={'code':str});ep=ep[ep.status.eq('CLOSED')].copy();ep['year']=ep.start_date.str[:4].astype(int)
  for yr,g in ep.groupby('year'):
   win=g[g.model_return>0];loss=g[g.model_return<=0];annual.append(dict(candidate=name,year=yr,episodes=len(g),wins=len(win),losses=len(loss),win_rate=len(win)/len(g),mean=g.model_return.mean(),median=g.model_return.median(),weighted=g.sell_proceeds.sum()/g.buy_cost.sum()-1,mean_hold_days=g.calendar_days.mean(),mean_win=win.model_return.mean(),mean_loss=loss.model_return.mean(),profit_loss_ratio=win.model_return.mean()/abs(loss.model_return.mean()) if len(win) and len(loss) and loss.model_return.mean()!=0 else np.nan,big_winners_100pct=int((g.model_return>=1).sum())))
  fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str});buy=fills[fills.side.eq('BUY')].groupby(['signal_date','code'],as_index=False).agg(notional=('notional','sum'));buy=buy.merge(d,on=['signal_date','code'],how='left',validate='one_to_one');groups[name]=buy
  x=json.loads((O/(name+'_OHLC_35bps.json')).read_bytes());metrics.append(dict(candidate=name,**x['metrics'],**{'annual_'+k:v for k,v in x['annual'].items()}))
 pd.DataFrame(annual).to_csv(O/'episode_yearly.csv',index=False,lineterminator='\n');pd.DataFrame(metrics).to_csv(O/'account_metrics.csv',index=False,lineterminator='\n')
 base=groups['passthrough'];rows=[]
 for name in names[1:]:
  b=groups[name];join=base.merge(b,on=['signal_date','code'],how='outer',suffixes=('_base','_candidate'),indicator=True);join['year']=join.signal_date.str[:4].astype(int)
  for (yr,kind),x in join.groupby(['year','_merge'],observed=True):
   f=x.fwd20_base.fillna(x.fwd20_candidate);row={'candidate':name,'year':yr,'group':str(kind),'buy_signal_groups':len(x),'known_20d':int(f.notna().sum()),'hypothetical_winner':int((f>0).sum()),'hypothetical_loser':int((f<=0).sum()),'unknown':int(f.isna().sum()),'hypothetical_big_winner_ge_100pct':int((f>=1).sum()),'hypothetical_label_mean':f.mean(),'base_buy_notional':x.notional_base.sum(),'candidate_buy_notional':x.notional_candidate.sum()};rows.append(row)
 pd.DataFrame(rows).to_csv(O/'buy_group_change.csv',index=False,lineterminator='\n')
 print('done',flush=True)
if __name__=='__main__':main()
