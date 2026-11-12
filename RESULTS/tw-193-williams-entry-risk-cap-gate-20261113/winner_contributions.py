"""Marked position episode profit contributors, including still-open exposures."""
from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-williams-entry-risk-cap-gate-20261113';rows=[];top=[]
for path in sorted((L/'independent_episodes').iterdir()):
 p=path/'position_episodes.csv.gz'
 if not p.exists():continue
 e=pd.read_csv(p,dtype={'code':str});e['marked_pnl']=e.sell_proceeds+e.end_mark_value-e.buy_cost;positive=e[e.marked_pnl>0];negative=e[e.marked_pnl<0];ordered=e.sort_values('marked_pnl',ascending=False);rows.append(dict(account=path.name,positive_episodes=len(positive),gross_positive_pnl=positive.marked_pnl.sum(),gross_negative_pnl=negative.marked_pnl.sum(),top5_positive_pnl=ordered.head(5).marked_pnl.clip(lower=0).sum(),top5_share_of_positive=ordered.head(5).marked_pnl.clip(lower=0).sum()/positive.marked_pnl.sum() if positive.marked_pnl.sum()>0 else None,open_episode_pnl=e.loc[e.status.eq('OPEN'),'marked_pnl'].sum(),net_model_pnl=e.marked_pnl.sum(),interpretation='OPEN_MARKED_NOT_REALIZED'))
 for x in ordered.head(10).itertuples(index=False):top.append(dict(account=path.name,code=x.code,start=x.start_date,end=x.end_date,status=x.status,marked_pnl=x.marked_pnl,model_return=x.model_return))
pd.DataFrame(rows).to_csv(O/'winner_contributions.csv',index=False,lineterminator='\n');pd.DataFrame(top).to_csv(O/'top_winner_episodes.csv',index=False,lineterminator='\n')
