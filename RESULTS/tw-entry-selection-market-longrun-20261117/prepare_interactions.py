"""Training-only frozen finite interactions; no outer outcomes are loaded."""
from pathlib import Path
import json,subprocess,sys
import numpy as np,pandas as pd
from run_selection import historical_returns
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
sx,_=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/SOX.json');co,_=historical_returns(R/'DATA/local/preopen-us-risk-research-20261110/COMP.json')
sessions=sorted(set(sx)&set(co));v=np.array([(np.prod([1+sx[k] for k in sessions[max(0,j-4):j+1]])+np.prod([1+co[k] for k in sessions[max(0,j-4):j+1]]))/2-1 if j>=4 else np.nan for j in range(len(sessions))]);alert={}
for j,k in enumerate(sessions):
 if k>'2021-12-31':break
 past=v[max(0,j-252):j];past=past[np.isfinite(past)];alert[k]=bool(len(past)>=60 and np.isfinite(v[j]) and v[j]<=np.quantile(past,.4))
cases=[];preflight=[];base_cases=[];surface=pd.read_csv(O/'PARAMETER_SURFACE.csv')
def add(label,family,args,extras,parent):cases.append(dict(label=label,family=family,args=args,extras=extras,parent=parent))
for fam in ['R','S']:
 subset=surface[(surface.family==fam)&surface.closed.ge(30)];chosen=subset.sort_values(['winrate','mean_net_return','cagr','account'],ascending=[False,False,False,True]).iloc[0];parent=chosen.account;args=[str(float(chosen.threshold)),str(int(chosen.parameter))];base_cases.append(dict(label=fam,family=fam,args=args,extras=[],parent=parent))
 d=pd.read_csv(L/parent/'sizing_daily.csv.gz');s=pd.read_csv(L/parent/'preopen_state.csv.gz');f=pd.read_csv(L/parent/'entry_features.csv.gz');clock=pd.read_csv(L/parent/'us_clock.csv.gz');x=s.merge(d,on='date');x['inv']=x.prior_units*x.prior_mark*x.loss/x.nav;inv=x.groupby('date').inv.sum();total=float(inv[inv>0].median());z=f.merge(x,on=['date','code']);z['desired_risk']=z.desired*z.prior_mark*z.loss/z.nav
 mask=clock.status.eq('NEW_CLOSED_PROXY')&clock.us_session.map(alert).fillna(False);trigger_dates=set(clock.loc[mask,'date']);trigger=int(f.date.isin(trigger_dates).sum());bind=int((z.date.map(inv)+z.desired_risk>total).sum())
 preflight.append(dict(family=fam,parent=parent,US_5d_q40_buy_intents=trigger,name_risk_max=float(z.desired_risk.max()),single_name_5_to_15_nonbinding_in_observed_training=True,total_risk_median=total,potential_total_bind_intents=bind,unknown_warmup=int(d.loss.isna().sum()),risk_scope='known prior inventory; own closed loss; intended increment; total threshold from TRAIN only'))
 add(fam+'_EXIT',fam,args,['--exit-new'],None)
 if trigger:add(fam+'_US',fam,args,['--extra-us','5','40_half'],None)
 if bind:add(fam+'_W',fam,args,['--name-risk','0.1','--total-risk',str(total)],None)
 if fam=='R':
  for immediate,switch in [(False,1),(True,0),(True,1)]:add(f'R_T{int(immediate)}_M{switch}',fam,args,(['--immediate'] if immediate else [])+['--market-switch',str(switch)],None)
record=dict(selection='corrected training only; complete win primary then mean net return and CAGR; negative results retained; fixed coarse and original one-layer fine scope, no outer tuning',base_cases=base_cases,cases=cases,preflight=preflight)
(O/'INTERACTION_TRAINING_PLAN.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(preflight,indent=2))
if __name__=='__main__' and '--run' in sys.argv:
 for row in cases:subprocess.run([sys.executable,str(O/'run_selection.py'),row['family']]+row['args']+row['extras'],cwd=R,check=True)
