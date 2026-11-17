from pathlib import Path
import json,pandas as pd,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name;ids=json.loads((O/'account_identities.json').read_text(encoding='utf-8'));out=[]
for key,meta in ids.items():
 label,profile=key.rsplit('_',1);folder=R/meta['path'];d=pd.read_csv(folder/'daily_account.csv');h=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str});ep=pd.read_csv(L/'independent_episodes'/key/'position_episodes.csv.gz',dtype={'code':str});base=pd.read_csv(L/'independent_episodes'/('B0_'+profile)/'position_episodes.csv.gz',dtype={'code':str});winners=base[(base.status=='CLOSED')&(base.model_return>=.2)];covered=0
 for r in winners.itertuples(index=False):
  z=h[(h.code==r.code)&h.date.between(r.start_date,r.end_date)&h.weight.ge(.01)]
  covered+=int(len(z)>0)
 counts=h[h.quantity>=1].groupby('date').size();reentries=int((ep.groupby('code').size()-1).clip(lower=0).sum());statesfile=folder/'controller_recycling.csv.gz';states=pd.read_csv(statesfile) if statesfile.exists() else pd.DataFrame();cold=int(states.COOLDOWN.sum()) if 'COOLDOWN' in states else None;exiting=int(states.EXITING.sum()) if 'EXITING' in states else None
 out.append(dict(account=key,zero_economic_exposure_days=int((d.exposure<=1e-12).sum()),cash_ge99pct_days=int((d.cash/d.nav>=.99).sum()),zero_ge1_holdings_days=int((d.date.map(counts).fillna(0)==0).sum()),extra_episode_starts_after_first_per_code=reentries,cooldown_stock_days=cold,exiting_stock_days=exiting,baseline_closed_winners_ge20pct=len(winners),baseline_winner_episodes_with_any_ge1pct_NAV_overlap=covered,baseline_winner_episodes_no_meaningful_overlap=len(winners)-covered,interpretation='descriptive opportunity overlap; not retained profit or causal attribution'))
pd.DataFrame(out).to_csv(O/'EXECUTION_AND_OPPORTUNITY.csv',index=False,lineterminator='\n');print('OPPORTUNITY METRICS',len(out))
