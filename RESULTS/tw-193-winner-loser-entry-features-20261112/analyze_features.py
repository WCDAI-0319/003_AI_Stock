"""Join reconstructed original 193 decisions and produce grouped comparisons."""
import json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;LOCAL=R/'DATA/local/tw-193-winner-loser-entry-features-20261112';L=R/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13';LOT=R/'RESULTS/tw-193-entry-return-distribution-20261111/entry_lots.csv.gz'
def main():
 d=pd.read_pickle(LOCAL/'candidate_features.pkl.gz');risk=pd.read_csv(L/'risk_daily.csv');account=pd.read_csv(L/'daily_account.csv');hold=pd.read_csv(L/'holdings.csv.gz',dtype={'code':str});orders=pd.read_csv(L/'orders.csv.gz',dtype={'code':str});fills=pd.read_csv(L/'fills.csv.gz',dtype={'code':str})
 with np.load(LOCAL/'controller_targets.npz',allow_pickle=False) as z:dates=z['dates'].astype(str);codes=z['codes'].astype(str);tar=z['targets'];stock=z['stock'];confirmed=z['confirmed']
 di={v:i for i,v in enumerate(dates)};ci={v:i for i,v in enumerate(codes)};ti=d.date.map(di).to_numpy()+1;ii=d.code.map(ci).to_numpy();d['final_target']=tar[ti,ii];d['final_selected']=d.final_target>1e-10;d['quality']=stock[ti,ii];d['market_confirmed']=confirmed[ti]
 # Source daily value at signal close is pre-open inventory input, including model fractions.
 prev=hold[['date','code','quantity','value']].rename(columns={'quantity':'held_qty','value':'held_value'});d=d.merge(prev,on=['date','code'],how='left',validate='one_to_one');d[['held_qty','held_value']]=d[['held_qty','held_value']].fillna(0.);d['nav']=d.date.map(account.set_index('date').nav)
 d['target_shortfall']=d.final_target*d.nav-d.held_value;d['buy_gate']=np.where(d.held_qty>=1,.05,.02)*d.nav;d['weak_blocks_positive']=(d.quality==2)&(d.target_shortfall>1e-10);d['threshold_met_before_weak']=(d.target_shortfall>=d.buy_gate);d['weak_blocks_qualified']=d.weak_blocks_positive&d.threshold_met_before_weak
 d['reason']=np.select([d.order_tickets>0,~d.final_selected,d.target_shortfall<=1e-10,~d.threshold_met_before_weak,d.weak_blocks_qualified],['BUY_ORDER_SAVED','NO_FINAL_TARGET','NO_POSITIVE_DEFICIT','BELOW_REBALANCE_THRESHOLD','WEAK_GATE_BLOCK'],default='OTHER_PLANNER_OR_FUNDING_UNKNOWN')
 # target or gate-derived categories are not a complete attribution for alternative counterfactual selection.
 d['liquidity_pctile']=d.groupby('date').dollar_volume20.rank(pct=True);d['liquidity_quintile']=np.ceil(d.liquidity_pctile*5).clip(1,5).astype('Int8');d['class20']=np.select([d.fwd20.isna(),d.fwd20>0],['UNKNOWN','WINNER'],default='LOSER')
 d.to_pickle(LOCAL/'analysis_samples.pkl.gz',compression='gzip');features=['ret10','ret20','ret60','ret240','relative0050_20','ma20_distance','ma60_distance','high20_distance','dollar_volume20','volume_ratio20','volatility20','rev_yoy','rev_prior_yoy','rev_age']
 rows=[]
 for (year,selected,cl),g in d.groupby(['year','final_selected','class20'],sort=True):
  x={'year':int(year),'selected':bool(selected),'outcome':cl,'samples':len(g),'dates':g.date.nunique(),'order_samples':int((g.order_tickets>0).sum()),'fill_samples':int((g.fill_tickets>0).sum()),'fill_notional':g.fill_value.sum(),'held_samples':int(g.held_at_signal.sum()),'fwd20_mean':g.fwd20.mean(),'fwd20_median':g.fwd20.median(),'excess20_mean':g.excess20.mean(),'rank20_mean':g.future_rank20.mean(),'fwd5_mean':g.fwd5.mean(),'fwd10_mean':g.fwd10.mean(),'weak_blocks_qualified':int(g.weak_blocks_qualified.sum())}
  k=g[g.fill_value.gt(0)&g.fwd20.notna()];x['fill_notional_weighted_fwd20']=np.average(k.fwd20,weights=k.fill_value) if len(k) else np.nan
  for f in features:x[f+'_median']=g[f].median();x[f+'_known']=g[f].notna().sum()
  rows.append(x)
 pd.DataFrame(rows).to_csv(OUT/'final_target_four_grid.csv',index=False,lineterminator='\n')
 reasons=d.groupby(['year','final_selected','class20','reason'],dropna=False).agg(samples=('code','size'),dates=('date','nunique'),notional=('fill_value','sum')).reset_index();reasons.to_csv(OUT/'selection_reasons.csv',index=False,lineterminator='\n')
 # Per-year characteristics and within-date winner vs loser difference for same final-target class.
 diffs=[];annual=[];rng=np.random.default_rng(1932026)
 for selected in [False,True]:
  for feature in features:
   for sub,st,en in [('discovery',2019,2021),('held_back',2022,2025)]:
    v=d[(d.year>=st)&(d.year<=en)&(d.final_selected==selected)&d.fwd20.notna()&d[feature].notna()];x=v.groupby(['date','class20'])[feature].mean().unstack().reindex(columns=['WINNER','LOSER']).dropna();delta=(x.WINNER-x.LOSER).to_numpy();n=len(delta)
    if n<21:continue
    block=20;starts=np.arange(max(1,n-block+1));means=[]
    for _ in range(500):
     k=rng.choice(starts,size=(n+block-1)//block,replace=True);ix=(k[:,None]+np.arange(block)).ravel()[:n];means.append(delta[ix].mean())
    diffs.append({'selected':selected,'feature':feature,'period':sub,'paired_dates':n,'equal_date_mean_difference':delta.mean(),'block20_ci95_low':np.quantile(means,.025),'block20_ci95_high':np.quantile(means,.975),'positive_day_fraction':(delta>0).mean(),'block_unit':'consecutive eligible paired dates','caveat':'rolling windows overlap; blocks are not independent stock clusters'})
   v=d[(d.final_selected==selected)&d.fwd20.notna()&d[feature].notna()];x=v.groupby(['year','date','class20'])[feature].mean().unstack().reindex(columns=['WINNER','LOSER']).dropna();x['diff']=x.WINNER-x.LOSER
   for y,g in x.groupby(level=0):annual.append({'selected':selected,'feature':feature,'year':int(y),'paired_dates':len(g),'equal_date_diff':g['diff'].mean(),'positive_day_fraction':(g['diff']>0).mean()})
 pd.DataFrame(diffs).to_csv(OUT/'block20_feature_differences.csv',index=False,lineterminator='\n');pd.DataFrame(annual).to_csv(OUT/'annual_feature_differences.csv',index=False,lineterminator='\n')
 # Same date + liquidity quintile: compare never-selected winners against losers, no industry input available.
 x=d[(~d.final_selected)&d.fwd20.notna()&d.liquidity_quintile.notna()].groupby(['year','date','liquidity_quintile','class20'],observed=True)[features].mean().unstack('class20');matched=[]
 for feature in features:
  if (feature,'WINNER') not in x or (feature,'LOSER') not in x:continue
  v=(x[(feature,'WINNER')]-x[(feature,'LOSER')]).dropna()
  for y,g in v.groupby(level=0):matched.append({'year':int(y),'feature':feature,'date_liquidity_strata':len(g),'mean_diff_equal_stratum':g.mean(),'positive_fraction':(g>0).mean(),'industry':'UNKNOWN'})
 pd.DataFrame(matched).to_csv(OUT/'unselected_liquidity_matched.csv',index=False,lineterminator='\n')
 # Actual saved buy lots: associate each entry date/code with signal and preserve open residual uncertainty.
 lots=pd.read_csv(LOT,dtype={'code':str});buyfills=fills[fills.side=='BUY'][['date','code','ticket_id','signal_date']];lots=lots.merge(buyfills,left_on=['entry_date','code','entry_ticket'],right_on=['date','code','ticket_id'],how='left',validate='one_to_one');assert lots.signal_date.notna().all();groups=[]
 for (day,code),g in lots.groupby(['signal_date','code'],sort=True):
  closed=(g.status=='CLOSED').all();cost=g.entry_cost.sum();groups.append({'signal_date':day,'code':code,'lots':len(g),'model_cost':cost,'fully_closed':closed,'net_realized_return':g.proceeds.sum()/cost-1 if closed else np.nan,'open_lots':int((g.status=='OPEN').sum()),'synthetic_action_lots':int((g.synthetic_action_days>0).sum())})
 actual=pd.DataFrame(groups);joined=actual.merge(d[['date','code','year','final_selected','fwd20','excess20','quality','reason','ret20','rev_yoy']],left_on=['signal_date','code'],right_on=['date','code'],how='left',validate='one_to_one');joined.to_csv(OUT/'actual_buy_signal_groups.csv.gz',index=False,lineterminator='\n',compression={'method':'gzip','mtime':0})
 known=d[d.fwd20.notna()];final={'candidate_rows':len(d),'selected_rows':int(d.final_selected.sum()),'selected_known':int((d.final_selected&d.fwd20.notna()).sum()),'selected_unknown':int((d.final_selected&d.fwd20.isna()).sum()),'unselected_known':int((~d.final_selected&d.fwd20.notna()).sum()),'unselected_unknown':int((~d.final_selected&d.fwd20.isna()).sum()),'buy_signal_groups_all':len(actual),'buy_signal_groups_in_universe':int(joined.year.notna().sum()),'buy_signal_groups_outside_universe':int(joined.year.isna().sum()),'fully_closed_group':int(joined.fully_closed.sum()),'not_fully_closed_group':int((~joined.fully_closed).sum()),'buy_groups_not_final_target':int(((~joined.final_selected.fillna(False))&joined.year.notna()).sum()),'selected_no_order_weak':int((d.final_selected&(d.reason=='WEAK_GATE_BLOCK')).sum()),'selected_no_order_other_unknown':int((d.final_selected&(d.reason=='OTHER_PLANNER_OR_FUNDING_UNKNOWN')).sum()),'unselected_winner_20d_known':int(((~d.final_selected)&(d.class20=='WINNER')).sum()),'selection_label':'reconstructed final target at t+1, diagnostics match but vector not directly archived','forward_label':'counterfactual common signal close to close; not actual order fill','industry_data':'UNKNOWN','weighting':'equal signal-date-stock; repeated dates and stock dependence; shares in uncertainty only date-block','rights':'synthetic actions only; not actual entitlements','outcomes_2026':0}
 (OUT/'analysis_identity.json').write_text(json.dumps(final,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(final,indent=2))
if __name__=='__main__':main()
