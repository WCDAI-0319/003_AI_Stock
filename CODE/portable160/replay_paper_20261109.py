"""Bounded 11/09 model replay from saved 11/06 account; no publication."""
import hashlib
import json
import re
import os
import tempfile
from pathlib import Path

import numpy as np

from daily_continuation import continue_session
from official_inputs import action_factors, calendar_axes, quotes, roc_date
from strategy160.runtime import read_market

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'RESULTS/paper-daily-source-resume-20261108'
LOCAL = ROOT / 'DATA/local/paper-daily-auto-refresh-20261109'
PRIOR = ROOT / 'DATA/local/paper-daily-source-resume-20261108'
PROBES = ROOT / 'DATA/local/portable160/current_official_20261105/probes'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(body, receipt):
    proof = json.loads(receipt.read_bytes())
    if proof.get('status', proof.get('http_status')) != 200 or sha(body) != proof['sha256']:
        raise ValueError('source receipt mismatch: ' + str(body))
    return json.loads(body.read_bytes()), proof


def main():
    destination = LOCAL / 'replay_20261109_v2'
    if destination.exists():
        raise FileExistsError('preserve existing replay')
    manifest = json.loads((OLD / 'PLAN_SOURCE_MANIFEST.json').read_bytes())
    for name in ['2026-11-06_model_account.json', '2026-11-09_decision.json', '2026-11-09_next_state.json']:
        if sha(OLD / name) != manifest['files'][name]:
            raise ValueError('saved plan file mismatch: ' + name)
    market_path = PRIOR / 'plan_inputs/market.npz'
    if sha(market_path) != manifest['market_file_sha256']:
        raise ValueError('saved market file mismatch')
    inputs = {}
    for name in ['twse_20261109', 'actions_20261106_09', 'revenue_capture', 'upcoming_capture', 'companies_capture']:
        inputs[name], proof = verified(LOCAL / (name + '.body'), LOCAL / (name + '.receipt.json'))
        if proof['captured_utc'][:10] != '2026-11-09':
            raise ValueError('unexpected capture date: ' + name)
    prior_revenue, _ = verified(PRIOR / 'revenue.body', PRIOR / 'revenue.receipt.json')
    prior_companies, _ = verified(PRIOR / 'companies.body', PRIOR / 'companies.receipt.json')
    if inputs['revenue_capture'] != prior_revenue:
        raise ValueError('changed revenue requires first-seen review')
    if sha(LOCAL / 'upcoming_capture.body') != manifest['sources']['upcoming']['sha256']:
        raise ValueError('changed upcoming events require review')
    keys = list(prior_companies[0])
    def eligible(rows):
        return {r[keys[1]] for r in rows if r[keys[4]].strip() in ('－', '-')
                and re.fullmatch('[1-9][0-9]{3}', r[keys[1]])}
    if eligible(prior_companies) != eligible(inputs['companies_capture']):
        raise ValueError('changed company universe requires review')
    calendar, _ = verified(PROBES / 'twse_calendar.body', PROBES / 'twse_calendar.receipt.json')
    trading, settlement = calendar_axes(calendar, '2026-11-05', '2026-11-13', {})
    account = json.loads((OLD / '2026-11-06_model_account.json').read_bytes())
    if account['calendar'] != settlement or account['trading_calendar'][-1] != '2026-11-09':
        raise ValueError('calendar source or prior clock mismatch')
    if trading[:trading.index('2026-11-09') + 1] != account['calendar'][:3]:
        raise ValueError('trading calendar prefix mismatch')
    all_trading = account['trading_calendar'] + trading[trading.index('2026-11-09') + 1:]
    panel = read_market(market_path)
    codes = panel['codes'].astype(str).tolist()
    data = quotes(inputs['twse_20261109'], '2026-11-09')
    factor = action_factors(inputs['actions_20261106_09'], '2026-11-06', '2026-11-09', ['2026-11-09'], codes)[0]
    today_actions = [row[1] for row in inputs['actions_20261106_09']['data'] if roc_date(row[0]) == '2026-11-09']
    next_actions = [r['Code'] for r in inputs['upcoming_capture'] if roc_date(r['Date']) == '2026-11-10' and r['Code'] in codes]
    for key in ['open', 'high', 'low', 'close', 'volume']:
        row = np.array([data.get(code, {}).get(key, float('nan')) for code in codes])
        panel[key] = np.concatenate((panel[key], row[None, :]), axis=0)
    panel['actions'] = np.concatenate((panel['actions'], factor[None, :]), axis=0)
    for key in ['eligible', 'revenue_yoy_pct', 'prior_revenue_yoy_pct', 'revenue_available_at']:
        panel[key] = np.concatenate((panel[key], panel[key][-1:]), axis=0)
    age = panel['revenue_age_days'][-1:].copy()
    age[np.isfinite(age)] += 3
    panel['revenue_age_days'] = np.concatenate((panel['revenue_age_days'], age), axis=0)
    panel['dates'] = np.append(panel['dates'], '2026-11-09')
    out = Path(tempfile.mkdtemp(prefix='replay_20261109_work_', dir=LOCAL))
    market_new = out / 'market.npz'
    np.savez_compressed(market_new, **panel)
    decision = json.loads((OLD / '2026-11-09_decision.json').read_bytes())
    result = continue_session(account, decision, OLD / '2026-11-09_next_state.json', market_new,
                              all_trading, settlement, today_actions, next_actions)
    for key, value in result.items():
        (out / (key + '.json')).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf8')
    os.rename(out, destination)
    print('local replay output:', destination)
    print('nav:', result['settlement']['nav'], 'next orders:', len(result['decision']['orders']))


if __name__ == '__main__':
    main()
