"""Read saved accounts once; no strategy imports, execution or parameter search."""
from pathlib import Path
import json
import sys
import pandas as pd
from dual_target_gap import relative_bridge, stock_flows

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'RESULTS/c1-repaired-baseline-research-20261021'
read = lambda p: json.loads(Path(p).read_text(encoding='utf8'))


def main():
    sys.stdout.reconfigure(encoding='utf8')
    if (D / 'READOUT.json').exists():
        print('REUSE saved readout; zero strategy simulations')
        return
    accounts = read(D / 'LEDGER_INDEX.json')['accounts']
    receipts = {a['id']: read(ROOT / a['folder'] / 'receipt.json') for a in accounts}
    bm = {a['period']: receipts[a['id']] for a in accounts if a['name'] == '0050'}
    kpis, annual, targets, stocks, periods, monthly, linked, equivalence = [], [], [], [], [], [], [], []
    days = {}
    old_index = {}
    for task in ['c1-preopen-35bps-candidates-20261016', 'c1-position-exit-confirmation-20261018']:
        old_index.update({a['id']: a for a in read(ROOT / 'RESULTS' / task / 'LEDGER_INDEX.json')})
    for a in accounts:
        r = receipts[a['id']]
        meta = {k: a[k] for k in ['id', 'name', 'scenario', 'period', 'reused']}
        meta['mechanisms'] = '+'.join(a['mechanisms']) or 'baseline'
        kpis.append(dict(meta, **r['metrics']))
        ann = r['annual']
        wins = sum(ann[y] > bm[a['period']]['annual'][y] + 1e-12 for y in ann)
        targets.append(dict(meta, multiple=r['multiple'], wins=wins, years=len(ann),
                            annual_target_met=wins == len(ann),
                            excess_period_return=r['multiple']-bm[a['period']]['multiple'],
                            true_new_oos=False))
        annual.extend(dict(meta, year=y, net_return=v, benchmark_return=bm[a['period']]['annual'][y],
                           excess=v-bm[a['period']]['annual'][y]) for y, v in ann.items())
        folder = ROOT / a['folder']
        attrib = pd.read_csv(folder / 'stock_attribution.csv', dtype={'code': str})
        stocks.extend(dict(meta, **row) for row in attrib.to_dict('records'))
        if a['period'] == 'historical' and a['reused']:
            continue  # Prior shared diagnosis retained, not re-read/recomputed.
        day = pd.read_csv(folder / 'daily_account.csv', float_precision='round_trip')
        if a['period'] == '2026':
            days[a['id']] = day
            initial, part = 1e6, day
            if not a['mechanisms'] and a['name'] != '0050':
                old = old_index[r['fingerprint']['reference_id']]
                original = pd.read_csv(ROOT / old['folder'] / 'daily_account.csv', float_precision='round_trip')
                assert original.date.tolist() == day.date.tolist()
                delta = float((original.nav-day.nav).abs().max())
                equivalence.append(dict(id=a['id'], original_id=old['id'],
                    max_absolute_nav_difference=delta, final_nav_difference=float(day.nav.iloc[-1]-original.nav.iloc[-1]),
                    same_dates=True, same_nav_within_1e_6=delta < 1e-6))
        else:
            initial = float(day.loc[day.date < '2025-01-01', 'nav'].iloc[-1])
            part = day[day.date.str.startswith('2025')]
        net = float(part.nav.iloc[-1]/initial-1)
        fee = float(part.fees.sum()/initial)
        periods.append(dict(meta, diagnostic_year='2025' if a['period']=='historical' else '2026',
            start_nav=initial, net_return=net, gross_pnl_over_start=net+fee, fees_over_start=fee,
            mean_cash_fraction=float((part.cash/part.nav).mean()), orders=int(part.order_count.sum()),
            fills=int(part.fill_count.sum()), turnover=float(part.turnover.sum()),
            cap_binding_dates=int((part.order_count==15).sum())))
        if a['period'] == 'historical':
            anchor = day.loc[day.date < '2025-01-01', 'date'].iloc[-1]
            holdings = pd.read_csv(folder/'holdings.csv.gz', dtype={'code':str}, float_precision='round_trip')
            fills = pd.read_csv(folder/'fills.csv.gz', dtype={'code':str}, float_precision='round_trip')
            flow = stock_flows(day.loc[day.date>=anchor,'date'].tolist(),
                               holdings[holdings.date>=anchor], fills[fills.date>=anchor])
            flow = flow[flow.date>anchor]
            assert abs(flow.net_pnl.sum()-(part.nav.iloc[-1]-initial)) < 1e-5
            for code, g in flow.groupby('code'):
                monthly.append(dict(meta, grain='2025_stock', label=code,
                    net_pnl_over_start=float(g.net_pnl.sum()/initial), fees_over_start=float(g.fee.sum()/initial)))
        for month, g in part.groupby(part.date.str[:7]):
            before = day.loc[day.date<g.date.iloc[0],'nav']
            prior = float(before.iloc[-1]) if len(before) else 1e6
            monthly.append(dict(meta, grain='month', label=month,
                net_pnl_over_start=float((g.nav.iloc[-1]-prior)/initial), fees_over_start=float(g.fees.sum()/initial)))
        print('READOUT', a['period'], a['scenario'], meta['mechanisms'], flush=True)
    bmid = next(a['id'] for a in accounts if a['period']=='2026' and a['name']=='0050')
    for a in accounts:
        if a['period']!='2026' or a['name']=='0050':
            continue
        bridge = relative_bridge(days[a['id']], days[bmid])
        linked.append(dict(id=a['id'], name=a['name'], scenario=a['scenario'], mechanisms='+'.join(a['mechanisms']) or 'baseline',
                           **{k:float(bridge[k].sum()) for k in ['selection_trading','cash_reference','relative_cost','linked_gap']}))
    for name, rows in [('KPI',kpis),('ANNUAL_RETURNS',annual),('TARGETS',targets),('STOCK_CONTRIBUTION',stocks),
                       ('PERIOD_DIAGNOSIS',periods),('MONTHLY_AND_2025_NEW_STOCKS',monthly),('FORWARD_LINKED_GAP',linked)]:
        pd.DataFrame(rows).to_csv(D / (name+'.csv'), index=False)
    (D/'FORWARD_BASELINE_EQUIVALENCE.json').write_text(json.dumps(equivalence,indent=2)+'\n',encoding='utf8')
    proof=dict(status='PASS', accounts=len(accounts), new_wallets=sum(not a['reused'] for a in accounts),
        strategy_simulations=0, saved_ledger_diagnosis_only=True,
        relative_bridge='Exact additive benchmark-linked accounting, not causal recoverable cash/cost alpha',
        source_2026_baselines_equal=all(x['same_nav_within_1e_6'] for x in equivalence),
        historical_prior_diagnosis='historical_period_mechanisms.csv / stock_contribution_2025.csv reused')
    (D/'READOUT.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    print(json.dumps(proof),flush=True)


if __name__ == '__main__':
    main()
