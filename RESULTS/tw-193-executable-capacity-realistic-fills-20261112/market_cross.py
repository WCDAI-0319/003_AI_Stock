"""Pre-open intent outcomes by market state, year, NAV and side."""
from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112'
def main():
 p=R/'DATA/local/tw-193-winner-loser-entry-features-20261112/controller_targets.npz'
 with np.load(p,allow_pickle=False) as z:dates=z['dates'].astype(str);confirmed=z['confirmed'].astype(bool)
 state=dict(zip(dates,np.where(confirmed,'CONFIRMED','NOT_CONFIRMED')));rows=[]
 for path in sorted(L.glob('*_v2')):
  if not (path/'preopen_capacity.csv.gz').exists():continue
  pre=pd.read_csv(path/'preopen_capacity.csv.gz',dtype={'code':str});d=pd.read_csv(path/'daily_account.csv');pre['market']=pre.date.map(state);assert pre.market.notna().all();pre['prior_nav']=pre.date.map(d.set_index('date').nav.shift(1));pre['nav_band']=pd.cut(pre.prior_nav,[0,2e6,5e6,1e7,5e7,np.inf],labels=['<2m','2-5m','5-10m','10-50m','50m+']);pre['year']=pre.date.str[:4]
  for (yr,market,band,side),g in pre.groupby(['year','market','nav_band','side'],observed=True):rows.append({'account':path.name,'year':int(yr),'market_state':market,'nav_band_twd':str(band),'side':side,'intents':len(g),'capped':int(g.status.eq('CAPPED').sum()),'unknown':int(g.status.eq('UNKNOWN_PRIOR_VOLUME').sum()),'desired':g.desired.sum(),'submitted':g.preopen_submitted.sum()})
 pd.DataFrame(rows).to_csv(O/'market_year_capital_cross.csv',index=False,lineterminator='\n')
if __name__=='__main__':main()
