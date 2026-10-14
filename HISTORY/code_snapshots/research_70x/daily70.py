"""Unsent next-session research orders using the locked new candidate state."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import pandas as pd
OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
sys.path.insert(0, str(ROOT / 'src'))
from data import load_panel, write_json, sha
from forward_validation import verify_frozen
from tracking_adapter import plan_orders
from signals import benchmark
from signals70_stage4 import features, targets
from revenue_current70 import inject, provenance


def generate(candidates, date):
    verify_frozen(ROOT)
    locked = json.loads((OUT / 'FREEZE70.json').read_text(encoding='utf-8'))
    for relative, expected in locked['code_hashes'].items():
        assert sha(ROOT / relative) == expected
    p = inject(load_panel(ROOT / 'cache/combined.npz'))
    if date <= p['dates'][-1]:
        raise ValueError('Preview date must be later than the last completed source session')
    f = features(p)
    for candidate in candidates:
        cfg = locked['selected'].get(candidate)
        if candidate != '0050' and cfg is None:
            raise ValueError('Unknown locked candidate')
        with np.load(OUT / 'forward/continuation' / candidate / 'cost_10bps/state.npz') as z:
            state = dict(z)
        weights = benchmark(p) if candidate == '0050' else targets(p, f, cfg)
        orders = plan_orders(state['qty'], state['marks'], float(state['cash']), weights[-1], .001, cfg=cfg)
        for order in orders:
            order.update(date=date, signal_date=str(p['dates'][-1]),
                         code=str(p['codes'][order['index']]), status='RESEARCH_PREVIEW_UNSENT')
        reserved = sum(o['reserved_cash'] for o in orders)
        assert len(orders) <= 15 and reserved <= float(state['cash']) + 1e-7
        folder = OUT / 'next_orders' / date
        folder.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(orders, columns=['date','signal_date','code','side','quantity',
            'limit_price','reserved_cash','status']).to_csv(folder / f'{candidate}.csv', index=False)
        write_json(folder / f'{candidate}_allocation.json', dict(
            candidate=candidate, signal_date=str(p['dates'][-1]), rule=cfg,
            cash=float(state['cash']), nav=float(state['cash'] + np.nansum(state['qty']*state['marks'])),
            target_invested_weight=float(weights[-1].sum()),
            revenue_current_snapshot=provenance(p),
            order_count=len(orders), reserved_cash=reserved, research_only=True,
            unit_convention='Fractional synthetic research units, no broker order sent'))
        print(folder / f'{candidate}.csv')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate', choices=['all','Candidate1','Candidate2','Candidate3','0050'], default='all')
    parser.add_argument('--date', required=True)
    args = parser.parse_args()
    generate(['Candidate1','Candidate2','Candidate3'] if args.candidate == 'all' else [args.candidate], args.date)
