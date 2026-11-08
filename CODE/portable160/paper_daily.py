"""Reconcile the frozen 2026-11-06 model run into a stable consumer payload.

This entry point does not advance the strategy beyond the saved first session.
That requires a separately validated next-session market/account snapshot.
"""
import argparse
import csv
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / 'RESULTS/c1-target-research-20261026/CURRENT_PLAN_EVIDENCE_20261105'
AUDIT = ROOT / 'RESULTS/paper-20261106-fill-pnl-20261107'
LOCAL = ROOT / 'DATA/local/paper-20261106-fill-pnl-20261107'
SOURCE_HASH = '640803a29e0ec937e96cbcc8b054ba36063f73acb852aa35336bb7ac62c59262'

sys.path.insert(0, str(ROOT / 'CODE/c1_execution_activation_20261014'))
from engine_activation import SettlementBook, execute_batch, round_price


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def money(value):
    return str(value)


def build():
    market_path = LOCAL / 'twse_daily.body'
    if sha(market_path) != SOURCE_HASH:
        raise ValueError('official 11/06 quote source hash mismatch')
    account = json.loads((PLAN / 'account.json').read_bytes())
    manifest = json.loads((PLAN / 'LOCAL_OUTPUT_MANIFEST.json').read_bytes())
    # The saved audit file independently binds the frozen order and account bytes.
    for name in ('account.json', 'orders.csv', 'next_state.json'):
        expected = manifest.get('files', {}).get(name)
        if not expected or sha(PLAN / name) != expected:
            raise ValueError('frozen source hash mismatch: ' + name)
    if any(account[key] for key in ('positions', 'pending_positions', 'trade_obligations', 'dividend_claims')):
        raise ValueError('saved opening account is not the expected empty book')
    with (PLAN / 'orders.csv').open(encoding='utf-8-sig', newline='') as handle:
        frozen = list(csv.DictReader(handle))
    codes = list(dict.fromkeys(row['code'] for row in frozen))
    if len(frozen) != 11 or len(codes) != 6:
        raise ValueError('unexpected frozen ticket inventory')
    doc = json.loads(market_path.read_bytes())
    if doc.get('stat') != 'OK' or doc.get('date') != '20261106':
        raise ValueError('quote source date or status mismatch')
    bars = {}
    for table in doc['tables']:
        for row in table.get('data', []):
            if row[0] in codes:
                if row[0] in bars:
                    raise ValueError('duplicate quote code')
                bars[row[0]] = row
    if set(bars) != set(codes):
        raise ValueError('missing model quote')
    batch = []
    for index, order in enumerate(frozen):
        code = order['code']
        row = bars[code]
        sign = -1 if '+' in row[9].split('>')[1] else 1
        previous = Decimal(row[8]) + sign * Decimal(row[10])
        batch.append(dict(code=code, index=codes.index(code), ordinal=index, ticket_id=index,
                          side=order['side'], quantity=int(order['quantity']),
                          limit_price=float(order['limit_price']), venue=order['venue'],
                          lower_limit=round_price(float(previous * Decimal('0.9')), 'SELL', code),
                          upper_limit=round_price(float(previous * Decimal('1.1')), 'BUY', code),
                          integer_ticket_proxy=True, preopen_funded=True, status='UNFILLED'))
    ohlc = [[float(v) for v in bars[c][5:9]] for c in codes]
    volume = [int(bars[c][2].replace(',', '')) for c in codes]
    quantity = np.zeros(len(codes))
    book = SettlementBook(float(account['bank_cash']), account['calendar'])
    fills = execute_batch(batch, ohlc, volume, quantity, book, account['order_date'],
                          0.0035, 'OHLC', 'preopen')
    fills.sort(key=lambda fill: fill['ticket_id'])
    if len(fills) != 11:
        raise ValueError('saved model run did not reproduce all 11 tickets')
    model = []
    positions = {}
    payable = Decimal(0)
    market_value = Decimal(0)
    for fill in fills:
        code = fill['code']
        shares = int(fill['quantity'])
        price = Decimal(str(fill['price']))
        close = Decimal(bars[code][8])
        gross = price * shares
        charge = gross * Decimal('0.0035')
        payable += gross + charge
        market_value += close * shares
        positions[code] = positions.get(code, 0) + shares
        model.append(dict(ticket_id=fill['ticket_id'] + 1, code=code, venue=fill['venue'],
                          side=fill['side'], quantity=shares, price_twd=money(price),
                          close_twd=money(close), cost_twd=money(charge),
                          price_source=fill['price_source'], status='MODEL_FILLED',
                          pnl_twd=money(close * shares - gross - charge)))
    with (AUDIT / 'MODEL_OHLC_FILLS.csv').open(encoding='utf-8-sig', newline='') as handle:
        saved = list(csv.DictReader(handle))
    if len(saved) != len(model):
        raise ValueError('saved model fill count mismatch')
    for old, new in zip(saved, model):
        if (old['code'] != new['code'] or old['venue'] != new['venue']
                or int(old['model_quantity']) != new['quantity']
                or Decimal(old['model_price_twd']) != Decimal(new['price_twd'])):
            raise ValueError('saved model fill mismatch')
    bank = Decimal(account['bank_cash'])
    economic_cash = bank - payable
    nav = economic_cash + market_value
    if payable != Decimal('860285.949075') or nav != Decimal('1059628.550925'):
        raise ValueError('saved model accounting mismatch')
    if abs(Decimal(str(book.economic_cash)) - economic_cash) > Decimal('0.00001'):
        raise ValueError('settlement book mismatch')
    return dict(schema='paper-daily.v1', date='2026-11-06', currency='TWD',
                run_id='003-20261106-frozen-ohlc', status='MODEL_SCENARIO',
                source=dict(quote_sha256=SOURCE_HASH, orders_sha256=sha(PLAN / 'orders.csv'),
                            prior_state_sha256=sha(PLAN / 'next_state.json'),
                            saved_fills_sha256=sha(AUDIT / 'MODEL_OHLC_FILLS.csv')),
                fills=model, positions=positions, bank_cash_twd=money(bank),
                trade_payable_due='2026-11-10', trade_payable_twd=money(payable),
                economic_cash_twd=money(economic_cash), market_value_twd=money(market_value),
                nav_twd=money(nav), cumulative_pnl_twd=money(nav-bank),
                benchmark_0050_pnl_twd=None, actual_broker_fills='UNKNOWN',
                next_session='2026-11-09',
                next_orders_status='BLOCKED_MISSING_VALIDATED_CONTINUATION_INPUTS',
                next_orders=None,
                limitations=['Opening limit-down fills and odd-lot prices are model assumptions.',
                             'The saved v2 controller must be resumed with validated 11/06 market, financial and action inputs.'])


