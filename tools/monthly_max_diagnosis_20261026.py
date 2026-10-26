"""B029: one historical measurement; no wallet, old targets or forward evaluation."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'CODE'))
import numpy as np
import pandas as pd
import target_research_20261026 as t
from monthly_max_20261026 import monthly_max_signal, price_eligibility, upper_decile_probe


def run():
    declaration = t.read(t.D / 'BATCH_029_DIAGNOSTIC_DECLARATION.json')
    parent = t.read(t.D / 'HISTORICAL_RESULT_net_shadow_first_quality_strong_recycle.json')
    assert parent['id'] == declaration['parent_id'] == '8f329b1f8fdc702d0919b7be'
    sources = declaration['producer_sources']
    for name, digest in sources.items():
        assert t.sha(t.R / name) == digest, name
    assert declaration['new_accounts'] == declaration['new_forward'] == 0
    proofpath = t.D / 'BATCH_029_MAX_INPUT_DIAGNOSIS.json'
    statpath = t.L / 'diagnosis/historical_monthly_max.npz'
    if proofpath.exists():
        proof = t.read(proofpath)
        assert proof['declaration_sha256'] == t.sha(t.D / 'BATCH_029_DIAGNOSTIC_DECLARATION.json')
        assert proof['producer_sources'] == sources and proof['parent_id'] == parent['id']
        for name, digest in proof['files'].items():
            assert t.sha(t.R / name) == digest, name
        print('REUSE exact B029 measurement; no recomputation', flush=True)
        return proof
    if statpath.exists():
        raise RuntimeError('Statistic without durable proof: preserve, no blind regeneration')
    # Fail closed rather than letting the general helper generate missing old dependencies.
    required = ['DATA/local/c1-target-research-20261026/contexts/historical_confirmed_regime.npz',
                'DATA/local/c1-data-integrity-repair-20261021/long_targets.npz',
                'DATA/local/c1-target-research-20261026/diagnosis/historical_information_discreteness60.npz']
    for name in required:
        assert (t.R / name).exists(), name
    exp = t.Experiment()
    panel, _, cal, off, full, f, _, ids = t.context(exp, 'confirmed_regime_first_quality_strong_recycle', 'historical')
    assert off == 0 and str(panel['dates'][-1]) == '2025-12-31'
    assert ids == {k: v for k, v in parent['fingerprint']['inputs'].items() if k != 'net_shadow_context'}
    guard = exp.guard('historical')
    np.testing.assert_allclose(guard['index'], f['index'], rtol=1e-12, atol=1e-12, equal_nan=True)
    sf = dict(index=guard['index'], vol=guard['vol'], liquidity=guard['liquidity'],
              shock=guard['shock'], coverage60=f['coverage60'], ma60=f['ma60'])
    for k in (10, 20, 60):
        sf['mom' + str(k)] = f['r' + str(k)]
    for k in (10, 20):
        np.testing.assert_allclose(sf['mom' + str(k)], guard['mom' + str(k)], rtol=1e-12, atol=1e-12, equal_nan=True)
    sys.path.insert(0, str(t.R / 'CODE/c1_independent_cash'))
    import signals_cash
    cfg = parent['fingerprint']['settings']['cfg']
    eligible, before = price_eligibility(full, sf, cfg, signals_cash.MIXTURES[cfg['mixture']])
    pool = np.zeros(eligible.shape, bool)
    for j in range(len(pool)):
        ix = np.flatnonzero(eligible[j])
        ix = ix[np.argsort(-sf['liquidity'][j, ix], kind='stable')[:cfg['universe']]]
        pool[j, ix] = True
    fipproof = t.read(t.D / 'BATCH_027_CONTINUOUS_PATH_INPUT_DIAGNOSIS.json')
    fippath = t.R / required[-1]
    assert t.sha(fippath) == fipproof['statistic_sha256'] == declaration['saved_fip_sha256']
    with np.load(fippath, allow_pickle=False) as z:
        assert np.array_equal(z['dates'], full['dates']) and np.array_equal(z['codes'], full['codes'])
        fip = z['discreteness']
    seen = np.isfinite(full['close']) & (full['close'] > 0)
    stat, months, audit = monthly_max_signal(full['dates'], f['index'], seen, cal)
    prefix = 400
    ps, pm, _ = monthly_max_signal(full['dates'][:prefix], f['index'][:prefix], seen[:prefix], cal)
    np.testing.assert_array_equal(stat[:prefix], ps)
    np.testing.assert_array_equal(months[:prefix], pm)
    rows = []
    masks = np.zeros(pool.shape, bool)
    for j in range(len(stat)):
        probe = upper_decile_probe(stat[j], pool[j])
        masks[j] = probe['upper_mask']
        values = stat[j, pool[j]]
        finite = values[np.isfinite(values)]
        jointly_known = probe['status'] == 'KNOWN' and np.isfinite(fip[j, pool[j]]).all()
        oldmask = pool[j] & (fip[j] >= 0)
        union = int((oldmask | masks[j]).sum()) if jointly_known else None
        row = dict(date=str(full['dates'][j]), formation_month=str(months[j]),
                   pre_shock_count=int(before[j].sum()), eligible_count=int(eligible[j].sum()),
                   pool_count=int(pool[j].sum()), max_known_count=len(finite),
                   status=probe['status'], variable=probe['variable'], cutoff=probe['cutoff'],
                   upper_count=int(masks[j].sum()), tie_count=probe['tie_count'],
                   boundary_tie_crosses_decile=probe['boundary_tie_crosses_decile'],
                   max_min=float(finite.min()) if len(finite) else None,
                   max_max=float(finite.max()) if len(finite) else None,
                   descriptive_near10pct_count=int((np.abs(finite - .1) <= .001).sum()),
                   jointly_fip_known=bool(jointly_known),
                   fip_old_excluded_count=int(oldmask.sum()) if jointly_known else None,
                   different_labels=int((oldmask ^ masks[j]).sum()) if jointly_known else None,
                   intersection=int((oldmask & masks[j]).sum()) if jointly_known else None,
                   union=union)
        rows.append(row)
    frame = pd.DataFrame(rows)
    daily = t.D / 'MAX_INPUT_DAILY.csv'
    frame.to_csv(daily, index=False)
    t.put(t.D / 'MAX_FORMATION_MONTH_AUDIT.json', audit)
    statpath.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(statpath, dates=full['dates'], codes=full['codes'], monthly_max=stat,
                        formation_month=months, price_eligible=eligible, rank_pool=pool,
                        upper_decile_probe=masks)
    known = frame.status == 'KNOWN'
    nonempty = frame.pool_count > 0
    joint = frame.jointly_fip_known
    different = int((frame.loc[joint, 'different_labels'] > 0).sum())
    crossing = int((known & frame.boundary_tie_crosses_decile).sum())
    identifiable = bool(known.any() and (known & frame.variable).any() and different > 0)
    files = [daily, t.D / 'MAX_FORMATION_MONTH_AUDIT.json', statpath]
    proof = dict(status='MEASURABLE_DISTINCT_LABELS_NOT_STRATEGY' if identifiable else 'MEASUREMENT_GAP',
                 parent_id=parent['id'], input_identities=ids,
                 declaration_sha256=t.sha(t.D / 'BATCH_029_DIAGNOSTIC_DECLARATION.json'),
                 producer_sources=sources, files={p.relative_to(t.R).as_posix(): t.sha(p) for p in files},
                 historical_rows=len(frame), nonempty_pool_days=int(nonempty.sum()),
                 fully_known_pool_days=int(known.sum()), unknown_nonempty_days=int((nonempty & ~known).sum()),
                 variable_known_days=int((known & frame.variable).sum()), boundary_tie_days=crossing,
                 upper_probe_effect_days=int((known & (frame.upper_count > 0)).sum()),
                 jointly_fip_known_days=int(joint.sum()), different_fip_label_days=different,
                 jointly_equal_fip_label_days=int((frame.loc[joint, 'different_labels'] == 0).sum()),
                 joint_label_jaccard=(float(frame.loc[joint, 'intersection'].sum() / frame.loc[joint, 'union'].sum())
                                       if frame.loc[joint, 'union'].sum() else None),
                 descriptive_near10pct_fraction=float(frame.descriptive_near10pct_count.sum() / max(1, frame.max_known_count.sum())),
                 price_prefix_exact_rows=prefix, new_accounts=0, new_forward=0, old_account_replay=0,
                 old_target_generation=0, long_cache_rebuilt=False, new_quotes=0, source_correction_replay=0,
                 limits='Strict-complete calendar MAX and linear decile are local measurement conventions. Distinct labels do not prove alpha, independence, legal limit-up, true PIT or Taiwan validity. No trading rule selected, no performance scoring, no2026 prices.')
    t.put(proofpath, proof)
    t.note('DONE B029 zero-wallet MAX measurement:' + proof['status'] + ';known' + str(proof['fully_known_pool_days']) + ',tie_days' + str(crossing) + ',differentFIP' + str(different) + ';no strategy/forward or old target regeneration.')
    print({k: v for k, v in proof.items() if k not in ('files', 'input_identities', 'producer_sources')}, flush=True)
    return proof


if __name__ == '__main__':
    def forbidden(*args, **kwargs):
        raise RuntimeError('B029 forbids portfolio/Planner/old target generation')
    t.rt.simulate = forbidden
    t.IntegrationPlanner.plan = forbidden
    sys.path.insert(0, str(t.R / 'CODE/c1_independent_cash'))
    import signals_cash
    signals_cash.targets = forbidden
    import alpha_p3
    alpha_p3.long_targets = forbidden
    run()
