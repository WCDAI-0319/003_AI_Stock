"""Replay the approved paper window with the saved financial vintage."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

from paper_rules import (
    FEE, ROOT, SOURCES, attach_planner, digest, execution_011, settle_adapter, settle_and_verify,
    ticket_key,
)

JOB = Path(__file__).resolve().parent.name
DATA = ROOT / 'DATA/local' / JOB
FROZEN = DATA / 'frozen193'
MIGRATION = FROZEN / 'migration_supp_193'
PRIOR = MIGRATION / 'DATA/local/paper-daily-auto-refresh-20261109'
READY = MIGRATION / 'DATA/local/portable160/current_official_20261105/fullmarket_ready'
CHECKPOINT = DATA / 'checkpoint10/checkpoint'
RECENT = DATA / 'retrospective_sources'
ANCHOR = '2026-11-05'
ARMS = ('193', '193_011', 'control', 'ADD')
sys.path.insert(0, str(FROZEN / 'strategy193_final'))

import planner193 as saved
import daily193 as original
from fubon_cost_netting_replay import research_engine, replace_once
from official_inputs import action_factors, calendar_axes, quotes, roc_date
from strategy160 import runtime


def read(path):
    return json.loads(path.read_bytes())


def use_sources():
    verified = {}
    transport = read(MIGRATION / 'DEPENDENCY_TRANSPORT_MANIFEST.json')
    for name, item in transport['files'].items():
        if digest(MIGRATION / name) != item['transport_sha256']:
            raise ValueError('transport file changed: ' + name)
    def captured(name):
        body = RECENT / (name + '.body')
        receipt = read(RECENT / (name + '.receipt.json'))
        if digest(body) != receipt['sha256'] or receipt['status'] != 200:
            raise ValueError('unverified TWSE capture: ' + name)
        verified[name] = receipt
        return read(body)

    _, closing_account, closing_plan, closing_state = original.check_checkpoint(CHECKPOINT)
    panel = runtime.read_market(CHECKPOINT / 'market.npz')
    if runtime.panel_hash(panel) != closing_state['market_prefix_sha256']:
        raise ValueError('wrong closing panel')
    opening = runtime.read_market(READY / 'market.npz')
    if runtime.panel_hash(opening) != runtime.panel_hash(panel, len(opening['dates'])):
        raise ValueError('opening history differs')
    if str(opening['dates'][-1]) != ANCHOR or str(panel['dates'][-1]) != '2026-11-10':
        raise ValueError('wrong saved workbook dates')
    _, known, prior_meta = saved.cli.source_files(PRIOR / 'capture_cli_20261110/sources.json', '2026-11-10')
    current_calendar = captured('calendar')
    rows = [r for r in current_calendar if roc_date(r['Date']).startswith('2026-')] or known['calendar']
    trading, settlement = calendar_axes(rows, ANCHOR, '2026-11-30', {})
    actions = captured('actions')
    codes = list(panel['codes'].astype(str))
    ex = {day: set() for day in trading}
    for row in actions['data']:
        day = roc_date(row[0])
        if day in ex and row[1] in codes:
            ex[day].add(row[1])
    published_for_11 = {r['Code'] for r in known['upcoming']
                        if roc_date(r['Date']) == '2026-11-11' and r['Code'] in codes}
    if ex['2026-11-11'] != published_for_11:
        raise ValueError('11/11 action archive differs from sealed 11/10 notice')
    names = {r['公司代號']: r['公司簡稱'] for r in known['companies_current']}
    names['0050'] = '元大台灣50'
    end = '2026-11-20'
    future = [d for d in trading if closing_account['signal_date'] < d <= end]
    for day in future:
        daily = quotes(captured(day), day)
        for field in ('open', 'high', 'low', 'close', 'volume'):
            row = np.array([daily.get(code, {}).get(field, np.nan) for code in codes])
            panel[field] = np.concatenate((panel[field], row[None]), axis=0)
        factor = action_factors(actions, ANCHOR, '2026-11-24', [day], codes)
        panel['actions'] = np.concatenate((panel['actions'], factor), axis=0)
        for field in ('eligible', 'revenue_yoy_pct', 'prior_revenue_yoy_pct', 'revenue_available_at'):
            panel[field] = np.concatenate((panel[field], panel[field][-1:]), axis=0)
        age = panel['revenue_age_days'][-1:] + int((np.datetime64(day) - np.datetime64(panel['dates'][-1])).item().days)
        panel['revenue_age_days'] = np.concatenate((panel['revenue_age_days'], age), axis=0)
        panel['dates'] = np.append(panel['dates'], day)
    start = len(opening['dates'])
    if list(panel['dates'][start:]) != [d for d in trading if ANCHOR < d <= end]:
        raise ValueError('paper dates not contiguous')
    account = read(READY / 'account.json')
    if (account['positions'] or account['trade_obligations'] or account['dividend_claims']
            or float(account['bank_cash']) != 1_000_000):
        raise ValueError('paper anchor not the authorized empty wallet')
    account['calendar'] = settlement
    account['trading_calendar'] = [d for d in account['trading_calendar'] if d < ANCHOR] + trading
    return panel, start, account, ex, names, verified, prior_meta, closing_plan


def signal_context(panel):
    config = read(MIGRATION / 'CODE/portable160/settings.json')
    receipt = read(saved.frozen.D / 'HISTORICAL_RESULT_original_A_strong_recycle.json')['fingerprint']
    if (config['recipe'], config['cfg'], config['policy']) != (receipt['recipe'], receipt['settings']['cfg'], receipt['applied_policy']):
        raise ValueError('paper strategy frozen inputs changed')
    calc, f, _, long, ready, etf = runtime.prepare(panel, config)
    native = calc.signal.targets(panel, calc.signal.features(panel), config['cfg'])
    raw = calc.anchor.anchor_targets(native, f['index'], drift=True)
    f.update(calc.anchor.core_shadow(f['index'], raw))
    n, m = panel['close'].shape
    stock = np.zeros((n+1, m), np.uint8)
    market = np.zeros(n+1, bool)
    for t in range(n + 1):
        market[t] = calc.state.market_allowed(f, t-1, etf)
        _, labels = calc.state.classify(f, t-1, etf)
        stock[t] = np.select([labels == 'STRONG', labels == 'WEAK', labels == 'MIXED'], [1, 2, 3], 0)
    old_hash = receipt['producer_sources']['CODE/strong_recycle_20261026.py']
    path = saved.frozen.D / 'PRODUCER_SOURCE' / f'strong_recycle_20261026_{old_hash[:12]}.py'
    if digest(path) != old_hash:
        raise ValueError('frozen 193 producer checksum')
    from continuation193 import load_module
    recycle = load_module(path, 'paper_comparison_recycle').StrongRecycleController
    return config, calc, f, raw, long, ready, etf, stock, market, recycle


def replay(arm, panel, start, account, ex, names, context):
    config, calc, f, raw, long, ready, etf, stock, market, recycle = context
    dates = list(panel['dates'].astype(str))
    dates.append(account['trading_calendar'][account['trading_calendar'].index(dates[-1]) + 1])
    codes = list(panel['codes'].astype(str))
    base = calc.p3.Controller(f, codes, config['recipe'], long, ready)
    probe = calc.probe.Controller(base, dict(kind='probe', destination='cash'))
    controller = recycle(probe, stock, market, etf)
    planner = calc.planner.IntegrationPlanner(codes, config['policy'], 'ranked_cash',
                                              dict(kind='ticket_quota', sell_tickets=6))
    quality = saved.frozen.frozen_quality()(planner, stock, dates)
    simulate, tax, commission, reserve = research_engine(True)
    executor = simulate.__globals__['execute_batch']
    if arm != '193':
        executor, cap = execution_011(simulate, saved.frozen.rt.simulate, replace_once, tax)
        quality, mapper, trace = attach_planner(quality, calc.kernel, stock, dates, panel, cap, arm)
    else:
        mapper, trace = calc.kernel.map_tickets, None
    unlimited = arm in ('control', 'ADD')
    settle = settle_adapter(original.daily_settlement, executor, replace_once, reserve, unlimited)
    for t in range(start):
        controller.decide(t, raw[t-1] if t else np.zeros(len(codes)), 1e6, config['cfg'])
    days, plans = [], []
    for t in range(start, len(panel['dates'])):
        signal, day = dates[t-1], dates[t]
        account.update(signal_date=signal, order_date=day, actions_today=sorted(ex[day]))
        prefix = {k: v if k == 'codes' else v[:t] for k, v in panel.items()}
        view = runtime.account_view(account, prefix, calc.kernel)
        weights, cfg, _ = controller.decide(t, raw[t-1], view['nav'], config['cfg'].copy())
        cap_tickets = 2 * len(codes) + 2 if unlimited else 15
        action_budget = len(codes) + 1 if unlimited else cfg.get('action_budget', 15)
        core = dict(cfg, max_orders=action_budget, outer_ticket_cap=cap_tickets)
        backup_age = planner.ages.copy()

        def plan(confirmed):
            intents = quality.plan(view['qty'], view['marks'], view['planning_cash'], weights, FEE,
                                   core, action_budget, confirmed, day)
            tickets = mapper(intents, day, cap_tickets)
            for o in tickets:
                o.update(reserved_cash=reserve(o, FEE) if o['side'] == 'BUY' else 0.,
                         name=names.get(o['code'], o['code']), status='PLANNED')
            return tickets

        tickets = plan(view['confirmed'])
        if sum(o['reserved_cash'] for o in tickets) > view['confirmed'] + 1e-7:
            planner.ages = backup_age
            tickets = plan(max(0., view['confirmed']-300))
        if sum(o['reserved_cash'] for o in tickets) > view['confirmed'] + 1e-7:
            raise ValueError('lot cash reservation would exceed available funds: ' + day)
        if any(o['code'] in ex[day] or view['seen'][o['index']] != signal for o in tickets):
            raise ValueError('unresolved action or stale mark: ' + day)
        plans.append(dict(signal=signal, date=day, due=view['due'], buying_power=view['confirmed'], tickets=tickets))
        required = account['positions'].keys() | {o['code'] for o in tickets}
        bars = {}
        for code in required:
            i = codes.index(code)
            bars[code] = {k: float(panel[k][t, i]) for k in ('open','high','low','close','volume')}
            bars[code]['reference'] = float(panel['close'][t-1, i])
        result = settle_and_verify(settle, account, tickets, bars, day, account['calendar'], ex[day], commission, tax)
        if arm != '193':
            sent, filled = {}, {}
            cap_average = quality.average[t]
            for order in tickets:
                code = order['code']
                sent[code] = sent.get(code, 0) + int(order['quantity'])
            for fill in result['fills']:
                code = fill['code']
                filled[code] = filled.get(code, 0) + int(fill['quantity'])
            if any(value > np.floor(.05 * cap_average[codes.index(code)]) for code, value in sent.items()):
                raise ValueError('5% prior-volume violation on ' + day)
            if any(value > np.floor(.05 * bars[code]['volume']) for code, value in filled.items()):
                raise ValueError('5% same-day fill volume violation on ' + day)
        if unlimited and len(result['positions']) > 15:
            raise ValueError('ADD effective holding limit violated on ' + day)
        result['marks'] = {code: bars[code]['close'] for code in result['positions']}
        days.append(result)
        account.update(positions=result['positions'], bank_cash=result['bank_cash'],
                       trade_obligations=result['trade_obligations'])
    return dict(arm=arm, days=days, plans=plans, priority_trace=trace)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()

    panel, start, account, ex, names, verified, prior_meta, closing_plan = use_sources()
    ctx = signal_context(panel)
    results = {}
    for arm in ARMS:
        it = replay(arm, panel, start, account.copy(), ex, names, ctx)
        results[arm] = it
        print(arm, [(d['date'], round(float(d['nav']), 2), len(d['fills'])) for d in it['days']], flush=True)
    baseline = results['193']
    reference = read(CHECKPOINT / 'settlement.json')
    nov10 = next(day for day in baseline['days'] if day['date'] == '2026-11-10')
    for field in ('positions', 'bank_cash', 'economic_cash', 'nav', 'market_value', 'trade_obligations', 'fills'):
        reference_value = reference[field]
        if nov10[field] != reference_value:
            raise ValueError(f'193 saved 11/10 does not reconcile: {field}')
    nov11 = next(plan for plan in baseline['plans'] if plan['date'] == '2026-11-11')
    if list(map(ticket_key, nov11['tickets'])) != list(map(ticket_key, closing_plan['plan']['tickets'])):
        raise ValueError('193 sealed 11/11 plan differs from 193 model')
    results['source_evidence'] = dict(verified=verified, original_11_10=prior_meta,
                                      matched_checkpoint='2026-11-10',
                                      matched_sealed_plan='2026-11-11',
                                      preexisting_programs={name: digest(ROOT/'RESULTS'/ref[0]) for name,ref in SOURCES.items()},
                                      source_mode='RETROSPECTIVE_FROZEN_SAVED_FINANCIAL_VINTAGE')
    options.output.write_text(json.dumps(results, ensure_ascii=False, default=lambda x:x.item(),
                                         allow_nan=False, indent=2) + chr(10), encoding='utf-8')


if __name__ == '__main__':
    main()
