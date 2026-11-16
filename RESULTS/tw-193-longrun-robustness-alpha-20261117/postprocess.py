from pathlib import Path
import json,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
ids=json.loads((O/'account_identities.json').read_text(encoding='utf-8'));rows=[]
for key,meta in ids.items():
 d=pd.read_csv(R/meta['path']/'daily_account.csv');ep=pd.read_csv(L/'independent_episodes'/key/'position_episodes.csv.gz');ep.end_date=ep.end_date.fillna('').astype(str)
 for label,start,end in [('train','2017-01-03','2021-12-31'),('diagnostic','2022-01-01','2023-12-31'),('sensitivity','2024-01-01','2025-12-31')]:
  g=d[d.date.between(start,end)];i=g.index[0];capital=1e6 if i==0 else d.nav.iloc[i-1];mult=g.nav.iloc[-1]/capital;sub=ep[(ep.status=='CLOSED')&ep.end_date.between(start,end)]
  rows.append(dict(account=key,segment=label,multiple=mult,cagr=mult**(365.25/((pd.Timestamp(g.date.iloc[-1])-pd.Timestamp(g.date.iloc[0])).days+1))-1,mean_cash=(g.cash/g.nav).mean(),closed_by_exit=len(sub),winrate=(sub.model_return>0).mean() if len(sub) else None,training_admitted=label=='train'))
pd.DataFrame(rows).to_csv(O/'temporal_validation.csv',index=False)
r=pd.read_csv(O/'rights_materiality.csv',dtype={'profile':str,'code':str});r['instantaneous_NAV_change_if_existing_units_factor_plus_1pct']=r.exposure*.01;r['interpretation']='local marked exposure derivative only; no true loss bound or path replay';r.to_csv(O/'rights_sensitivity.csv',index=False)
pd.read_csv(R/'RESULTS/tw-193-baseline-validation-package-20261116/performance_comparison.csv',dtype={'account':str}).to_csv(O/'reused_execution_factors.csv',index=False)
