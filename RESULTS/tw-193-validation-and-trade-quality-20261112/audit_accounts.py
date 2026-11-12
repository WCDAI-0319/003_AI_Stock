"""Independent episode, turnover capacity and synthetic-action exposure audits."""
from pathlib import Path
import sys,importlib.util,json,hashlib
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-validation-and-trade-quality-20261112'
spec=importlib.util.spec_from_file_location('old_episodes',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py');ep=importlib.util.module_from_spec(spec);spec.loader.exec_module(ep)
spec=importlib.util.spec_from_file_location('old_fifo',R/'RESULTS/tw-193-entry-return-distribution-20261111/replay_fifo.py');fifo=importlib.util.module_from_spec(spec);spec.loader.exec_module(fifo)
def main():
 with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:dates=z['dates'].astype(str);codes=z['codes'].astype(str);volume=z['volume'].copy();actions=z['actions'].copy()
 di={v:i for i,v in enumerate(dates)};ci={v:i for i,v in enumerate(codes)};outputs=[];annual=[];caps=[];rights=[];exports=[]
 for name in ['base','A2','E1','benchmark']:
  key=name+'_OHLC_fractional';folder=L/key;ep.L=folder;ep.O=folder;ep.main();fifo.LED=folder;fifo.OUT=folder;fifo.main()
  metrics=json.loads((O/(key+'.json')).read_bytes());daily=pd.read_csv(folder/'daily_account.csv');hold=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str});fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str});episodes=pd.read_csv(folder/'position_episodes.csv.gz',dtype={'code':str});closed=episodes[episodes.status.eq('CLOSED')].copy();closed['year']=closed.start_date.str[:4].astype(int)
  for yr in range(2017,2026):
   z=closed[closed.year.eq(yr)];win=z[z.model_return>0].model_return;loss=z[z.model_return<=0].model_return
   annual.append({'account':name,'year':yr,'account_return':metrics['annual'][str(yr)],'closed_episodes':len(z),'wins':len(win),'win_rate':len(win)/len(z) if len(z) else np.nan,'median':z.model_return.median(),'mean':z.model_return.mean(),'weighted':z.sell_proceeds.sum()/z.buy_cost.sum()-1 if len(z) else np.nan,'profit_loss_ratio':win.mean()/abs(loss.mean()) if len(win) and len(loss) and loss.mean()!=0 else np.nan,'hold_days_mean':z.calendar_days.mean(),'big_winners_ge100pct':int((z.model_return>=1).sum())})
  account_row={'account':name,'closed_episodes':len(closed),'open_episodes':int(episodes.status.eq('OPEN').sum()),'win_rate':(closed.model_return>0).mean() if len(closed) else np.nan,'median':closed.model_return.median(),'mean':closed.model_return.mean(),'weighted':closed.sell_proceeds.sum()/closed.buy_cost.sum()-1 if len(closed) else np.nan,'big_winners_ge100pct':int((closed.model_return>=1).sum()),**metrics['metrics']};outputs.append(account_row)
  f=fills.groupby(['date','code'],as_index=False).agg(quantity=('quantity','sum'),notional=('notional','sum'),tickets=('quantity','size'));idx=f.date.map(di).to_numpy();j=f.code.map(ci).to_numpy();f['daily_market_volume']=volume[idx,j];f['turnover_share_of_daily_volume']=f.quantity/f.daily_market_volume;f['account']=name;caps.append(f)
  prev=hold.copy();prev['next_index']=prev.date.map(di)+1;prev=prev[prev.next_index<len(dates)];ii=prev.next_index.to_numpy(dtype=int);jj=prev.code.map(ci).to_numpy(dtype=int);fac=actions[ii,jj];mask=np.isfinite(fac)&~np.isclose(fac,1.,rtol=1e-12,atol=0);g=prev.loc[mask,['date','code','quantity','value']].copy();g['action_date']=dates[ii[mask]];g['synthetic_factor']=fac[mask];g['account']=name;g['prior_nav']=g.date.map(daily.set_index('date').nav);g['prior_value_fraction_of_nav']=g.value/g.prior_nav;rights.append(g)
  exports.append(pd.DataFrame({'DATE':daily.date,'NAV':daily.nav,'return':daily.daily_return,'currency':'TWD','cost_basis':'FUBON_PUBLISHED_FRACTIONAL_MODEL_2017_2025_PROXY','account_id':key,'source':'synthetic_actions_OHLC_preopen_model'}))
 pd.DataFrame(outputs).to_csv(O/'account_summary.csv',index=False,lineterminator='\n');pd.DataFrame(annual).to_csv(O/'annual_account_trade_quality.csv',index=False,lineterminator='\n');pd.concat(exports).to_csv(O/'standardized_nav.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});cap=pd.concat(caps);cap.to_csv(O/'capacity_stock_days.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0});right=pd.concat(rights);right.to_csv(O/'synthetic_action_exposures.csv',index=False,lineterminator='\n')
 rows=[]
 for name,g in cap.groupby('account'):
  x=g.turnover_share_of_daily_volume;rows.append({'account':name,'stock_days':len(g),'valid_volume_days':int(x.notna().sum()),'p50':x.quantile(.5),'p90':x.quantile(.9),'p99':x.quantile(.99),'max':x.max(),'over_1pct':int((x>.01).sum()),'over_5pct':int((x>.05).sum()),'over_10pct':int((x>.10).sum()),'over_100pct':int((x>1).sum())})
 pd.DataFrame(rows).to_csv(O/'capacity_summary.csv',index=False,lineterminator='\n')
 print('audit completed',flush=True)
if __name__=='__main__':main()
