from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name;rows=[];manifest={};eq={}
for meta in sorted(O.glob('*_train_v2.json')):
 if '_verify_' in meta.stem:continue
 d=json.loads(meta.read_text(encoding='utf-8'));folder=L/meta.stem;ep=pd.read_csv(folder/'own_completed_episodes.csv.gz');r=ep.return_pct;daily=pd.read_csv(folder/'daily_account.csv');fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str});cols=['date','code','side','quantity','price','fee','event_time','venue'];digest=hashlib.sha256(fills[cols].to_csv(index=False,lineterminator='\n').encode()+daily[['date','nav','cash']].to_csv(index=False,lineterminator='\n').encode()).hexdigest();representative=eq.setdefault(digest,meta.stem);fp=d['fingerprint'];states=np.load(folder/'core_states.npy');funnel=np.load(folder/'core_funnel.npy');buy=fills[fills.side.eq('BUY')]
 risk_path=folder/'risk_reservations.csv.gz'
 try:risk=pd.read_csv(risk_path)
 except pd.errors.EmptyDataError:risk=pd.DataFrame()
 rows.append(dict(account=meta.stem,family=fp['grid_family'],threshold=float(fp['grid_p1']),parameter=int(fp['grid_p2']),period='TRAIN_2017_2021',multiple=d['metrics']['asset_multiple'],cagr=d['metrics']['cagr'],mdd=d['metrics']['max_drawdown'],closed=len(ep),winrate=float((r>0).mean()),mean_net_return=float(r.mean()),median=float(r.median()),mean_cash=float((daily.cash/daily.nav).mean()),candidate_stock_days=int((states==1).sum()),confirmed_stock_days=int((states==2).sum()),slot_block_stock_days=int((funnel==4).sum()),risk_cut_intents=int((risk.allowed_qty<risk.wanted_qty-1e-9).sum()) if len(risk) else 0,representative=representative,unique_path=representative==meta.stem,trading_equivalence_sha256=digest,extras=json.dumps({k:fp.get(k) for k in ['score_kind','new_exit','immediate','market_switch','name_risk','total_risk','extra_US']})))
 manifest[meta.stem]=dict(result_sha256=hashlib.sha256((folder/'result.pkl').read_bytes()).hexdigest(),last_date=daily.date.iloc[-1],rows=len(daily),model_inputs=fp.get('model_inputs','EARLY_BOOTSTRAP_NO_HASH; selected model requires frozen prefix verification'))
pd.DataFrame(rows).to_csv(O/'PARAMETER_SURFACE.csv',index=False,lineterminator='\n');(O/'training_accounts.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n');print(pd.DataFrame(rows)[['account','cagr','closed','winrate','mean_net_return','unique_path']].to_string(index=False))
