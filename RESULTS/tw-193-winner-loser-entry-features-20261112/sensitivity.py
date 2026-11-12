"""Predeclared time splits and event-free sensitivity; no threshold search."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;LOCAL=R/'DATA/local/tw-193-winner-loser-entry-features-20261112';LED=R/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13';BENCH=R/'RESULTS/c1-data-integrity-repair-20261021/ledgers/f0456eb562b3aedcd364d7d2'
def main():
 d=pd.read_pickle(LOCAL/'analysis_with_gates.pkl.gz');rows=[];rng=np.random.default_rng(1912)
 for feature in ['ret10','ret20','volatility20','dollar_volume20']:
  for is_clean in [False,True]:
   for split,start,end in [('discovery',2019,2021),('held_back',2022,2025)]:
    v=d[(d.year>=start)&(d.year<=end)&d.final_selected&d.fwd20.notna()&d[feature].notna()]
    if is_clean:v=v[~v.action20&~v.fwd_action20]
    q=v.groupby(['date','class20'])[feature].mean().unstack().reindex(columns=['WINNER','LOSER']).dropna();arr=(q.WINNER-q.LOSER).to_numpy();n=len(arr)
    if n<21:continue
    starts=np.arange(n-19);draw=[]
    for _ in range(500):
     ix=(rng.choice(starts,size=(n+19)//20,replace=True)[:,None]+np.arange(20)).ravel()[:n];draw.append(arr[ix].mean())
    rows.append({'feature':feature,'event_free':is_clean,'period':split,'signal_stock_samples':len(v),'paired_dates':n,'winner_minus_loser_equal_date':arr.mean(),'block20_ci_low':np.quantile(draw,.025),'block20_ci_high':np.quantile(draw,.975)})
 pd.DataFrame(rows).to_csv(OUT/'action_free_sensitivity.csv',index=False,lineterminator='\n')
 ar=json.loads((LED/'annual_returns.json').read_bytes());br=json.loads((BENCH/'annual_returns.json').read_bytes());years=[]
 for y in range(2017,2026):years.append({'year':y,'strategy_return':ar[str(y)],'benchmark_0050_return':br[str(y)],'difference':ar[str(y)]-br[str(y)]})
 pd.DataFrame(years).to_csv(OUT/'baseline_annual_comparison.csv',index=False,lineterminator='\n')
 # Fixed categories, deterministic examples: first five actual fills and unselected winners of each evidence type.
 sample=d[d.fwd20.notna()];categories=[('bought_winner',sample[(sample.fill_tickets>0)&(sample.class20=='WINNER')]),('bought_loser',sample[(sample.fill_tickets>0)&(sample.class20=='LOSER')]),('missed_rank_winner',sample[(~sample.final_selected)&(sample.class20=='WINNER')&(sample.upstream_reason=='RANK_OR_MEMBERSHIP')]),('missed_liquidity_winner',sample[(~sample.final_selected)&(sample.class20=='WINNER')&(sample.upstream_reason=='LIQUIDITY_LT_20M')])];cases=[]
 for category,g in categories:
  x=g.sort_values(['date','code']).head(5).copy();x['example_type']=category;cases.append(x)
 cols=['example_type','date','code','native_rank','native_selected','final_selected','quality','reason','upstream_reason','order_tickets','fill_tickets','planned_value','fill_value','ret10','ret20','volatility20','dollar_volume20','rev_yoy','rev_available_at','fwd5','fwd10','fwd20','excess20','fwd_action20'];pd.concat(cases)[cols].to_csv(OUT/'decision_examples.csv',index=False,lineterminator='\n')
 print(pd.DataFrame(rows).to_string(index=False));print('annual 0050 > strategy:',[r['year'] for r in years if r['difference']<0])
if __name__=='__main__':main()
