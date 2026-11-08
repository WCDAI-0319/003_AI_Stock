import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

root = Path.cwd()
sys.path.insert(0, str(root / 'CODE/portable160'))
from official_inputs import action_factors, quotes, roc_date
from strategy160.runtime import read_market

base = root / 'DATA/local/portable160/current_official_20261105/final_ready'
probes = root / 'DATA/local/portable160/current_official_20261105/probes'
current = root / 'DATA/local/paper-daily-source-resume-20261108'
first_day = root / 'DATA/local/paper-20261106-fill-pnl-20261107'
out = current / 'plan_inputs'
if out.exists():
    raise FileExistsError('preserve prior input preparation')

def verify(path, receipt, hash_key='sha256', status_key='status'):
    proof = json.loads(receipt.read_bytes())
    if proof[status_key] != 200 or hashlib.sha256(path.read_bytes()).hexdigest() != proof[hash_key]:
        raise ValueError('source verification failed: ' + path.name)
    return json.loads(path.read_bytes())

revenue_old = verify(probes / 'twse_latest_revenue.body', probes / 'twse_latest_revenue.receipt.json', status_key='http_status')
revenue_now = verify(current / 'revenue.body', current / 'revenue.receipt.json')
if revenue_old != revenue_now:
    raise ValueError('revenue snapshot changed; first-seen dates need source review')
companies_old = verify(probes / 'twse_latest_companies.body', probes / 'twse_latest_companies.receipt.json', status_key='http_status')
companies_now = verify(current / 'companies.body', current / 'companies.receipt.json')
keys = list(companies_old[0])
def eligible_domestic(rows):
    return {r[keys[1]] for r in rows if r[keys[4]].strip() in ('\uFF0D', '-')
            and re.fullmatch('[1-9][0-9]{3}', r[keys[1]])}
if eligible_domestic(companies_old) != eligible_domestic(companies_now):
    raise ValueError('company snapshot changed; dated eligibility review required')
upcoming = verify(current / 'upcoming.body', current / 'upcoming.receipt.json')
price = verify(first_day / 'twse_daily.body', first_day / 'twse_daily.receipt.json')
actions = verify(first_day / 'twse_actions.body', first_day / 'twse_actions.receipt.json')
panel = read_market(base / 'market.npz')
codes = panel['codes'].astype(str).tolist()
if str(panel['dates'][-1]) != '2026-11-05':
    raise ValueError('wrong prior signal date')
data = quotes(price, '2026-11-06')
factor = action_factors(actions, '2026-11-06', '2026-11-06', ['2026-11-06'], codes)[0]
for key in ['open', 'high', 'low', 'close', 'volume']:
    row = np.array([data.get(code, {}).get(key, float('nan')) for code in codes])
    panel[key] = np.concatenate((panel[key], row[None, :]), axis=0)
panel['actions'] = np.concatenate((panel['actions'], factor[None, :]), axis=0)
for key in ['eligible', 'revenue_yoy_pct', 'prior_revenue_yoy_pct', 'revenue_available_at']:
    panel[key] = np.concatenate((panel[key], panel[key][-1:]), axis=0)
age = panel['revenue_age_days'][-1:].copy()
age[np.isfinite(age)] += 1
panel['revenue_age_days'] = np.concatenate((panel['revenue_age_days'], age), axis=0)
panel['dates'] = np.append(panel['dates'], '2026-11-06')
saved = json.loads((root / 'RESULTS/paper-daily-source-resume-20261108/latest.json').read_bytes())
account = json.loads((base / 'account.json').read_bytes())
account.update(signal_date='2026-11-06', order_date='2026-11-09',
               positions=saved['positions'], bank_cash=saved['bank_cash_twd'],
               pending_positions={}, trade_obligations=[dict(due=saved['trade_payable_due'],
                   amount='-' + saved['trade_payable_twd'])], dividend_claims=[],
               trading_calendar=account['trading_calendar'] + ['2026-11-09'],
               actions_today=[r['Code'] for r in upcoming if roc_date(r['Date']) == '2026-11-09'
                              and r['Code'] in codes])
out.mkdir()
np.savez_compressed(out / 'market.npz', **panel)
(out / 'account.json').write_text(json.dumps(account, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print('Prepared prior-bound inputs; revenue snapshot and eligible company set match.')
