"""Produce an unsent pre-open research batch from frozen rules and saved state."""
import argparse, json
import numpy as np
import pandas as pd
from data import ROOT, load_panel, write_json, sha
from signals import features, targets, benchmark
from engine import plan_orders

def generate(candidate,date):
    frozen=json.loads((ROOT/'FREEZE.json').read_text(encoding='utf-8'))
    for rel in ['src/engine.py','src/signals.py']:
        hashes={k.replace('\\','/'):v for k,v in frozen['code_hashes'].items()}
        if sha(ROOT/rel)!=hashes[rel]: raise ValueError('Frozen strategy hash mismatch')
    panel=load_panel(ROOT/'cache/combined.npz') if (ROOT/'cache/combined.npz').exists() else load_panel()
    if date<=str(panel['dates'][-1]): raise ValueError('Order date must follow latest completed session')
    statepath=ROOT/'forward/continuation'/candidate/'cost_10bps/state.npz'
    if not statepath.exists(): statepath=ROOT/'history'/candidate/'cost_10bps/state.npz'
    with np.load(statepath) as z: state=dict(z)
    w=benchmark(panel) if candidate=='0050' else targets(panel,features(panel),frozen['selected'][candidate])
    orders=plan_orders(state['qty'],state['marks'],float(state['cash']),w[-1],.001)
    for o in orders: o.update(code=str(panel['codes'][o['index']]),date=date,signal_date=str(panel['dates'][-1]),status='RESEARCH_PREVIEW_UNSENT')
    out=ROOT/'next_orders'/date; out.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(orders).to_csv(out/f'{candidate}.csv',index=False)
    nav=float(state['cash']+np.nansum(state['qty']*state['marks']))
    write_json(out/f'{candidate}_allocation.json',dict(candidate=candidate,signal_date=str(panel['dates'][-1]),cash=float(state['cash']),nav=nav,target_invested_weight=float(w[-1].sum()),reserved_cash=sum(o['reserved_cash'] for o in orders),order_count=len(orders),frozen_rule=frozen['selected'].get(candidate,'0050'),research_only=True,unit_convention='fractional/synthetic shares; broker ticks, whole shares, actual CA and settlement require live implementation'))
    print(out/f'{candidate}.csv')

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--candidate',choices=['Candidate1','Candidate2','Candidate3','0050'],required=True); ap.add_argument('--date',required=True); a=ap.parse_args(); generate(a.candidate,a.date)
