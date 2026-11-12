"""Expanding validation with strict 20-trading-session label maturity."""
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;D=R/'DATA/local/tw-193-winner-loser-entry-features-20261112'
def main():
 d=pd.read_pickle(D/'analysis_with_gates.pkl.gz');d=d[d.final_selected&d.fwd20.notna()];p=R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz'
 with np.load(p,allow_pickle=False) as z:dates=z['dates'].astype(str)
 axis={x:i for i,x in enumerate(dates)};d=d.copy();d['signal_index']=d.date.map(axis);rows=[]
 for year in range(2019,2026):
  first=np.flatnonzero(np.char.startswith(dates,str(year)))[0];train=d[(d.signal_index+20<first)&(d.year>=2017)];test=d[d.year==year]
  for name in ['ret10','ret20','volatility20','dollar_volume20']:
   def daily(frame):
    g=frame[frame[name].notna()].groupby(['date','class20'])[name].mean().unstack().reindex(columns=['WINNER','LOSER']).dropna();return g.WINNER-g.LOSER
   tr=daily(train);te=daily(test)
   if len(tr)==0 or len(te)==0:continue
   rows.append({'validation_year':year,'feature':name,'training_paired_dates':len(tr),'last_training_signal':train.date.max(),'last_training_label_date':dates[int(train.signal_index.max())+20],'validation_first_signal':dates[first],'training_winner_minus_loser':tr.mean(),'validation_paired_dates':len(te),'validation_winner_minus_loser':te.mean(),'same_sign':bool(np.sign(tr.mean())==np.sign(te.mean()))})
 out=pd.DataFrame(rows);out.to_csv(O/'rolling_prefix.csv',index=False,lineterminator='\n');print(out.to_string(index=False))
if __name__=='__main__':main()
