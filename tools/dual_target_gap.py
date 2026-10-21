"""One saved-ledger diagnostic. Never imports or executes a strategy/account engine.

run reads fixed prior receipts once. verify reads saved diagnostic tables only;
it is not a wallet replay. Existing RESULT is reused, never overwritten.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.pycache_prefix = str(ROOT / 'DATA/local/pycache')
TASK = 'c1-dual-target-gap-20261021'
D = ROOT / 'RESULTS' / TASK
F = ROOT / 'RESULTS/c1-preopen-35bps-candidates-20261016'
X = ROOT / 'RESULTS/c1-position-exit-confirmation-20261018'
NAMES = ['RISK_probe', 'risk_quota6', 'risk_quota6_original']
INITIAL = 1_000_000.


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return json.loads(Path(p).read_text(encoding='utf8'))


def write(p, data):
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf8')


def validate_cash(d):
    error = float((d.cash - d.bank_cash - d.receivables + d.payables).abs().max())
    if error > .0001:
        raise ValueError('CASH_IDENTITY')
    return error


def stock_flows(dates, holdings, fills):
    """Value telescope minus signed trade principal, before and after fees.

    All dates included, including liquidated names and same-day round trips.
    Synthetic unit changes need no quantity reconstruction: only saved value.
    This does not identify overnight price alpha or executable counterfactuals.
    """
    if len(set(dates)) != len(dates) or dates != sorted(dates):
        raise ValueError('CALENDAR_INVALID')
    if not set(holdings.date).union(fills.date).issubset(dates):
        raise ValueError('CALENDAR_OUTSIDE')
    if not set(fills.side).issubset({'BUY', 'SELL'}):
        raise ValueError('UNKNOWN_SIDE')
    codes = sorted(set(holdings.code).union(fills.code))
    axis = pd.MultiIndex.from_product([dates, codes], names=['date', 'code'])
    v = holdings.groupby(['date', 'code']).value.sum().reindex(axis, fill_value=0.)
    b = fills[fills.side == 'BUY'].groupby(['date', 'code']).notional.sum().reindex(axis, fill_value=0.)
    s = fills[fills.side == 'SELL'].groupby(['date', 'code']).notional.sum().reindex(axis, fill_value=0.)
    fee = fills.groupby(['date', 'code']).fee.sum().reindex(axis, fill_value=0.)
    prior = v.groupby(level='code').shift(1).fillna(0.)
    out = pd.DataFrame(dict(value=v, prior_value=prior, buy=b, sell=s, fee=fee))
    out['gross_pnl'] = v - prior - b + s
    out['net_pnl'] = out.gross_pnl - fee
    return out.reset_index()


def relative_bridge(p, b, initial=INITIAL):
    """Exact benchmark-linked decomposition, not three causal strategies.

    rP-rB = (grossP/Nprev - exposure_prev*grossB/NBprev)
            - cash_prev/Nprev*grossB/NBprev - feesP/Nprev + feesB/NBprev.
    Multiply daily terms by Pprev/initial * Bfinal/Btoday to telescope to
    (Pfinal-Bfinal)/initial. Both accounts start fresh, all cash, same capital.
    Selection/trading residual includes allocation, timing, pricing and proxies.
    """
    if p.date.tolist() != b.date.tolist() or p.date.duplicated().any():
        raise ValueError('CALENDAR_MISMATCH')
    if initial <= 0 or len(p) == 0 or (p.nav <= 0).any() or (b.nav <= 0).any():
        raise ValueError('NAV_INVALID')
    pp = p.nav.shift(1).fillna(initial)
    bp = b.nav.shift(1).fillna(initial)
    cash = p.cash.shift(1).fillna(initial)
    gross_b = (b.nav - bp + b.fees) / bp
    gross_p = (p.nav - pp + p.fees) / pp
    link = pp / initial * b.nav.iloc[-1] / b.nav
    out = pd.DataFrame(dict(date=p.date, link=link,
        prior_cash_weight=cash / pp, benchmark_gross_return=gross_b,
        selection_trading=(gross_p - (1 - cash / pp) * gross_b) * link,
        cash_reference=-cash / pp * gross_b * link,
        relative_cost=(-p.fees / pp + b.fees / bp) * link,
        linked_gap=((p.nav - pp) / pp - (b.nav - bp) / bp) * link))
    error = out[['selection_trading', 'cash_reference', 'relative_cost']].sum(axis=1) - out.linked_gap
    assert error.abs().max() < 1e-10
    assert abs(out.linked_gap.sum() - (p.nav.iloc[-1] - b.nav.iloc[-1]) / initial) < 1e-10
    return out


def run():
    if (D / 'RESULT.json').exists():
        verify()
        print('REUSE saved diagnostic; shared-ledger reads=0')
        return
    sources = {}

    def record(p):
        sources[str(p.relative_to(ROOT)).replace('\\', '/')] = sha(p)

    def load_json(p):
        record(p)
        return read(p)

    def frame(folder, receipt, name, **kwargs):
        p = folder / name
        assert sha(p) == receipt['files'][name], (p, 'receipt file mismatch')
        record(p)
        return pd.read_csv(p, dtype={'code': str}, float_precision='round_trip', **kwargs)

    accounts = []
    indices = {str(z): {v['id']: v for v in load_json(z / 'LEDGER_INDEX.json')} for z in [F, X]}
    for z, scenario in [(F, 'F0'), (X, 'X_local')]:
        for period, file in [('historical', 'HISTORICAL.json'), ('2026', 'FORWARD_DIAGNOSTIC.json')]:
            for a in load_json(z / file):
                if a['name'] not in NAMES + (['0050'] if z == F else []):
                    continue
                item = indices[str(z)][a['id']]
                folder = ROOT / item['folder']
                receipt_hash = item['receipt_sha256'] if 'receipt_sha256' in item else item['files']['receipt.json']
                assert sha(folder / 'receipt.json') == receipt_hash
                r = load_json(folder / 'receipt.json')
                assert r['id'] == a['id'] and r['metrics'] == a['metrics']
                fp = r['fingerprint']
                assert all(fp[k] == value for k, value in dict(period=period, bps=35, path='OHLC', funding='preopen', initial_capital=INITIAL).items())
                assert fp.get('additional_tax_commission', 0) == 0
                daily = frame(folder, r, 'daily_account.csv')
                assert daily.date.is_unique and daily.date.is_monotonic_increasing
                assert daily.date.iloc[0] == ('2017-01-03' if period == 'historical' else '2026-01-02')
                assert daily.date.iloc[-1] == ('2025-12-31' if period == 'historical' else '2026-10-12')
                accounts.append(dict(id=a['id'], name=a['name'], scenario='benchmark' if a['name']=='0050' else scenario,
                    period=period, folder=str(folder.relative_to(ROOT)).replace('\\', '/'), receipt=r, daily=daily))
    for period in ['historical', '2026']:
        group = [a for a in accounts if a['period'] == period]
        for a in group:
            assert a['daily'].date.tolist() == group[0]['daily'].date.tolist()
            assert a['receipt']['fingerprint']['inputs'] == group[0]['receipt']['fingerprint']['inputs']
    targets = []
    for a in accounts:
        b = next(v for v in accounts if v['period'] == a['period'] and v['name'] == '0050')
        r = a['receipt']; m = r['metrics']; ann = r['annual']; ba = b['receipt']['annual']
        targets.append(dict(id=a['id'], name=a['name'], scenario=a['scenario'], period=a['period'],
            start=a['daily'].date.iloc[0], end=a['daily'].date.iloc[-1], days=len(a['daily']),
            multiple=m['asset_multiple'], cagr=m['cagr'], mdd=m['max_drawdown'],
            wins=sum(ann[k] > ba[k] for k in ann), historical_70=m['asset_multiple']>=70 if a['period']=='historical' else None,
            period_return=m['total_return'], benchmark_return=b['receipt']['metrics']['total_return'],
            excess=m['total_return']-b['receipt']['metrics']['total_return'],
            beats_benchmark=m['total_return']>b['receipt']['metrics']['total_return']))
    pd.DataFrame(targets).to_csv(D / 'targets.csv', index=False)
    flows = []; bridges = []; months = []; summary = []; checks = []; contexts = []
    for a in [a for a in accounts if a['period']=='2026']:
        folder = ROOT / a['folder']; r = a['receipt']; daily = a['daily']; dates = daily.date.tolist()
        holdings = frame(folder, r, 'holdings.csv.gz'); fills = frame(folder, r, 'fills.csv.gz')
        orders = frame(folder, r, 'orders.csv.gz'); attribution = frame(folder, r, 'stock_attribution.csv')
        assert (orders.signal_date < orders.date).all()
        assert (orders.groupby('date').size() <= 15).all()
        assert np.allclose(fills.fee, fills.notional*.0035, rtol=0, atol=1e-6)
        cash_error = validate_cash(daily)
        out = stock_flows(dates, holdings, fills)
        net = out.groupby('date').net_pnl.sum().reindex(dates)
        delta = daily.nav.diff().fillna(daily.nav.iloc[0]-INITIAL).to_numpy()
        assert np.allclose(net, delta, rtol=0, atol=.0001), 'FLOW_NAV'
        prevcash = daily.cash.shift(1).fillna(INITIAL)
        actualcash = prevcash.to_numpy() + out.groupby('date').apply(lambda g: (g.sell-g.buy-g.fee).sum(), include_groups=False).reindex(dates).to_numpy()
        assert np.allclose(actualcash, daily.cash, rtol=0, atol=.0001), 'CASH_FLOW'
        bycode = out.groupby('code').net_pnl.sum(); saved = attribution.set_index('code').net_pnl
        assert np.allclose(bycode.reindex(saved.index, fill_value=0), saved, rtol=0, atol=.0001), 'SAVED_STOCK_PNL'
        assert abs(bycode.sum()-saved.sum()) < .0001
        assert abs(daily.fees.sum()-fills.fee.sum()) < .0001
        for key in ['id','name','scenario']: out[key] = a[key]
        flows.append(out)
        prevnav = daily.nav.shift(1).fillna(INITIAL)
        navmap = dict(zip(dates,daily.nav)); out['weight'] = out.value / out.date.map(navmap)
        month = out.assign(month=out.date.str[:7]).groupby('month')[['gross_pnl','fee','net_pnl']].sum().reset_index()
        for key in ['id','name','scenario']: month[key] = a[key]
        months.append(month)
        unfilled = orders[(orders.side=='BUY') & (orders.status!='FILLED')]
        reservation = unfilled.groupby('date').reserved_cash.sum().reindex(dates,fill_value=0).to_numpy()
        info = dict(id=a['id'], name=a['name'], scenario=a['scenario'], fees=daily.fees.sum(),
            gross_pnl=out.gross_pnl.sum(), net_pnl=out.net_pnl.sum(),
            mean_cash=(daily.cash/daily.nav).mean(), prior_mean_cash=(daily.cash.shift(1).fillna(INITIAL)/prevnav).mean(),
            bank_mean=(daily.bank_cash/daily.nav).mean(), receivable_mean=(daily.receivables/daily.nav).mean(),
            payable_mean=(daily.payables/daily.nav).mean(),
            confirmed_mean=(daily.confirmed_buying_power_preopen/prevnav).mean(),
            reserved_mean=(daily.planned_buy_commitment/prevnav).mean(),
            unreserved_mean=(daily.unreserved_buying_power_preopen/prevnav).mean(),
            unfilled_buy_reserved_mean=(reservation/prevnav).mean(),
            max_single_weight=out.weight.max(), max_top3_weight=daily.top3_weight.max(),
            top1_positive_share=bycode.clip(lower=0).max()/bycode.clip(lower=0).sum(),
            top3_net_share=bycode.nlargest(3).sum()/bycode.sum(),
            max_daily_tickets=daily.order_count.max(), cap15_days=int((daily.order_count==15).sum()),
            stale_value_max=daily.stale_mark_value.max())
        if a['name']!='0050':
            b=next(v for v in accounts if v['period']=='2026' and v['name']=='0050')
            bridge=relative_bridge(daily,b['daily'])
            for key in ['id','name','scenario']: bridge[key]=a[key]
            bridges.append(bridge)
            info.update({key:float(bridge[key].sum()) for key in ['selection_trading','cash_reference','relative_cost','linked_gap']})
            planner=frame(folder,r,'planner_daily.csv'); risk=frame(folder,r,'risk_daily.csv')
            assert planner.date.tolist()==dates and risk.date.tolist()==dates
            info.update(target_exposure_mean=risk.target_exposure.mean(),
                tracking_gap_mean=planner.target_tracking_gap.mean(),
                eligible_unsubmitted_mean=planner.eligible_unsubmitted.mean())
            if 'position_exit_events.csv.gz' in r['files']:
                events=frame(folder,r,'position_exit_events.csv.gz')
                event=events[events.deferred==True][['date','code']].drop_duplicates()
                context=out.merge(event.assign(deferred=True),how='left',on=['date','code'])
                context=context[context.deferred==True].copy()
                contexts.append(context)
                info['defer_stock_days']=len(context)
                info['defer_same_day_net_pnl']=context.net_pnl.sum()
        summary.append(info)
        checks.append(dict(id=a['id'], days=len(dates), cash_identity_max_error=cash_error,
            stock_flow_nav_max_error=float(np.max(np.abs(net.to_numpy()-delta))),
            stock_pnl_total=bycode.sum(), nav_profit=float(daily.nav.iloc[-1]-INITIAL)))
    allflows=pd.concat(flows,ignore_index=True)
    allflows.to_csv(D/'stock_daily.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    pd.concat(bridges,ignore_index=True).to_csv(D/'linked_gap_daily.csv',index=False)
    pd.concat(months,ignore_index=True).to_csv(D/'monthly_pnl.csv',index=False)
    pd.DataFrame(summary).to_csv(D/'mechanisms.csv',index=False)
    pd.concat(contexts,ignore_index=True).to_csv(D/'defer_context.csv',index=False)
    stocks=allflows.groupby(['id','name','scenario','code']).agg(net_pnl=('net_pnl','sum'),
        gross_pnl=('gross_pnl','sum'),fee=('fee','sum'),max_weight=('weight','max')).reset_index()
    stocks.to_csv(D/'stocks.csv',index=False)
    pairs=[]
    for name in NAMES:
        f=stocks[(stocks.name==name)&(stocks.scenario=='F0')].set_index('code')
        x=stocks[(stocks.name==name)&(stocks.scenario=='X_local')].set_index('code')
        codes=f.index.union(x.index)
        pair=pd.DataFrame(dict(f0_pnl=f.net_pnl.reindex(codes,fill_value=0), x_pnl=x.net_pnl.reindex(codes,fill_value=0)))
        pair['delta_pnl']=pair.x_pnl-pair.f0_pnl;pair['name']=name
        pairs.append(pair.reset_index())
    pd.concat(pairs,ignore_index=True).to_csv(D/'pair_stock_delta.csv',index=False)
    write(D/'SOURCE_INDEX.json',dict(task_id=TASK, sources=sources, accounts=[{k:a[k] for k in ['id','name','scenario','period','folder']} for a in accounts]))
    write(D/'ACCOUNTING_CHECKS.json',dict(status='PASS', accounts=checks, new_accounts=0, simulations=0, replays=0, feature_builds=0))
    files=[p.name for p in D.iterdir() if p.suffix in ['.csv','.gz']]+['SOURCE_INDEX.json','ACCOUNTING_CHECKS.json']
    write(D/'RESULT.json',dict(task_id=TASK, producer=sha(__file__), files={n:sha(D/n) for n in files}))
    verify()


def verify():
    result=read(D/'RESULT.json')
    assert result['producer']==sha(__file__), 'PRODUCER_CHANGED'
    for n,digest in result['files'].items(): assert sha(D/n)==digest, n
    stocks=pd.read_csv(D/'stocks.csv',dtype={'code':str}); checks=read(D/'ACCOUNTING_CHECKS.json')['accounts']
    for a in checks:
        assert abs(stocks[stocks.id==a['id']].net_pnl.sum()-a['nav_profit']) < .0001
    bridge=pd.read_csv(D/'linked_gap_daily.csv')
    assert np.allclose(bridge.selection_trading+bridge.cash_reference+bridge.relative_cost,bridge.linked_gap,atol=1e-10,rtol=0)
    targets=pd.read_csv(D/'targets.csv')
    for aid,g in bridge.groupby('id'):
        assert abs(g.linked_gap.sum()-targets[targets.id==aid].excess.iloc[0])<1e-10
    write(D/'VERIFIED.json',dict(status='PASS', saved_hashes=len(result['files']), stock_sums=len(checks),
        linked_gap_accounts=bridge.id.nunique(), new_accounts=0, simulations=0, replays=0,
        scope='saved output totals/identity/linked bridge; prior independent wallet receipts reused, no account execution'))
    print(json.dumps(dict(status='PASS',accounts=len(checks),diagnostic_rows=len(stocks))))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['run','verify'])
    args=parser.parse_args(); {'run':run,'verify':verify}[args.command]()
