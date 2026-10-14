"""Unsent pre-open research preview from final corrected rules and state."""
import sys,json,argparse
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from data import load_panel,write_json
from forward_validation import verify_frozen
from signals import features,targets,benchmark
from engine import plan_orders

def generate(candidate,date):
    verify_frozen(ROOT)
    final=json.loads((ROOT/'FINAL_VERSION.json').read_text(encoding='utf-8'))
    p=load_panel(ROOT/'cache/combined.npz')
    if date<=str(p['dates'][-1]):raise ValueError('Preview date must follow latest completed source session')
    with np.load(ROOT/final['forward_path']/'continuation'/candidate/'cost_10bps/state.npz') as z:state=dict(z)
    w=benchmark(p) if candidate=='0050' else targets(p,features(p),final['selected'][candidate])
    orders=plan_orders(state['qty'],state['marks'],float(state['cash']),w[-1],.001)
    for o in orders:o.update(date=date,signal_date=str(p['dates'][-1]),code=str(p['codes'][o['index']]),status='RESEARCH_PREVIEW_UNSENT')
    out=ROOT/'next_orders_final'/date;out.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(orders,columns=['date','signal_date','code','side','quantity','limit_price','reserved_cash','status']).to_csv(out/f'{candidate}.csv',index=False)
    write_json(out/f'{candidate}_allocation.json',dict(candidate=candidate,signal_date=str(p['dates'][-1]),cash=float(state['cash']),nav=float(state['cash']+np.nansum(state['qty']*state['marks'])),target_invested_weight=float(w[-1].sum()),reserved_cash=sum(o['reserved_cash'] for o in orders),order_count=len(orders),rule=final['selected'].get(candidate,'0050'),research_only=True,unit_convention='Fractional synthetic units; no broker order sent'))
    print(out/f'{candidate}.csv')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--candidate',choices=['Candidate1','Candidate2','Candidate3','0050'],required=True);ap.add_argument('--date',required=True);a=ap.parse_args();generate(a.candidate,a.date)
