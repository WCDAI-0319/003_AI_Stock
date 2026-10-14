"""Repeat frozen-rule validation after documented source-calendar correction."""
import json,sys,argparse
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from data import load_panel,write_json,sha
from forward_validation import verify_frozen,cost_states
from forward_data import build_forward
from signals import targets,features,benchmark,grid
from engine import simulate
from run_research import save_result,summary

def validate(cutoff='2026-10-12'):
    original=verify_frozen(ROOT)
    hist=ROOT/'history_corrected'; selected=json.loads((hist/'selected.json').read_text(encoding='utf-8'))
    configs={c['id']:c for c in grid()}
    new={label:configs[name] for label,name in selected.items()}
    old={label:cfg['id'] for label,cfg in original['selected'].items()}
    changed=old!=selected
    version=dict(original_frozen_at_utc=original['frozen_at_utc'],corrected_selection_locked_at_utc=datetime.now(timezone.utc).isoformat(),selected=new,old_selection=old,parameters_changed_from_original=changed,source_alignment_correction='77 historical and8 2026 declared dates absent observedmarket calendar; deferred neutrally to first laterobserved session; inputprices unchanged',earlier_2026_outcomes_already_seen=True,holdout_label='Corrected-source repeat verification of previouslyseen 2026; not a second independent virgin holdout',core_engine_sha256=sha(ROOT/'src/engine.py'),core_signal_sha256=sha(ROOT/'src/signals.py'),history_path='history_corrected',forward_path='forward_corrected',cutoff=cutoff)
    write_json(ROOT/'FINAL_VERSION.json',version)
    actual=json.loads((ROOT/'raw_2026/observed_session_calendar.json').read_text(encoding='utf-8'))
    p=build_forward(load_panel(ROOT/'cache/history_ca_aligned.npz'),cutoff=cutoff,known_trading_dates=actual['official_monthly_dates'])
    start=int(np.flatnonzero(np.char.startswith(p['dates'],'2026'))[0]);f=features(p);out=ROOT/'forward_corrected';out.mkdir(exist_ok=True)
    rows=[];annual=[]
    for label,cfg in {**new,'0050':None}.items():
        w=benchmark(p) if cfg is None else targets(p,f,cfg)
        for mode in ['fresh_1000000','continuation']:
            for bps in [5,10,25]:
                state=None
                if mode=='continuation':
                    with np.load(hist/label/f'cost_{bps}bps/state.npz') as z:state=dict(z)
                r=simulate(p,w,bps/10000,start=start,detailed=True,state=state)
                save_result(r,out/mode/label/f'cost_{bps}bps')
                rows.append(dict(mode=mode,candidate=label,cost_bps=bps,start_date=str(p['dates'][start]),end_date=str(p['dates'][-1]),opening_nav=r['initial_nav'],ending_nav=float(r['nav'][-1]),**summary(r)))
                annual.extend(dict(mode=mode,candidate=label,cost_bps=bps,year=y,annual_return=v) for y,v in r['metrics']['annual_returns'].items())
        print(f'Corrected source validation {label} complete',flush=True)
    pd.DataFrame(rows).to_csv(out/'kpi_comparison.csv',index=False);pd.DataFrame(annual).to_csv(out/'annual_returns.csv',index=False)
    write_json(ROOT/'PROGRESS.json',dict(stage='corrected_2026_validated',parameters_changed_from_original=changed,earlier_2026_outcomes_seen=True,next='final complete-ledger verification and report'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--cutoff',default='2026-10-12');a=ap.parse_args();validate(a.cutoff)
