"""Read and validate the saved first-session paper snapshot without changing it.

The caller supplies the latest closed trading date from an authorized calendar.
This reader does not calculate subsequent sessions or update any workbook.
"""
import argparse
import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASK = ROOT / 'RESULTS/paper-daily-source-resume-20261108'
WORKBOOK = 'libfile_ea05c6b0c0748191aaa68599e3f8ceff'
TOLERANCE = Decimal('0.00001')


def amount(value, label):
    if isinstance(value, bool) or value is None:
        raise ValueError(label + ' is unknown')
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(label + ' is invalid') from exc
    if not number.is_finite():
        raise ValueError(label + ' must be finite')
    return number


def iso(value, label):
    try:
        if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
            raise ValueError()
    except ValueError as exc:
        raise ValueError(label + ' must be an ISO date') from exc
    return value


def close(left, right, label):
    if abs(left - right) > TOLERANCE:
        raise ValueError(label + ' mismatch')


def inspect(raw, patch, latest_closed_date):
    iso(latest_closed_date, 'latest closed trading date')
    try:
        model = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError('invalid snapshot JSON') from exc
    if not isinstance(model, dict) or not isinstance(patch, dict):
        raise ValueError('snapshot and patch must be JSON objects')
    if (model.get('schema') != 'paper-daily.v1' or model.get('currency') != 'TWD'
            or model.get('status') != 'MODEL_SCENARIO'):
        raise ValueError('unsupported snapshot schema, currency or status')
    snapshot_date = iso(model.get('date'), 'snapshot date')
    if snapshot_date != '2026-11-06':
        raise ValueError('only the frozen 11/06 initial model snapshot is supported')
    if (patch.get('schema') != 'paper-workbook-semantic-patch.v1'
            or patch.get('workbook_id') != WORKBOOK
            or patch.get('date') != snapshot_date
            or patch.get('run_id') != model.get('run_id')
            or patch.get('source_sha256') != hashlib.sha256(raw).hexdigest()
            or patch.get('model_data') != model):
        raise ValueError('workbook patch source, identity or content mismatch')
    if model.get('actual_broker_fills') != 'UNKNOWN':
        raise ValueError('actual broker fill status must remain UNKNOWN')
    if 'benchmark_0050_pnl_twd' not in model:
        raise ValueError('0050 benchmark status must be explicit')
    if model['benchmark_0050_pnl_twd'] is not None:
        amount(model['benchmark_0050_pnl_twd'], '0050 benchmark PnL')
    fills = model.get('fills')
    if not isinstance(fills, list):
        raise ValueError('model fills must be a list')
    positions = {}
    keys = set()
    gross = fees = value = pnl = Decimal(0)
    for row in fills:
        key = row.get('ticket_id')
        code = row.get('code')
        if (not isinstance(key, int) or isinstance(key, bool) or key in keys
                or not isinstance(code, str) or not code.isalnum()
                or row.get('status') != 'MODEL_FILLED' or row.get('side') != 'BUY'
                or row.get('venue') not in ('BOARD', 'ODD_INTRADAY')):
            raise ValueError('unsupported, duplicate or invalid model fill')
        keys.add(key)
        quantity = amount(row.get('quantity'), 'fill quantity')
        price = amount(row.get('price_twd'), 'fill price')
        mark = amount(row.get('close_twd'), 'close price')
        fee = amount(row.get('cost_twd'), 'buy cost')
        if quantity <= 0 or quantity != quantity.to_integral_value() or price <= 0 or mark <= 0:
            raise ValueError('invalid fill quantity or price')
        close(fee, quantity * price * Decimal('0.0035'), 'buy cost')
        item_pnl = quantity * (mark - price) - fee
        close(amount(row.get('pnl_twd'), 'fill PnL'), item_pnl, 'fill PnL')
        positions[code] = positions.get(code, 0) + int(quantity)
        gross += quantity * price
        fees += fee
        value += quantity * mark
        pnl += item_pnl
    if positions != model.get('positions'):
        raise ValueError('position totals mismatch')
    bank = amount(model.get('bank_cash_twd'), 'bank cash')
    payable = amount(model.get('trade_payable_twd'), 'trade payable')
    if bank < 0 or payable < 0:
        raise ValueError('cash and payable must be nonnegative')
    close(payable, gross + fees, 'trade payable')
    if iso(model.get('trade_payable_due'), 'trade payable due') != '2026-11-10':
        raise ValueError('initial trade settlement date mismatch')
    close(amount(model.get('economic_cash_twd'), 'economic cash'), bank - payable, 'economic cash')
    close(amount(model.get('market_value_twd'), 'market value'), value, 'market value')
    close(amount(model.get('nav_twd'), 'NAV'), bank - payable + value, 'NAV')
    close(amount(model.get('cumulative_pnl_twd'), 'cumulative PnL'), pnl, 'cumulative PnL')
    if model.get('next_orders_status') != 'MODEL_PLANNED':
        raise ValueError('unsupported next-order state')
    if iso(model.get('next_session'), 'next session') != '2026-11-09':
        raise ValueError('initial next session mismatch')
    orders = model.get('next_orders')
    plan = model.get('next_plan')
    if not isinstance(orders, list) or not isinstance(plan, dict):
        raise ValueError('next plan is missing')
    reserved = Decimal(0)
    order_keys = set()
    planned_sells = {}
    for order in orders:
        key = (order.get('code'), order.get('side'), order.get('venue'))
        if (key in order_keys or not isinstance(key[0], str) or not key[0].isalnum()
                or key[1] not in ('BUY', 'SELL') or key[2] not in ('BOARD', 'ODD_INTRADAY')
                or order.get('status') != 'PLANNED'):
            raise ValueError('invalid or duplicate planned ticket')
        order_keys.add(key)
        quantity = amount(order.get('quantity'), 'planned quantity')
        limit = amount(order.get('limit_price'), 'planned limit')
        reserve = amount(order.get('reserved_cash'), 'ticket reservation')
        if quantity <= 0 or quantity != quantity.to_integral_value() or limit <= 0 or reserve < 0:
            raise ValueError('invalid planned quantity, limit or reservation')
        if key[1] == 'SELL':
            planned_sells[key[0]] = planned_sells.get(key[0], 0) + int(quantity)
            if planned_sells[key[0]] > positions.get(key[0], 0):
                raise ValueError('planned sale exceeds saved position')
        expected = quantity * limit * Decimal('1.0035') if key[1] == 'BUY' else Decimal(0)
        close(reserve, expected, 'ticket reservation')
        reserved += reserve
    close(reserved, amount(plan.get('reserved_cash_twd'), 'plan reservation'), 'plan reservation')
    if reserved > amount(plan.get('confirmed_buying_power_twd'), 'confirmed buying power') + TOLERANCE:
        raise ValueError('planned reservation exceeds confirmed buying power')
    if iso(plan.get('settlement_due_date'), 'next settlement date') != '2026-11-11':
        raise ValueError('next settlement date mismatch')
    stale = snapshot_date != latest_closed_date
    return dict(schema='paper-consumer-check.v1',
                status='BLOCKED_STALE_SNAPSHOT' if stale else 'SNAPSHOT_VALID_PARTIAL',
                snapshot_date=snapshot_date, latest_closed_trading_date=latest_closed_date,
                next_session=model['next_session'], model_fill_count=len(fills),
                planned_ticket_count=len(orders), actual_broker_fills='UNKNOWN',
                benchmark_0050_pnl_twd=model.get('benchmark_0050_pnl_twd'),
                snapshot_sha256=hashlib.sha256(raw).hexdigest(),
                patch_applied_by_reader=False,
                missing_for_legacy_contract=['plan_sealed_at', 'source_asof',
                    'original_orders_and_unfilled_reasons', 'full_settlement_and_entitlements',
                    'sellable_and_pending_positions', 'automatic_daily_producer'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--latest-closed-date', required=True,
                        help='latest closed trading date from a verified calendar, YYYY-MM-DD')
    args = parser.parse_args()
    try:
        raw = (TASK / 'latest.json').read_bytes()
        patch = json.loads((TASK / 'WORKBOOK_PATCH.json').read_bytes())
        result = inspect(raw, patch, args.latest_closed_date)
        manifest_path = TASK / 'PLAN_SOURCE_MANIFEST.json'
        manifest = json.loads(manifest_path.read_bytes())
        model = json.loads(raw)
        if hashlib.sha256(manifest_path.read_bytes()).hexdigest() != model['next_plan']['source_manifest_sha256']:
            raise ValueError('plan source manifest hash mismatch')
        for name, digest in manifest['files'].items():
            if Path(name).name != name or hashlib.sha256((TASK / name).read_bytes()).hexdigest() != digest:
                raise ValueError('plan source artifact hash mismatch')
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 2 if result['status'] == 'BLOCKED_STALE_SNAPSHOT' else 0
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps(dict(status='BLOCKED_INVALID_SOURCE', reason=str(exc)), ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
