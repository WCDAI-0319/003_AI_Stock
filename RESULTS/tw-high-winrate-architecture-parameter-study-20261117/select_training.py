from pathlib import Path
import json,itertools
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];d=pd.read_csv(O/'PARAMETER_SURFACE.csv')
b=pd.read_csv(R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_plain_slots15_v2/daily_account.csv');b=b[b.date<='2021-12-31'];ep=pd.read_csv(R/'DATA/local/tw-193-longrun-robustness-alpha-20261117/independent_episodes/B0_000/position_episodes.csv.gz');ep=ep[(ep.status=='CLOSED')&(ep.end_date<='2021-12-31')];basewin=float((ep.model_return>0).mean());basecagr=float((b.nav.iloc[-1]/1e6)**(365.25/(pd.Timestamp(b.date.iloc[-1])-pd.Timestamp(b.date.iloc[0])).days)-1)
def coords(row):
 z=row.account.split('_');f=row.family
 if f=='FIXED':return (float(z[1][1:]),float(z[2][1:])),''
 if f=='US':return (float(z[1]),float(z[2])),z[3]
 if f in ('G','COREA','COREB'):return (float(z[1]),float(z[2])),''
 return (float(z[1]),),''
plans=[];diagnostics=[]
for family,g in d.groupby('family'):
 info={r.account:(r,coords(r)) for r in g.itertuples(index=False)};pairs=[]
 for a,z in itertools.combinations(info,2):
  x,(cx,ax)=info[a];y,(cy,ay)=info[z]
  differing=[i for i,(v,w) in enumerate(zip(cx,cy)) if v!=w]
  if ax!=ay or len(differing)!=1:continue
  k=differing[0]
  if any(qaction==ax and all(q[j]==cx[j] for j in range(len(cx)) if j!=k) and min(cx[k],cy[k])<q[k]<max(cx[k],cy[k]) for _,(q,qaction) in info.values()):continue
  enough=x.closed>=30 and y.closed>=30 and x.valid_experiment and y.valid_experiment
  stable=enough and min(x.winrate,y.winrate)>=basewin and min(x.mean_return,y.mean_return)>0 and (x.cagr-basecagr)*(y.cagr-basecagr)>=0
  diagnostics.append(dict(family=family,left=a,right=z,stable=bool(stable),sample_sufficient=bool(enough)))
  if stable:pairs.append((min(x.winrate,y.winrate),a,z,k))
 for _,a,z,k in sorted(pairs,reverse=True)[:3]:
  _,(cx,action)=info[a];_,(cy,_)=info[z];new=list(cx);new[k]=(cx[k]+cy[k])/2
  if family=='FIXED':args=[str(round(new[0])),str(new[1])]
  elif family=='US':args=[str(round(new[0])),str(round(new[1]))+'_'+action]
  elif family=='G':args=[str(round(new[0])),str(round(new[1]))]
  elif family in ('COREA','COREB'):args=[str(new[0]),str(round(new[1]))]
  else:args=[str(new[0]),'base']
  plans.append(dict(family=family,args=args,parents=[a,z],layer=1))
(O/'STABILITY_NEIGHBORHOODS.csv').write_text(pd.DataFrame(diagnostics).to_csv(index=False,lineterminator='\n'),encoding='utf-8',newline='\n')
core=d[d.family.isin(['COREA','COREB'])&(d.closed>=30)].sort_values(['winrate','mean_return','cagr'],ascending=False).iloc[0]
result=dict(training_only=True,cutoff='2021-12-31',base_win=basewin,base_cagr=basecagr,rule='adjacent pair; each >=30 closed; each positive expectancy; each win>=B0 train; CAGR deltas agree in sign; at most3 pairs per family; single midpoint layer',limitations='rule clarifies direction wording after seeing training but before any outer outcomes; not preregistered fresh OOS',fine=plans,williams_core=dict(account=core.account,family=core.family,args=[str(coords(core)[0][0]),str(int(coords(core)[0][1]))]),no_outer_results_used=True)
(O/'TRAINING_SELECTION.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(result,indent=2))
