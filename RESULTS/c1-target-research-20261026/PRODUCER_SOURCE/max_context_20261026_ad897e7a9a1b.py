"""New fixed MAX native/dependent context; old data and long targets reused."""
import numpy as np
import target_research_20261026 as t
from repaired_baseline_20261021 import extend_financial
from max_policy_20261026 import max_targets
from rotation_economics_20261022 import anchor_targets
from net_shadow_20261026 import net_core_shadow
FIELDS = ['shadow', 'shadow_r20', 'shadow_r60', 'core_ma20']


def context():
    declaration = t.read(t.D / 'BATCH_030_DIAGNOSTIC_DECLARATION.json')
    parent = t.read(t.D / 'HISTORICAL_RESULT_net_shadow_first_quality_strong_recycle.json')
    assert parent['id'] == declaration['parent_id'] == '8f329b1f8fdc702d0919b7be'
    for name, digest in declaration['producer_sources'].items():
        assert t.sha(t.R / name) == digest, name
    assert declaration['new_accounts'] == declaration['new_forward'] == 0
    ctx = t.L / 'contexts/historical_monthly_max.npz'
    proofpath = t.D / 'BATCH_030_MAX_CONTEXT_DIAGNOSIS.json'
    exp = t.Experiment()
    assert (t.L / 'contexts/historical_confirmed_regime.npz').exists()
    panel, base, cal, off, full, f, long, ids = t.context(exp, 'confirmed_regime_first_quality_strong_recycle', 'historical')
    assert off == 0
    assert ids == {k: v for k, v in parent['fingerprint']['inputs'].items() if k != 'net_shadow_context'}
    measurement = t.read(t.D / 'BATCH_029_MAX_INPUT_DIAGNOSIS.json')
    assert t.sha(t.D / 'BATCH_029_MAX_INPUT_DIAGNOSIS.json') == declaration['measurement_proof_sha256']
    for name, digest in measurement['files'].items():
        assert t.sha(t.R / name) == digest, name
    statpath = t.L / 'diagnosis/historical_monthly_max.npz'
    if ctx.exists():
        proof = t.read(proofpath)
        assert proof['declaration_sha256'] == t.sha(t.D / 'BATCH_030_DIAGNOSTIC_DECLARATION.json')
        assert proof['context_sha256'] == t.sha(ctx) and proof['input_identities'] == ids
        assert proof['parent_id'] == parent['id'] and proof['producer_sources'] == declaration['producer_sources']
        with np.load(ctx, allow_pickle=False) as z:
            assert np.array_equal(z['dates'], panel['dates']) and np.array_equal(z['codes'], panel['codes'])
            return parent, panel, z['targets'], cal, dict(f, **{k: z[k] for k in FIELDS}), long, ids, proof
    if proofpath.exists():
        raise RuntimeError('Saved MAX context proof without bytes; no blind regeneration')
    with np.load(statpath, allow_pickle=False) as z:
        assert np.array_equal(z['dates'], full['dates']) and np.array_equal(z['codes'], full['codes'])
        stat = z['monthly_max']; expected_active = np.array([np.isfinite(stat[j, z['rank_pool'][j]]).all() and z['rank_pool'][j].any() for j in range(len(stat))])
        expected_removed = z['upper_decile_probe'].sum(axis=1)
    guard = exp.guard('historical')
    np.testing.assert_allclose(guard['index'], f['index'], rtol=1e-12, atol=1e-12, equal_nan=True)
    financial_path = t.R.parent / 'research_70x/revenue_asof_history.npz'
    assert t.sha(financial_path) == 'b20baa0215aca3cf13868050d0db4caee4370b8b52e44b2ef8574e7f5a12519a'
    with np.load(financial_path, allow_pickle=False) as z:
        enriched = extend_financial(full, dict(z))
    age, current, prior = enriched['revenue_age_days'], enriched['revenue_yoy_pct'], enriched['prior_revenue_yoy_pct']
    available = np.isfinite(age) & (age >= 0) & (age <= 120)
    confirmed = available & np.isfinite(current) & np.isfinite(prior) & (current > 0) & (current > prior)
    e = list(full['codes']).index('0050')
    sf = dict(index=guard['index'], vol=guard['vol'], liquidity=guard['liquidity'], shock=guard['shock'],
              coverage60=f['coverage60'], ma60=f['ma60'], market_on_by_trend={60: f['index'][:, e] >= f['ma60'][:, e]},
              revenue_available=available, revenue_confirmed=confirmed)
    for k in (10, 20, 60):
        sf['mom' + str(k)] = f['r' + str(k)]
    cfg = parent['fingerprint']['settings']['cfg']
    native, active, removed = max_targets(full, sf, cfg, stat)
    np.testing.assert_array_equal(active, expected_active)
    np.testing.assert_array_equal(removed, expected_removed)
    cut = 400
    pp = {k: v if k == 'codes' else v[:cut] for k, v in full.items()}
    pf = {k: {m: a[:cut] for m, a in v.items()} if isinstance(v, dict) else v[:cut] for k, v in sf.items()}
    pn, pa, pr = max_targets(pp, pf, cfg, stat[:cut])
    np.testing.assert_array_equal(pn, native[:cut]); np.testing.assert_array_equal(pa, active[:cut]); np.testing.assert_array_equal(pr, removed[:cut])
    drift = anchor_targets(native, f['index'], drift=True)
    market = np.asarray([t.market_allowed(f, j, e) for j in range(len(native))], bool)
    raw = t.confirmed_allocation(native, drift, market)
    praw = t.confirmed_allocation(pn, anchor_targets(pn, f['index'][:cut], drift=True), market[:cut])
    np.testing.assert_array_equal(praw, raw[:cut])
    net = net_core_shadow(f['index'], raw, .0035)
    prefixnet = net_core_shadow(f['index'][:cut], raw[:cut], .0035)
    for k in net:
        np.testing.assert_array_equal(prefixnet[k], net[k][:cut])
    nf = dict(f, **{k: net[k] for k in FIELDS})
    for j in range(len(raw)):
        np.testing.assert_array_equal(t.classify(nf, j, e)[1], t.classify(f, j, e)[1])
    ctx.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(ctx, dates=full['dates'], codes=full['codes'], native=native, targets=raw,
                        active=active, removed=removed, **net)
    nativechange = int(np.any(native != exp.data('historical')[1], axis=1).sum())
    rawchange = int(np.any(raw != base, axis=1).sum())
    proof = dict(status='PASS_INPUT_EFFECT_NOT_PERFORMANCE' if nativechange and rawchange else 'NO_INPUT_EFFECT',
                 parent_id=parent['id'], input_identities=ids, context_sha256=t.sha(ctx),
                 declaration_sha256=t.sha(t.D / 'BATCH_030_DIAGNOSTIC_DECLARATION.json'),
                 producer_sources=declaration['producer_sources'], measurement_proof_sha256=declaration['measurement_proof_sha256'],
                 active_known_days=int(active.sum()), removed_stockdays=int(removed.sum()), filter_effect_days=int((removed > 0).sum()),
                 native_changed_days=nativechange, raw_changed_days=rawchange,
                 signal_dependency_prefix_exact_rows=cut, stock_classifications_unchanged=True,
                 new_accounts=0, new_forward=0, new_native_generation=1, old_target_replay=0,
                 long_cache_rebuilt=False, new_quotes=0, source_correction_replay=0,
                 limits='Daily post-score original-pool MAX local adaptation, not2011replication or Taiwan alpha. Strictcomplete/wholepoolUNKNOWN/tieretention fixed. FinancialfirstvintageUNKNOWN originalproxy unchanged. No performance yet.')
    t.put(proofpath, proof)
    t.note('DONE B030 MAX input effects:native' + str(nativechange) + ',raw' + str(rawchange) + ',400rowprefix exact/stockclasses unchanged;one newnative zero wallets/forward;no old native/long replay.')
    print({k: proof[k] for k in ['status', 'active_known_days', 'filter_effect_days', 'native_changed_days', 'raw_changed_days']}, flush=True)
    return parent, panel, raw, cal, nf, long, ids, proof


if __name__ == '__main__':
    def forbidden(*args, **kwargs):
        raise RuntimeError('No portfolio or Planner in B030')
    t.rt.simulate = forbidden
    t.IntegrationPlanner.plan = forbidden
    context()
