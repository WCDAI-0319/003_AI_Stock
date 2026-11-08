"""Analyze the fixed January TWSE foreign-flow source sample, with a one-session lag."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'DATA/local/tw-foreign-flow-g-reentry-shadow-20261108'
OUT = ROOT / 'RESULTS/tw-foreign-flow-g-reentry-shadow-20261108'
PANEL = ROOT / 'RESULTS/c1-state-coverage-20261019/panel_data/eddca1298c0f2270997db292/classifications.npz'
FEATURES = ROOT / 'DATA/local/c1-data-integrity-repair-20261021/controller_features.npz'
PANEL_HASH = '89e50dfc5cff5cdb181bfc44a7a3f18e4d6f5820025ec8620c45fda13a6f11cd'
FEATURE_HASH = '22299f2e0e4a86526f1e9ed552363184e744359e0b3fc4506932b5df65d88135'
ACCOUNT = ROOT / 'RESULTS/c1-target-research-20261026/ledgers/60ce875748ded23e26ec4d2b/daily_account.csv'
ACCOUNT_HASH = '3d09c3dbccea6929010b904610cffa7e5c5880da08beac3462d8a128aa40e159'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_source(alias):
    body = RAW / (alias + '.body')
    receipt = json.loads((RAW / (alias + '.receipt.json')).read_bytes())
    if receipt['status'] != 200 or receipt['sha256'] != sha(body):
        raise ValueError('missing or changed source receipt: ' + alias)
    doc = json.loads(body.read_bytes())
    if doc.get('stat') != 'OK':
        raise ValueError('source status not OK: ' + alias)
    return doc, receipt


def numeric(text):
    return Decimal(str(text).replace(',', '').strip())


def flow_for(day):
    doc, receipt = read_source('foreign_' + day.replace('-', ''))
    if doc['date'] != day.replace('-', ''):
        raise ValueError('foreign source date mismatch: ' + day)
    matches = [row for row in doc['data'] if row[0].startswith('外資及陸資')]
    if len(matches) != 1:
        raise ValueError('foreign row is ambiguous: ' + day)
    row = matches[0]
    buy, sell, net = map(numeric, row[1:4])
    if buy - sell != net:
        raise ValueError('foreign net arithmetic mismatch: ' + day)
    label = row[0]
    group = 'PRE_SPLIT' if day < '2017-12-18' else 'EX_FOREIGN_DEALERS'
    if (group == 'PRE_SPLIT' and '不含' in label) or (group != 'PRE_SPLIT' and '不含' not in label):
        raise ValueError('unexpected foreign accounting definition: ' + day)
    return net, label, receipt


def turnover_by_month(month):
    doc, receipt = read_source('turnover_' + month)
    result = {}
    for row in doc['data']:
        pieces = row[0].split('/')
        day = f'{int(pieces[0]) + 1911:04d}-{int(pieces[1]):02d}-{int(pieces[2]):02d}'
        if day[:7].replace('-', '') != month or day in result:
            raise ValueError('turnover date mismatch or duplicate: ' + day)
        result[day] = numeric(row[2])
        if result[day] <= 0:
            raise ValueError('non-positive turnover: ' + day)
    return result, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true')
    parser.add_argument('--through', help='analyze only the preserved full-window prefix through this date')
    args = parser.parse_args()
    if args.through and not args.full:
        raise ValueError('--through requires --full')
    if sha(PANEL) != PANEL_HASH or sha(FEATURES) != FEATURE_HASH or sha(ACCOUNT) != ACCOUNT_HASH:
        raise ValueError('frozen state or feature input hash mismatch')
    with np.load(PANEL, allow_pickle=False) as state:
        dates = [str(d) for d in state['dates']]
        codes = [str(c) for c in state['codes']]
        allowed = state['market_allowed'].copy()
        state_code = state['market_state'].copy()
        signal_dates = [str(d) for d in state['signal_date']]
    with np.load(FEATURES, allow_pickle=False) as features:
        market = features['index'][:, codes.index('0050')].copy()
    if len(dates) != len(market) or len(dates) != len(allowed):
        raise ValueError('state/market shape mismatch')
    with ACCOUNT.open(encoding='utf-8-sig', newline='') as handle:
        account = list(csv.DictReader(handle))
    if [row['date'] for row in account] != dates:
        raise ValueError('baseline account and state date axes differ')
    attribution = {}
    for name, gate in [('closed', False), ('open', True)]:
        indices = [i for i in range(len(dates)) if state_code[i] != 0 and bool(allowed[i]) == gate]
        cash_fractions = [1 - float(account[i]['exposure']) for i in indices]
        attribution[name] = dict(sessions=len(indices), mean_uninvested_fraction=float(np.mean(cash_fractions)),
                                 median_uninvested_fraction=float(np.median(cash_fractions)))
    attribution['unknown_sessions'] = int(np.count_nonzero(state_code == 0))
    attribution['limitation'] = 'G state and uninvested capital association only; not a causal decomposition.'
    selected = [i for i, day in enumerate(dates)
                if '2017-01-01' <= day <= (args.through or '2025-12-31')
                and (args.full or day[5:7] == '01')]
    turnovers = {}
    receipts = {}
    months = sorted({dates[i][:7].replace('-', '') for i in selected})
    for month in months:
        by_day, proof = turnover_by_month(month)
        turnovers.update(by_day)
        receipts['turnover_' + month] = proof
    rows = []
    rolling = []
    last_year = None
    last_definition = None
    last_index = None
    for i in selected:
        day = dates[i]
        year = day[:4]
        net, label, proof = flow_for(day)
        definition = 'PRE_SPLIT' if day < '2017-12-18' else 'EX_FOREIGN_DEALERS'
        if ((not args.full and year != last_year) or (last_definition and definition != last_definition)
                or (last_index is not None and i != last_index + 1)):
            rolling = []
        last_year = year
        last_definition = definition
        last_index = i
        receipts['foreign_' + day.replace('-', '')] = proof
        if day not in turnovers:
            raise ValueError('turnover absent for original session: ' + day)
        rolling.append((net, turnovers[day]))
        current = sum(v[0] for v in rolling[-5:]) / sum(v[1] for v in rolling[-5:]) if len(rolling) >= 5 else None
        previous = sum(v[0] for v in rolling[-6:-1]) / sum(v[1] for v in rolling[-6:-1]) if len(rolling) >= 6 else None
        event = current is not None and previous is not None and current > 0 and previous <= 0
        price_known = i >= 19 and np.isfinite(market[i-19:i+1]).all()
        confirmed = (bool(market[i] > np.mean(market[i-19:i+1])) if price_known else '') if event else False
        if i + 1 >= len(dates) or signal_dates[i+1] != day:
            raise ValueError('saved G decision clock does not match next session: ' + day)
        known = state_code[i+1] != 0
        row = dict(date=day, year=year, flow_definition=label, foreign_net_twd=str(net),
                   market_turnover_twd=str(turnovers[day]),
                   ratio_5d='' if current is None else str(current), trigger_A=event,
                   trigger_B=confirmed, next_decision_date=dates[i+1],
                   next_day_g_allowed=bool(allowed[i+1]) if known else '')
        for horizon in (1, 5, 20):
            end = i + horizon
            row['forward_close_return_' + str(horizon)] = (
                float(market[end] / market[i] - 1)
                if end < len(dates) and np.isfinite(market[end]) and np.isfinite(market[i]) and market[i] > 0 else '')
        if event and known and not allowed[i+1]:
            future = [offset for offset in range(1, 21) if i + 1 + offset < len(dates)
                      and state_code[i + 1 + offset] != 0 and allowed[i + 1 + offset]]
            full_window = i + 21 < len(dates) and (state_code[i+2:i+22] != 0).all()
            first_known = bool(future and (state_code[i+2:i+2+future[0]] != 0).all())
            row['g_reopens_within_20_sessions'] = True if first_known else False if full_window else ''
            row['lead_sessions'] = future[0] if first_known else ''
        else:
            row['g_reopens_within_20_sessions'] = ''
            row['lead_sessions'] = ''
        rows.append(row)
    counts = {}
    for year in range(2017, 2026):
        sample = [row for row in rows if row['year'] == str(year)]
        for mode in ('A', 'B', 'A_ONLY'):
            events = ([row for row in sample if row['trigger_A'] is True and row['trigger_B'] is False]
                      if mode == 'A_ONLY' else [row for row in sample if row['trigger_' + mode] is True])
            g_off = [row for row in events if row['next_day_g_allowed'] is False]
            metric = dict(sessions=len(sample), events=len(events), g_off_events=len(g_off),
                          g_off_reopened_20=sum(row['g_reopens_within_20_sessions'] is True for row in g_off))
            for horizon in (1, 5, 20):
                values = [row['forward_close_return_' + str(horizon)] for row in events
                          if row['forward_close_return_' + str(horizon)] != '']
                metric['n_return_' + str(horizon)] = len(values)
                metric['median_return_' + str(horizon)] = float(np.median(values)) if values else None
                metric['negative_return_' + str(horizon)] = sum(v < 0 for v in values)
            counts[str(year) + '_' + mode] = metric
    OUT.mkdir(parents=True, exist_ok=True)
    prefix = ('PREFIX_V3_' + args.through.replace('-', '') if args.through else
              'FULL_WINDOW' if args.full else 'JANUARY_V3')
    output = OUT / (prefix + '_DAILY.csv')
    if output.exists() or (OUT / (prefix + '_SUMMARY.json')).exists():
        raise FileExistsError('preserve prior research output')
    with output.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    result = dict(scope=('PARTIAL_PREFIX_THROUGH_' + args.through if args.through else
                         '2017_2025_FULL_EXPOSED_HISTORY_NOT_ACCOUNT_RETURNS') if args.full else
                        '2017_2025_JANUARY_ONLY_EXPOSED_HISTORY_NOT_ACCOUNT_RETURNS',
                  rows=len(rows), counts=counts,
                  declaration='FULL_WINDOW_EXTENSION.md' if args.full else 'DECLARATION.md',
                  state_sha256=PANEL_HASH, feature_sha256=FEATURE_HASH,
                  baseline_account_sha256=ACCOUNT_HASH, baseline_association=attribution,
                  output_sha256=sha(output), sources=receipts)
    (OUT / (prefix + '_SUMMARY.json')).write_bytes((json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode())
    print(json.dumps(dict(sessions=len(rows), events=sum(r['trigger_A'] for r in rows),
                          g_off_events=sum(r['trigger_A'] and r['next_day_g_allowed'] is False for r in rows),
                          sources=len(receipts)), ensure_ascii=False))


if __name__ == '__main__':
    main()
