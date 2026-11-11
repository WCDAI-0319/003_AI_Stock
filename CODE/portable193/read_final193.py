#!/usr/bin/env python3
"""Read a validated terminal checkpoint without calculating or writing."""
import argparse,hashlib,json
from pathlib import Path

def digest(obj):return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_bytes())
def summarize(folder):
    folder=Path(folder);manifest=load(folder/'checkpoint193.json')
    required={'account.json','decision.json','next_state.json','market.npz'}
    if manifest.get('schema')!='strategy193.checkpoint.v1' or set(manifest['files'])!=required:raise ValueError('invalid checkpoint inventory')
    bootstrap=manifest.get('bootstrap',{})
    if bootstrap.get('classification')!='RETROSPECTIVE_MODEL_MIGRATION' or bootstrap.get('evidence_zip_sha256')!='abbafd8735866f54e145267bc27f9427a9364dc727cbef9c37dcb23a433d5e13':raise ValueError('missing retrospective bootstrap provenance')
    for name,expected in manifest['files'].items():
        if sha(folder/name)!=expected:raise ValueError('file hash mismatch: '+name)
    if sha(folder/'settlement.json')!=manifest['settlement_sha256']:raise ValueError('settlement hash mismatch')
    account=load(folder/'account.json');decision=load(folder/'decision.json');state=load(folder/'next_state.json');settlement=load(folder/'settlement.json')
    if decision.get('schema')!='strategy193.final.v1' or decision.get('status')!='FINAL_NO_NEXT_PLAN' or decision.get('orders')!=[] or state.get('stage')!='FINAL_SETTLED' or state.get('settled_date')!='2026-11-30' or account.get('signal_date')!='2026-11-30' or account.get('order_date') is not None or settlement.get('date')!='2026-11-30':raise ValueError('not a terminal checkpoint')
    if decision.get('account_sha256')!=digest(account) or decision.get('state_sha256')!=digest(state):raise ValueError('terminal binding mismatch')
    return {'date':settlement['date'],'nav':settlement['nav'],'broker_fills':settlement['broker_fills'],'positions':account['positions'],'bank_cash':account['bank_cash'],'trade_obligations':account['trade_obligations'],'status':'FINAL_READ_ONLY'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--checkpoint',required=True);a=p.parse_args();print(json.dumps(summarize(a.checkpoint),ensure_ascii=False))
