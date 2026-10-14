"""Frozen rules only; fresh cash and carried-state 2026 results kept separate."""
import json
import numpy as np
import pandas as pd
from data import ROOT, load_panel, write_json, sha
from signals import features, targets, benchmark
from engine import simulate
from run_research import save_result, summary

def verify_frozen(root=ROOT):
    """Core rules remain immutable; explicitly record only adapter/validation repairs."""
    root=__import__('pathlib').Path(root)
    frozen=json.loads((root/'FREEZE.json').read_text(encoding='utf-8'))
    repairs={};rp=root/'POST_FREEZE_DATA_REPAIR.json'
    allowed={'src/forward_data.py','src/forward_validation.py'}
    if rp.exists():
        log=json.loads(rp.read_text(encoding='utf-8'))
        if log.get('original_freeze_sha256')!=sha(root/'FREEZE.json') or log.get('strategy_rules_changed') is not False:
            raise RuntimeError('Invalid data-only repair record')
        repairs=log.get('files',{})
        if not set(repairs).issubset(allowed): raise RuntimeError('Data repair cannot change frozen strategy')
    for path,digest in frozen['code_hashes'].items():
        rel=path.replace('\\','/')
        if rel in repairs:
            record=repairs[rel]
            if record.get('original_sha256')!=digest or record.get('category')!='data_transport_or_parser':
                raise RuntimeError('Repair does not match frozen infrastructure')
            digest=record['current_sha256']
        if sha(root/path)!=digest: raise RuntimeError(f'Frozen code changed: {path}; disclose modification before validation')
    return frozen

def cost_states(label,mode,costs,root=ROOT):
    states={}
    for bps in costs:
        states[bps]=None
        if mode=='continuation':
            with np.load(root/'history'/label/f'cost_{bps}bps/state.npz') as z:states[bps]=dict(z)
    return states

def validate(cutoff='2026-10-12'):
    frozen=verify_frozen()
    from forward_data import build_forward
    calendar_path=ROOT/'raw_2026/observed_session_calendar.json'
    if not calendar_path.exists():calendar_path=ROOT/'raw_2026/calendar_evidence.json'
    calendar=json.loads(calendar_path.read_text(encoding='utf-8')) if calendar_path.exists() else {}
    known=calendar.get('official_monthly_dates',calendar.get('known_trading_dates'))
    p=build_forward(load_panel(),cutoff=cutoff,known_trading_dates=known)
    starts=np.flatnonzero(np.char.startswith(p['dates'],'2026'))
    if not len(starts): raise RuntimeError('No 2026 quotes available; historical deliverables remain preserved')
    start=int(starts[0]); f=features(p); out=ROOT/'forward'; out.mkdir(exist_ok=True)
    rows=[]; annual=[]
    for label,cfg in {**frozen['selected'],'0050':None}.items():
        w=benchmark(p) if cfg is None else targets(p,f,cfg)
        for mode in ['fresh_1000000','continuation']:
            states=cost_states(label,mode,[5,10,25])
            for bps in [5,10,25]:
                r=simulate(p,w,bps/10000,start=start,detailed=True,state=states[bps])
                save_result(r,out/mode/label/f'cost_{bps}bps')
                rows.append(dict(mode=mode,candidate=label,cost_bps=bps,start_date=str(p['dates'][start]),end_date=str(p['dates'][-1]),opening_nav=r['initial_nav'],ending_nav=float(r['nav'][-1]),**summary(r)))
                annual.extend(dict(mode=mode,candidate=label,cost_bps=bps,year=y,annual_return=v) for y,v in r['metrics']['annual_returns'].items())
        print(f'2026 fixed-rule validation {label} saved',flush=True)
    pd.DataFrame(rows).to_csv(out/'kpi_comparison.csv',index=False)
    pd.DataFrame(annual).to_csv(out/'annual_returns.csv',index=False)
    write_json(ROOT/'PROGRESS.json',dict(stage='2026_validated',cutoff=str(p['dates'][-1]),strategy_changes_after_2026=0,next='final independent ledger audit and report'))

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--cutoff',default='2026-10-12');a=ap.parse_args();validate(a.cutoff)
