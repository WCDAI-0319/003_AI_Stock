from pathlib import Path
import numpy as np,pandas as pd,json
R=Path(__file__).resolve().parents[2]; O=Path(__file__).resolve().parent
SRC=R/'DATA/local/tw-193-winner-loser-entry-features-20261112/analysis_with_gates.pkl.gz'
def result(g):
 x=g.fwd20.dropna();return pd.Series({'samples':len(g),'known':len(x),'unknown':len(g)-len(x),'winning':int((x>0).sum()),'win_rate':(x>0).mean() if len(x) else np.nan,'mean':x.mean(),'median':x.median(),'excess_mean':g.excess20.mean(),'dates':g.date.nunique(),'model_buy_groups':int((g.fill_tickets>0).sum()),'model_buy_value':g.fill_value.sum()})
def main():
 d=pd.read_pickle(SRC);assert d.year.max()==2025
 d['strength']=np.where(d.relative0050_20.notna(),np.where(d.relative0050_20>0,'positive','nonpositive'),'UNKNOWN')
 change=d.ret10-d.ret20/2;d['change']=np.where(change.notna(),np.where(change>0,'positive','nonpositive'),'UNKNOWN')
 d['rev_level']=np.where(d.rev_yoy.notna(),np.where(d.rev_yoy>0,'positive','nonpositive'),'UNKNOWN')
 improv=d.rev_yoy-d.rev_prior_yoy;d['rev_change']=np.where(improv.notna(),np.where(improv>0,'positive','nonpositive'),'UNKNOWN')
 d['regime']=np.where(d.market_confirmed,'confirmed','unconfirmed')
 med=d[d.final_selected].groupby('date').volatility20.median();cut=d.date.map(med);d['vol_state']=np.where(d.volatility20.notna()&cut.notna(),np.where(d.volatility20>cut,'high','low'),'UNKNOWN')
 d['rank_band']=pd.cut(d.native_rank,[-np.inf,6,18,30,np.inf],labels=['1-6','7-18','19-30','31+']).astype('object').fillna('UNKNOWN')
 d['delay30']=np.where(d.rev_age.ge(30),'proxy_30d_matured','too_recent_or_unknown')
 sets=[('strength_change',['final_selected','strength','change']),('strength',['final_selected','strength']),('change',['final_selected','change']),('revenue_price',['final_selected','rev_level','rev_change','strength']),('revenue_delay30',['final_selected','delay30','rev_level','rev_change','strength']),('regime_change_volatility',['final_selected','regime','change','vol_state']),('native_rank',['final_selected','rank_band','upstream_reason']),('execution',['final_selected','reason','class20'])]
 for name,cols in sets:
  z=d.groupby(['year']+cols,dropna=False,observed=True).apply(result,include_groups=False).reset_index();z.to_csv(O/(name+'.csv'),index=False,lineterminator='\n')
 # Rolling test uses only signal rows with >=20 trading-day maturity before test year.
 days=np.array(sorted(d.date.unique())); lookup={v:i for i,v in enumerate(days)}
 selected=d[d.final_selected & d.fwd20.notna() & d.strength.ne('UNKNOWN') & d.change.ne('UNKNOWN')].copy();selected['ix']=selected.date.map(lookup);rows=[]
 for year in range(2019,2026):
  start=np.searchsorted(days,str(year)+'-01-01');train=selected[selected.ix+20<start];test=selected[selected.year==year]
  for s in ['positive','nonpositive']:
   for c in ['positive','nonpositive']:
    a=train[(train.strength==s)&(train.change==c)];b=test[(test.strength==s)&(test.change==c)]
    rows.append({'year':year,'strength':s,'change':c,'train_n':len(a),'train_win':(a.fwd20>0).mean(),'test_n':len(b),'test_win':(b.fwd20>0).mean(),'train_mean':a.fwd20.mean(),'test_mean':b.fwd20.mean(),'maturity':'20 dates before Jan 1; conservative when candidate-date universe missing days'})
 pd.DataFrame(rows).to_csv(O/'rolling_matured.csv',index=False,lineterminator='\n')
 e=pd.read_csv(R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.csv.gz',dtype={'code':str});e=e[e.status.eq('CLOSED')].copy();e['year']=e.start_date.str[:4].astype(int);e['duration']=pd.cut(e.calendar_days,[-1,20,60,120,365,np.inf],labels=['0-20','21-60','61-120','121-365','366+']);rows=[]
 for (y,b),x in e.groupby(['year','duration'],observed=True):
  ret=x.model_return;rows.append({'year':y,'duration_days':str(b),'episodes':len(x),'win_rate':(ret>0).mean(),'mean':ret.mean(),'median':ret.median(),'weighted_return':(x.sell_proceeds.sum()/x.buy_cost.sum()-1),'mean_hold_days':x.calendar_days.mean(),'big_winner_ge_100pct':int((ret>=1).sum())})
 pd.DataFrame(rows).to_csv(O/'exit_episode_duration.csv',index=False,lineterminator='\n')
 print('completed groups',len(d),len(e),flush=True)
if __name__=='__main__':main()
