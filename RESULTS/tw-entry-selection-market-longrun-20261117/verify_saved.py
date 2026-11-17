from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
reg=json.loads((O/'FROZEN_OUTER_REGISTRY.json').read_text(encoding='utf-8'));mapping=json.loads((O/'OUTER_ACCOUNT_MAP.json').read_text(encoding='utf-8'));assert set(mapping)=={x['label']+'_'+p for x in reg['cases'] for p in reg['profiles']};rows=[];seen={}
for key,item in sorted(mapping.items()):
 folder=R/item['path'];assert folder.name.endswith('_v2');assert sha(folder/'result.pkl')==item['result_sha256'];fp=json.loads((folder/'EXECUTION.json').read_text(encoding='utf-8'));assert fp['runner_sha256']==sha(O/'run_selection.py')==reg['source_hashes']['run_selection.py'];assert fp['policy_sha256']==sha(O/'policy.py')==reg['source_hashes']['policy.py']
 for name,digest in fp['model_inputs'].items():assert sha((O if name.endswith('.py') else L)/name)==digest
 d=pd.read_csv(folder/'daily_account.csv');assert len(d)==2194 and d.date.iloc[-1]=='2025-12-31';states=np.load(folder/'core_states.npy',mmap_mode='r');leaks=int(((states[1:]==4)&(states[:-1]==2)).sum());assert leaks==0,'first-HOLD exit confirmation leaked from prior episode'
 fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str});digest=hashlib.sha256(fills[['date','code','side','quantity','price','fee','event_time','venue']].to_csv(index=False,lineterminator='\n').encode()+d[['date','nav','cash']].to_csv(index=False,lineterminator='\n').encode()).hexdigest();representative=seen.setdefault(digest,key);rows.append(dict(account=key,economic_path_sha256=digest,representative=representative,first_hold_exit_counter_leaks=leaks,model_hashes_exact=True,full_dates_sealed=True))
pd.DataFrame(rows).to_csv(O/'FULL_PATH_EQUIVALENCE.csv',index=False,lineterminator='\n');prefix=pd.read_csv(O/'TRAINING_PREFIX_EQUIVALENCE.csv');assert len(prefix)==len(reg['cases']) and prefix.NAV_FEES_EXACT.all();audit=json.loads((O/'AUDIT.json').read_text(encoding='utf-8'));assert len(audit)==len(mapping)+6
result=dict(status='PASS',corrected_accounts=len(mapping),independent_audited_accounts=len(audit),exact_training_prefixes=len(prefix),distinct_full_paths=len(seen),all_core_runner_array_hashes_exact=True,first_hold_exit_counter_leaks=0,source_critical_hashes={f:sha(O/f) for f in ['selection_core.py','run_selection.py','policy.py','panel_rules.py']},v1_results_superseded=True,v1_outer_previously_seen=True,formal_certification='RESTRICTED_PROXY_ONLY',not_changed=['2026 seal','paper ledger','paper schedules','LIVE','Champion','central paper INPUT/STATE'])
(O/'SAVED_VALIDATION.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(result,indent=2))
