from pathlib import Path
import json,pandas as pd,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[1];ids=json.loads((O/'account_identities.json').read_text(encoding='utf-8'));k=pd.read_csv(O/'KPI.csv',dtype={'profile':str});rows=[];bases={}
for profile in ['000','001','011']:
 b=pd.read_csv(R/ids['B0_'+profile]['path']/'preopen_state.csv.gz',dtype={'code':str});bases[profile]=b[['date','code','target_weight']].rename(columns={'target_weight':'B0_target'})
for key,item in ids.items():
 label,profile=key.rsplit('_',1)
 if label not in ('COREA','COREB','COREB_G','COREB_US','COREB_NAME5','WILLIAMS'):continue
 folder=R/item['path'];d=pd.read_csv(folder/'preopen_state.csv.gz',dtype={'code':str});d=d.merge(bases[profile],on=['date','code'],how='left');d.B0_target=d.B0_target.fillna(0)
 f=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str});buys=f[f.side.eq('BUY')].merge(d[['date','code','prior_units','B0_target']],on=['date','code'],how='left')
 r=k[(k.mechanism==label)&(k.profile==profile)].iloc[0].to_dict();r.update(architecture='INDEPENDENT_'+label,positive_target_code_days_not_in_B0=int(((d.target_weight>0)&(d.B0_target<=0)).sum()),actual_buy_tickets_where_B0_no_target=int((buys.B0_target<=0).sum()),first_buy_tickets=int((buys.prior_units<1).sum()),add_tickets=int((buys.prior_units>=1).sum()))
 rows.append(r)
# Preserve the attack baseline and module settings as explicit architecture controls.
for r in k[k.mechanism.isin(['B0','G','US','FIXED','ATR','PEAK','0050'])].to_dict('records'):r['architecture']='CONTROL' if r['mechanism'] in ('B0','0050') else '193_MODULE';rows.append(r)
pd.DataFrame(rows).to_csv(O/'ARCHITECTURE_COMPARISON.csv',index=False,lineterminator='\n');print('ARCHITECTURE PROVENANCE CHECKS',len(rows))
