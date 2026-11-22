"""Isolated 193/ADD comparison adapters. Inputs never modify the formal wallet."""
import ast
import inspect
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / 'RESULTS'
FEE = .001425
PROFILE_011 = dict(send=.05, fill=.05, odd=True, slip=.001)
SOURCES = {
    'priority': ('tw-b0-return-verification-and-improvement-20261121/priority.py',
                 ('ranked_reservations', 'install_priority')),
    'capacity': ('tw-193-executable-capacity-realistic-fills-20261112/replay_capacity.py',
                 ('past_volume', 'CapPlanner', 'patched_execution')),
    'fix': ('tw-193-oddlot-market-fill-integration-20261115/corrected_replay.py',
            ('make_corrected',)),
    'slots': ('tw-193-ignore-subshare-position-cap-20261112/subshare.py',
              ('occupied_codes', 'filter_orders')),
    'mapping': ('tw-193-uncapped-actions-holdings-policy-20261112/uncapped.py',
                ('map_unlimited', 'unlock_quality_planner', 'SlotPlanner')),
}


def digest(path):
    with path.open('rb') as stream:
        import hashlib
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def prior_definitions(source, **globals_):
    relative, keys = SOURCES[source]
    path = RESULTS / relative
    contents = path.read_text(encoding='utf-8')
    parsed = ast.parse(contents)
    nodes = [node for node in parsed.body if getattr(node, 'name', None) in keys]
    if {node.name for node in nodes} != set(keys):
        raise ValueError('missing prior definitions: ' + relative)
    # Keep line mapping for the adopted compiler-based fill amendment.
    import linecache
    linecache.cache[str(path)] = (len(contents), None, contents.splitlines(keepends=True), str(path))
    scope = dict(globals_, __name__='paper_add_prior_' + source)
    exec(compile(ast.Module(nodes, []), str(path), 'exec'), scope)
    return scope


def execution_011(simulate, original, replace_once, tax):
    cost = SimpleNamespace(tr=SimpleNamespace(rt=SimpleNamespace(simulate=original)),
                           old=SimpleNamespace(replace_once=replace_once))
    prior = prior_definitions('capacity', cost=cost, np=np, pd=pd, Path=Path)
    fixed = prior_definitions('fix', inspect=inspect)['make_corrected']
    simulate.__globals__['tax_amount'] = lambda code, side, value: tax(code, side) * value
    return fixed(prior['patched_execution'])(simulate, PROFILE_011), prior['CapPlanner']


def attach_planner(quality, kernel, stock, dates, panel, capacity, priority):
    if priority == '193_011':
        return capacity(quality, panel, PROFILE_011), kernel.map_tickets, None
    import math
    import textwrap
    import types
    from collections import defaultdict

    slots = prior_definitions('slots', math=math)
    mapping = prior_definitions('mapping', inspect=inspect, map_tickets=kernel.map_tickets,
                                textwrap=textwrap, types=types, limit_new_positions=slots['filter_orders'])
    wrapped = mapping['unlock_quality_planner'](quality)
    slot_planner = mapping['SlotPlanner'](wrapped, 15)
    bounded = capacity(slot_planner, panel, PROFILE_011)
    installer = prior_definitions('priority', inspect=inspect, np=np, textwrap=textwrap,
                                  MethodType=types.MethodType, defaultdict=defaultdict, EPS=1e-7)
    notes = installer['install_priority'](wrapped, priority, stock, dates, bounded.average)
    return bounded, mapping['map_unlimited'], (notes, slot_planner.blocked)


def settle_adapter(daily_settlement, executor, replace_once, reserve, unlimited):
    source = inspect.getsource(daily_settlement.settle_session)
    source = replace_once(source, "float(o['quantity']) * float(o['limit_price']) * 1.0035", 'reserve(o, fee)')
    source = replace_once(source, "trade_date, .0035, 'OHLC'", "trade_date, fee, 'OHLC'")
    if unlimited:
        source = replace_once(source, 'if len(orders) > 15:', 'if len(orders) > 2 * len(codes):')
    scope = dict(daily_settlement.__dict__, execute_batch=executor, reserve=reserve, fee=FEE)
    exec(compile(source, '<isolated-paper-fee-settlement>', 'exec'), scope)
    return scope['settle_session']


def ticket_key(ticket):
    return tuple(ticket[k] for k in ('code', 'side', 'venue', 'quantity', 'limit_price'))


def settle_and_verify(settle, account, orders, bars, day, calendar, actions, commission, tax):
    record = settle(account, orders, bars, day, calendar, actions)
    pending = sum(float(row['amount']) for row in record['trade_obligations'])
    previous_due = sum(float(row['amount']) for row in account['trade_obligations'] if row['due'] <= day)
    if abs(float(account['bank_cash']) + previous_due - float(record['bank_cash'])) > 1e-6:
        raise ValueError('bank cash mismatch on ' + day)
    if abs(float(record['nav']) - (float(record['bank_cash']) + pending + float(record['market_value']))) > 1e-6:
        raise ValueError('NAV mismatch on ' + day)
    t2 = calendar[calendar.index(day) + 2]
    fills = record['fills']
    inventory = dict(account['positions'])
    remaining = sum(float(x['amount']) for x in account['trade_obligations'] if x['due'] > day)
    for fill in fills:
        gross = fill['notional']
        fee = commission(fill, gross, FEE) + gross * tax(fill['code'], fill['side'])
        if abs(fee - fill['fee']) > 1e-6 or fill['settlement_date'] != t2:
            raise ValueError('terms mismatch on ' + day)
        code = fill['code']
        signed = 1 if fill['side'] == 'BUY' else -1
        inventory[code] = inventory.get(code, 0) + signed * int(fill['quantity'])
        remaining -= signed * gross + fee
    if {c: q for c, q in inventory.items() if q} != record['positions'] or abs(remaining-pending) > 1e-6:
        raise ValueError('trade ledger mismatch on ' + day)
    return record
