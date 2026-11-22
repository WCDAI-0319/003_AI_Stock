"""Materialize ADD from the first paper order using the admitted replay sources.

This is a retrospective reconciliation sidecar. The cloud Writer alone may
admit fresh official sources and write the single formal workbook.
"""
from copy import deepcopy
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / 'tw-add-paper-cutover-and-comparison-20261122'
sys.path.insert(0, str(PRIOR))

import numpy as np
from paper_rules import digest, ticket_key
import replay_paper as engine


def materialize(panel, start, seed, actions, names, context, *, snapshot_controller=True):
    captured = []

    def capture(plan, account, base, probe, planner, market_prefix):
        state = dict(
            strategy='ADD_PAPER_011', stage='POST_DECISION',
            last_signal_date=account['signal_date'], last_order_date=account['order_date'],
            market_prefix_sha256=engine.runtime.panel_hash(market_prefix),
            codes=market_prefix['codes'].astype(str).tolist(),
            p3={'current': base.current, 'good': base.good},
            probe={key: value.tolist() if isinstance(value, np.ndarray) else value
                   for key, value in vars(probe).items()
                   if key in ('current', 'good', 'nav', 'blocked', 'confirm', 'restore', 'bridge')},
            planner_ages=planner.ages.tolist(),
        )
        if set(state['probe']) != {'current','good','nav','blocked','confirm','restore','bridge'}:
            raise ValueError('incomplete postdecision replay state')
        # Live probe history is a mutable list shared by later loop iterations.
        persisted = deepcopy(state) if snapshot_controller else state
        captured.append(dict(plan=deepcopy(plan), account=deepcopy(account), controller=persisted))

    source = inspect.getsource(engine.replay)
    anchor = "        required = account['positions'].keys() | {o['code'] for o in tickets}"
    if source.count(anchor) != 1:
        raise ValueError('prior ADD planning seam no longer matches')
    source = source.replace(anchor, "        capture(plans[-1], account, base, probe, planner, prefix)"
                            + chr(10) + anchor, 1)
    env = dict(engine.__dict__, capture=capture)
    exec(compile(source, '<paper-first-order-frozen-add>', 'exec'), env)
    result = env['replay']('ADD', panel, start, seed, actions, names, context)
    if len(captured) != len(result['days']):
        raise ValueError('replay state count mismatch')
    previous = None
    for checkpoint, day in zip(captured, result['days'], strict=True):
        plan, account, state = (checkpoint[k] for k in ('plan','account','controller'))
        if plan['date'] != day['date'] or plan['signal'] != state['last_signal_date']:
            raise ValueError('order, controller and settlement dates differ')
        if previous:
            for field in ('positions','bank_cash','trade_obligations'):
                if account[field] != previous[field]:
                    raise ValueError('the next plan does not inherit prior settlement: ' + field)
        checkpoint['settlement'] = day
        previous = day
    if captured[0]['plan']['date'] != '2026-11-06' or captured[0]['account']['positions']:
        raise ValueError('first trade did not start with the original empty wallet')
    return captured


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    options = parser.parse_args()
    panel, start, seed, rights, names, evidence, old, _ = engine.use_sources()
    context = engine.signal_context(panel)
    trace = materialize(panel, start, seed, rights, names, context)
    expected = engine.read(options.reference)['ADD']
    for row, day, plan in zip(trace, expected['days'], expected['plans'], strict=True):
        if row['settlement'] != day:
            raise ValueError('archived ADD result mismatch on ' + day['date'])
        if list(map(ticket_key,row['plan']['tickets'])) != list(map(ticket_key,plan['tickets'])):
            raise ValueError('archived ADD orders differ on ' + day['date'])
    private = engine.ROOT/'DATA/local'/HERE.name
    dest = options.destination.resolve()
    if not dest.is_relative_to(private.resolve()):
        raise ValueError('checkpoint sidecar stays under the original task private data directory')
    dest.mkdir(parents=False, exist_ok=False)
    rows = []
    for row in trace:
        day = row['plan']['date']
        contents = engine.saved.canonical(row)
        path = dest / (day+'.json')
        path.write_bytes(contents)
        rows.append(dict(date=day, signal=row['plan']['signal'],
                         nav=round(float(row['settlement']['nav']),6),
                         tickets=len(row['plan']['tickets']), fills=len(row['settlement']['fills']),
                         state_sha256=sha256(contents).hexdigest()))
    receipt = dict(scope='RETROSPECTIVE_REPLAY_SIDE_CAR', formal_workbook_writable=False,
                   source_replay_sha256=digest(options.reference), program_sha256=digest(Path(__file__)),
                   source_cutoff='2026-11-20', first_order='2026-11-06', days=rows)
    (dest/'RECEIPT.json').write_bytes(engine.saved.canonical(receipt))
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
