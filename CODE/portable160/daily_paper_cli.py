"""Run one pre-sourced daily paper session without overwriting a checkpoint.

The source manifest and checkpoint must be prepared by the caller. This command
does not obtain sources, schedule itself or communicate with Google Drive.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from daily_continuation import continue_session
from official_inputs import action_factors, calendar_axes, quotes, roc_date
from strategy160.runtime import read_market


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def checked_checkpoint(folder):
    manifest = read_json(folder / 'checkpoint.json')
    if manifest.get('schema') != 'paper-checkpoint.v1':
        raise ValueError('unsupported checkpoint schema')
    expected = {'account.json', 'decision.json', 'next_state.json', 'market.npz'}
    if set(manifest['files']) != expected:
        raise ValueError('checkpoint file inventory mismatch')
    for name, expected_hash in manifest['files'].items():
        if file_hash(folder / name) != expected_hash:
            raise ValueError('checkpoint file hash mismatch: ' + name)
    if 'settlement_sha256' in manifest and file_hash(folder / 'settlement.json') != manifest['settlement_sha256']:
        raise ValueError('checkpoint settlement hash mismatch')
    return manifest


def source_files(manifest_path, trade_day):
    manifest = read_json(manifest_path)
    if manifest.get('schema') != 'paper-sources.v1' or manifest['trade_date'] != trade_day:
        raise ValueError('source manifest schema/date mismatch')
    endpoints = {
        'quotes': ('www.twse.com.tw', '/rwd/zh/afterTrading/MI_INDEX'),
        'actions': ('www.twse.com.tw', '/rwd/en/exRight/TWT49U'),
        'upcoming': ('openapi.twse.com.tw', '/v1/exchangeReport/TWT48U_ALL'),
        'revenue_current': ('openapi.twse.com.tw', '/v1/opendata/t187ap05_L'),
        'revenue_previous': ('openapi.twse.com.tw', '/v1/opendata/t187ap05_L'),
        'companies_current': ('openapi.twse.com.tw', '/v1/opendata/t187ap03_L'),
        'companies_previous': ('openapi.twse.com.tw', '/v1/opendata/t187ap03_L'),
        'calendar': ('openapi.twse.com.tw', '/v1/holidaySchedule/holidaySchedule'),
    }
    if set(manifest['sources']) != set(endpoints):
        raise ValueError('source manifest inventory mismatch')
    from urllib.parse import urlparse
    results, identities = {}, {}
    for name, (host, path) in endpoints.items():
        item = manifest['sources'][name]
        body = (manifest_path.parent / item['body']).resolve()
        receipt_path = (manifest_path.parent / item['receipt']).resolve()
        receipt = read_json(receipt_path)
        parsed = urlparse(receipt['url'])
        if parsed.scheme != 'https' or parsed.hostname != host or parsed.path != path:
            raise ValueError('unexpected source endpoint: ' + name)
        if receipt.get('status', receipt.get('http_status')) != 200 or file_hash(body) != receipt['sha256']:
            raise ValueError('source receipt mismatch: ' + name)
        timestamp = receipt.get('captured_utc', receipt.get('finished_utc'))
        captured = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        if captured.tzinfo is None or captured > datetime.now(timezone.utc):
            raise ValueError('invalid source capture time: ' + name)
        if name in {'quotes', 'actions', 'upcoming', 'revenue_current', 'companies_current'}:
            local = captured.astimezone(ZoneInfo('Asia/Taipei'))
            if local.date().isoformat() != trade_day:
                raise ValueError('current source not captured on trade day: ' + name)
            if name == 'quotes' and local.time() < time(13, 30):
                raise ValueError('quote source predates close')
        results[name] = read_json(body)
        identities[name] = {'receipt_sha256': file_hash(receipt_path), 'body_sha256': file_hash(body)}
    return manifest, results, identities


def validate_sources(checkpoint, account, market_path, manifest, source):
    day = account['order_date']
    old = read_market(checkpoint / 'market.npz')
    panel = read_market(market_path)
    if str(old['dates'][-1]) != account['signal_date'] or str(panel['dates'][-1]) != day:
        raise ValueError('market dates do not match checkpoint')
    if not np.array_equal(old['codes'], panel['codes']):
        raise ValueError('market code universe changed')
    codes = panel['codes'].astype(str).tolist()
    data = quotes(source['quotes'], day)
    for key in ['open', 'high', 'low', 'close', 'volume']:
        expected = np.array([data.get(code, {}).get(key, float('nan')) for code in codes])
        if not np.array_equal(panel[key][-1], expected, equal_nan=True):
            raise ValueError('market row differs from verified quotes: ' + key)
    start, end = manifest['actions_start'], manifest['actions_end']
    expected_actions = action_factors(source['actions'], start, end, [day], codes)[0]
    if not np.array_equal(panel['actions'][-1], expected_actions):
        raise ValueError('market action factors differ from verified source')
    trade_actions = [row[1] for row in source['actions']['data'] if roc_date(row[0]) == day]
    if source['revenue_previous'] != source['revenue_current']:
        raise ValueError('changed revenue requires first-seen review')
    previous_companies = source['companies_previous']
    keys = list(previous_companies[0])
    def eligible(rows):
        return {r[keys[1]] for r in rows if r[keys[4]].strip() in ('－', '-')
                and re.fullmatch('[1-9][0-9]{3}', r[keys[1]])}
    if eligible(previous_companies) != eligible(source['companies_current']):
        raise ValueError('changed company universe requires review')
    for key in ['eligible', 'revenue_yoy_pct', 'prior_revenue_yoy_pct', 'revenue_available_at']:
        if not np.array_equal(panel[key][-1], old[key][-1], equal_nan=key not in {'eligible', 'revenue_available_at'}):
            raise ValueError('appended field differs from admitted prior snapshot: ' + key)
    age = old['revenue_age_days'][-1].copy()
    age[np.isfinite(age)] += (date.fromisoformat(day) - date.fromisoformat(account['signal_date'])).days
    if not np.array_equal(panel['revenue_age_days'][-1], age, equal_nan=True):
        raise ValueError('revenue age not advanced by calendar days')
    calendar_start, calendar_end = day, manifest['calendar_end']
    trading, settlement = calendar_axes(source['calendar'], calendar_start, calendar_end, {})
    if day not in trading or len(trading) < 2:
        raise ValueError('trade day or next trading day missing')
    def extend(previous, current):
        for day_value in current:
            if day_value <= previous[-1] and day_value not in previous:
                raise ValueError('calendar conflict')
        for day_value in previous:
            if calendar_start <= day_value <= calendar_end and day_value not in current:
                raise ValueError('calendar conflict')
        return previous + [day_value for day_value in current if day_value > previous[-1]]
    old_trading = account['trading_calendar']
    full_trading = extend(old_trading, trading)
    full_settlement = extend(account['calendar'], settlement)
    next_day = trading[trading.index(day) + 1]
    next_actions = [r['Code'] for r in source['upcoming'] if roc_date(r['Date']) == next_day and r['Code'] in codes]
    return full_trading, full_settlement, trade_actions, next_actions


def prepare_market(checkpoint, account, manifest, source, output):
    """Append a source-derived row; validate_sources checks the completed panel."""
    day = account['order_date']
    panel = read_market(checkpoint / 'market.npz')
    if str(panel['dates'][-1]) != account['signal_date']:
        raise ValueError('checkpoint market date does not match account')
    codes = panel['codes'].astype(str).tolist()
    data = quotes(source['quotes'], day)
    factor = action_factors(source['actions'], manifest['actions_start'],
                            manifest['actions_end'], [day], codes)[0]
    for key in ['open', 'high', 'low', 'close', 'volume']:
        row = np.array([data.get(code, {}).get(key, float('nan')) for code in codes])
        panel[key] = np.concatenate((panel[key], row[None, :]), axis=0)
    panel['actions'] = np.concatenate((panel['actions'], factor[None, :]), axis=0)
    for key in ['eligible', 'revenue_yoy_pct', 'prior_revenue_yoy_pct', 'revenue_available_at']:
        panel[key] = np.concatenate((panel[key], panel[key][-1:]), axis=0)
    age = panel['revenue_age_days'][-1:].copy()
    age[np.isfinite(age)] += (date.fromisoformat(day) - date.fromisoformat(account['signal_date'])).days
    panel['revenue_age_days'] = np.concatenate((panel['revenue_age_days'], age), axis=0)
    panel['dates'] = np.append(panel['dates'], day)
    np.savez_compressed(output, **panel)


def commit_result(output_root, day, request, result, market_path):
    """Commit a date directory under an exclusive lock; matching reruns are NOOP."""
    output_root.mkdir(parents=True, exist_ok=True)
    destination = output_root / day
    lock_root = output_root / '.locks'
    lock_root.mkdir(exist_ok=True)
    lock = lock_root / day
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError('session locked; inspect previous run') from exc
    try:
        if destination.exists():
            saved = checked_checkpoint(destination)
            if saved.get('request') != request:
                raise ValueError('session already exists with different inputs')
            return 'NOOP'
        temporary = Path(tempfile.mkdtemp(prefix='.' + day + '-', dir=output_root))
        for key, name in [('account', 'account.json'), ('decision', 'decision.json'),
                          ('next_state', 'next_state.json'), ('settlement', 'settlement.json')]:
            (temporary / name).write_text(json.dumps(result[key], ensure_ascii=False, indent=2,
                                                      allow_nan=False) + '\n', encoding='utf8')
        (temporary / 'market.npz').write_bytes(market_path.read_bytes())
        names = ['account.json', 'decision.json', 'next_state.json', 'market.npz']
        checkpoint = {'schema': 'paper-checkpoint.v1', 'request': request,
                      'files': {name: file_hash(temporary / name) for name in names},
                      'settlement_sha256': file_hash(temporary / 'settlement.json')}
        if 'source_identities' in request:
            checkpoint['source_baseline'] = {
                'revenue_sha256': request['source_identities']['revenue_current']['body_sha256'],
                'companies_sha256': request['source_identities']['companies_current']['body_sha256'],
            }
        (temporary / 'checkpoint.json').write_text(json.dumps(checkpoint, indent=2) + '\n', encoding='utf8')
        os.rename(temporary, destination)
        return 'COMMITTED'
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--market', type=Path)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    temporary_market = None
    try:
        checkpoint = checked_checkpoint(args.checkpoint)
        account = read_json(args.checkpoint / 'account.json')
        decision = read_json(args.checkpoint / 'decision.json')
        day = account['order_date']
        manifest, sources, source_identities = source_files(args.sources, day)
        baseline = checkpoint.get('source_baseline', {})
        if (baseline.get('revenue_sha256') != source_identities['revenue_previous']['body_sha256']
                or baseline.get('companies_sha256') != source_identities['companies_previous']['body_sha256']):
            raise ValueError('prior sources differ from checkpoint baseline')
        if args.market is None:
            fd, name = tempfile.mkstemp(prefix='paper-market-', suffix='.npz')
            os.close(fd)
            temporary_market = Path(name)
            prepare_market(args.checkpoint, account, manifest, sources, temporary_market)
            market_path = temporary_market
        else:
            market_path = args.market
        axes = validate_sources(args.checkpoint, account, market_path, manifest, sources)
        request = {'checkpoint_sha256': file_hash(args.checkpoint / 'checkpoint.json'),
                   'sources_sha256': file_hash(args.sources), 'market_sha256': file_hash(market_path),
                   'source_identities': source_identities}
        result = continue_session(account, decision, args.checkpoint / 'next_state.json', market_path, *axes)
        status = commit_result(args.output_root, day, request, result, market_path)
        print(json.dumps({'status': status, 'trade_date': day, 'next_date': result['account']['order_date']}))
        return 0
    except (ValueError, KeyError, OSError, ArithmeticError, TypeError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 2
    finally:
        if temporary_market is not None:
            temporary_market.unlink(missing_ok=True)


if __name__ == '__main__':
    raise SystemExit(main())
