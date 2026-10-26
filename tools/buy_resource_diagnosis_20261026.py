"""Historical saved-account resource evidence; never replay an account."""
from pathlib import Path
import sys, importlib.util
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(R / 'CODE'))
import target_research_20261026 as t


def main():
    out = t.D / 'BATCH_003_RESOURCE_DIAGNOSIS.json'
    if out.exists():
        print('REUSE', t.read(out)['conclusion'])
        return
    assert (t.D / 'BATCH_003_DIAGNOSTIC_DECLARATION.json').exists()
    folder = t.D / 'ledgers/ff2d1986795f1180c0eb3374'
    receipt = t.read(folder / 'receipt.json')
    assert receipt['case']['version'] == 'confirmed_regime_quality'
    assert receipt['case']['period'] == 'historical'
    for name, digest in receipt['files'].items():
        assert t.sha(folder / name) == digest
    # Deny every account/planner entry point in this diagnosis process.
    def forbidden(*args, **kwargs):
        raise RuntimeError('No simulation or planner replay in saved-account diagnosis')
    t.rt.simulate = forbidden
    t.IntegrationPlanner.plan = forbidden
    exp = t.Experiment()
    panel, raw, cal, off, full, f, long, ids = t.context(exp, 'confirmed_regime_quality', 'historical')
    settings = receipt['fingerprint']['settings']
    cfg = settings['cfg']
    spec = importlib.util.spec_from_file_location('diagnostic_original_probe', R / 'CODE/c1_frcs_20261016/rules.py')
    rules = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rules)
    ctrl = rules.Controller(t.TargetController({k: v[off:] for k, v in f.items()}, panel['codes'], receipt['fingerprint']['recipe'], long['targets'][off:], long['ready'][off:]), dict(kind='probe', destination='cash'))
    assert ctrl.p == dict(kind='probe', destination='cash')
    dates = panel['dates'].astype(str)
    codes = panel['codes'].astype(str)
    etf = list(codes).index('0050')
    weights = np.zeros_like(raw)
    stock = np.zeros(raw.shape, np.uint8)
    for day in range(len(raw)):
        weights[day], _, _ = ctrl.decide(day, raw[day-1] if day else np.zeros(raw.shape[1]), 1e6, cfg)
        _, labels = t.classify(f, off+day-1, etf)
        stock[day] = np.select([labels == 'STRONG', labels == 'WEAK', labels == 'MIXED'], [1, 2, 3], 0)
    daily = pd.read_csv(folder / 'daily_account.csv', float_precision='round_trip')
    risk = pd.read_csv(folder / 'risk_daily.csv', float_precision='round_trip')
    assert np.array_equal(daily.date.to_numpy(), dates)
    positions = {d: i for i, d in enumerate(dates)}
    risk_indices = [positions[d] for d in risk.date]
    exposure_error = np.max(np.abs(weights[risk_indices].sum(axis=1)-risk.target_exposure.to_numpy()), initial=0)
    assert exposure_error < 1e-12, exposure_error
    holdings = pd.read_csv(folder / 'holdings.csv.gz', dtype={'code': str}, float_precision='round_trip')
    quantities = holdings.pivot(index='date', columns='code', values='quantity').reindex(index=dates, columns=codes).fillna(0).shift(1).fillna(0).to_numpy()
    # Reconstruct only the exogenous quote carry, including split adjustments.
    # Quantities and cash come exclusively from saved actual account records.
    marks = np.full(raw.shape, np.nan)
    carried = np.full(raw.shape[1], np.nan)
    for day in range(len(raw)):
        marks[day] = carried
        action = panel['actions'][day]
        assert np.isfinite(action).all() and (action > 0).all()
        carried = carried / action
        close = panel['close'][day]
        good = np.isfinite(close) & (close > 0)
        carried[good] = close[good]
    values = quantities * np.where(np.isfinite(marks), marks, 0.)
    prior_nav = daily.prior_net_cash.to_numpy() + values.sum(axis=1)
    expected_prior = np.r_[1e6, daily.nav.to_numpy()[:-1]]
    nav_relative_error = np.max(np.abs(prior_nav-expected_prior)/expected_prior)
    assert nav_relative_error < 1e-12, nav_relative_error
    error = weights * prior_nav[:, None] - values
    error[(stock == 2) & (error > 0) & (np.arange(len(codes))[None, :] != etf)] = 0
    gates = np.full(raw.shape, cfg.get('buy_min_error', cfg.get('execution_min_error', .01)))
    stable = (weights > 1e-10) & (quantities >= 1)
    gates[stable] = np.maximum(gates[stable], .05)
    eligible = np.isfinite(marks) & (marks > 0) & (error > 1e-10) & (error >= gates * prior_nav[:, None])
    quantity_reference = marks * (cfg['execution_buy_band'] if cfg.get('quantity_reference') == 'limit' else 1.)
    desired_qty = np.divide(error, quantity_reference, out=np.zeros_like(error), where=np.isfinite(quantity_reference) & (quantity_reference > 0))
    eligible &= desired_qty >= 1
    eligible[:, etf] = False
    orders = pd.read_csv(folder / 'orders.csv.gz', dtype={'code': str}, float_precision='round_trip')
    submitted = np.zeros(raw.shape, bool)
    for order in orders[orders.side == 'BUY'].itertuples():
        submitted[positions[order.date], list(codes).index(order.code)] = True
    primary = orders if 'parking_intent' not in orders else orders[~orders.parking_intent.fillna(False).astype(bool)]
    ticket_count = primary.groupby('date').size().reindex(dates, fill_value=0).to_numpy()
    leftover = daily.confirmed_buying_power_preopen.to_numpy() - daily.primary_buy_reservation.to_numpy()
    # Zero remaining cash cannot fund any share. Positive residuals are UNKNOWN
    # here: no inference from parking cash, rounding or missing order details.
    exhausted_cash = leftover <= 1e-8
    resource = (ticket_count == 15) | exhausted_cash
    excluded = eligible & ~submitted & resource[:, None]
    streak = np.zeros(len(codes), int)
    max_streak = np.zeros(len(codes), int)
    repeated = np.zeros(raw.shape, bool)
    for day in range(len(raw)):
        streak = np.where(excluded[day], streak + 1, 0)
        max_streak = np.maximum(max_streak, streak)
        repeated[day] = streak >= 2
    proof = dict(wallet_id=folder.name, period='historical', new_strategy_accounts=0, new_forward_diagnostics=0,
                 method='NAV-independent original probe/cash external targets plus saved quantities/cash/orders; simulator and planner disabled',
                 source_receipt_sha256=t.sha(folder / 'receipt.json'), producer_sha256=t.sha(__file__), input_identities=ids,
                 target_exposure_max_absolute_error=float(exposure_error), prior_nav_max_relative_error=float(nav_relative_error),
                 historical_days=len(dates), eligible_buy_stock_days=int(eligible.sum()),
                 submitted_unfilled_still_counted=True, primary_cap_days=int((ticket_count == 15).sum()), cash_zero_days=int(exhausted_cash.sum()),
                 proven_excluded_stock_days=int(excluded.sum()), repeated_excluded_stock_days=int(repeated.sum()),
                 names_with_repeated_exclusion=int((max_streak >= 2).sum()), max_consecutive_exclusion=int(max_streak.max()),
                 unknown_unsubmitted_stock_days=int((eligible & ~submitted & ~resource[:, None]).sum()),
                 conclusion='RECURRENT_RESOURCE_EXCLUSION_PROVEN' if repeated.any() else 'DECLINE_WAIT_HYPOTHESIS_NO_RECURRENT_PROOF',
                 limits='No forward returns or profitability attribution; cap/cash proof conservative, positive residual cash remains UNKNOWN. Does not establish benefit from wait priority.')
    cache = t.L / 'diagnosis'
    cache.mkdir(exist_ok=True)
    np.savez_compressed(cache / 'historical_resource_evidence.npz', dates=dates, codes=codes, eligible=eligible, submitted=submitted, excluded=excluded, repeated=repeated, primary_ticket_count=ticket_count)
    t.put(out, proof)
    t.note('BATCH003 historical resource diagnosis: '+proof['conclusion']+'; '+str(proof['repeated_excluded_stock_days'])+' repeatedstockdays; zero newaccounts/forward. Benefit not established.')
    print(proof)


if __name__ == '__main__':
    main()