def include_saved_plan(payload):
    folder = ROOT / 'RESULTS/paper-daily-source-resume-20261108'
    manifest = json.loads((folder / 'PLAN_SOURCE_MANIFEST.json').read_bytes())
    for name, expected in manifest['files'].items():
        if sha(folder / name) != expected:
            raise ValueError('saved plan file hash mismatch: ' + name)
    decision = json.loads((folder / '2026-11-09_decision.json').read_bytes())
    saved_state = json.loads((PLAN / 'next_state.json').read_bytes())
    if (decision['signal_date'] != payload['date']
            or decision['order_date'] != payload['next_session']
            or decision['initialization'] != 'CONTINUATION'
            or decision['input_state_sha256'] != saved_state['sha256']
            or abs(Decimal(str(decision['nav_at_prior_marks'])) - Decimal(payload['nav_twd'])) > Decimal('0.00001')
            or abs(Decimal(str(decision['confirmed_buying_power'])) - Decimal(payload['economic_cash_twd'])) > Decimal('0.00001')):
        raise ValueError('plan does not continue the saved model account and controller')
    with (folder / '2026-11-09_orders.csv').open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    orders = decision['orders']
    if len(rows) != len(orders):
        raise ValueError('plan order count mismatch')
    for row, order in zip(rows, orders):
        if (row['code'] != order['code'] or row['side'] != order['side']
                or int(row['quantity']) != int(order['quantity'])
                or Decimal(row['limit_price']) != Decimal(str(order['limit_price']))
                or row['venue'] != order['venue'] or row['status'] != order['status']):
            raise ValueError('plan order content mismatch')
    payload['next_orders_status'] = 'MODEL_PLANNED'
    payload['next_orders'] = rows
    payload['next_plan'] = dict(input_state_sha256=decision['input_state_sha256'],
                                settlement_due_date=decision['settlement_due_date'],
                                confirmed_buying_power_twd=str(decision['confirmed_buying_power']),
                                reserved_cash_twd=str(decision['reserved_cash']),
                                source_manifest_sha256=sha(folder / 'PLAN_SOURCE_MANIFEST.json'))
    payload['limitations'][1] = ('The 11/09 plan uses the 11/05 first-seen revenue snapshot and '
                                 '11/08 upcoming action observation; the market closes 11/06.')
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--include-plan', action='store_true',
                        help='include the separately verified saved 11/09 model plan')
    args = parser.parse_args()
    output = args.output.resolve()
    allowed = (ROOT / 'RESULTS/paper-daily-source-resume-20261108').resolve()
    if not output.is_relative_to(allowed):
        raise ValueError('output must remain inside this task directory')
    value = build()
    if args.include_plan:
        value = include_saved_plan(value)
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8')
    if output.exists():
        if output.read_bytes() != payload:
            raise FileExistsError('existing result differs; preserve it')
        print('UNCHANGED', output)
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as handle:
        handle.write(payload)
    print('CREATED', output)


if __name__ == '__main__':
    main()
