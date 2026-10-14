"""Delayed observed legacy vectors: diagnostic only, never an eligible strategy."""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
sys.path.insert(0, str(ROOT / 'src'))
from data import load_panel, write_json, sha
from engine import simulate
from run_research import summary, save_result


def main():
    source = OUT / 'legacy_targets_available_after_execution.csv.gz'
    if not source.exists():
        raise FileNotFoundError('Need execution-date-keyed vector extract; decision date alone is unsafe')
    p = load_panel(ROOT / 'cache/history_ca_aligned.npz')
    rows = pd.read_csv(source, dtype={'code':str})
    assert (rows.decision_date < rows.execution_date).all()
    assert (rows.available_after_close_date == rows.execution_date).all()
    weights = np.zeros_like(p['close'])
    dm = {str(date): i for i, date in enumerate(p['dates'])}
    cm = {str(code): i for i, code in enumerate(p['codes'])}
    unmatched = []
    for row in rows.itertuples():
        if row.target_weight < 0 or not np.isfinite(row.target_weight):
            raise ValueError('Invalid original target')
        if row.available_after_close_date not in dm or row.code not in cm:
            if row.target_weight > 0:
                unmatched.append(dict(date=row.available_after_close_date, code=row.code, weight=row.target_weight))
            continue
        weights[dm[row.available_after_close_date], cm[row.code]] = row.target_weight
    sums = weights.sum(axis=1)
    if sums.max() > 1+1e-9:
        raise ValueError('Original vectors exceed unlevered budget; no normalization to force replay')
    result = simulate(p, weights, .001, detailed=True)
    folder = OUT / 'diagnostic_legacy_delayed/cost_10bps'
    save_result(result, folder)
    write_json(OUT / 'diagnostic_legacy_delayed/DISCLOSURE.json', dict(
        extracted_source_sha256=sha(source),
        timing='Vector depends on legacy execution-day valuation. Only available at execution_date CLOSE, used by newengine FOLLOWING session; an extra lag versus original decision_date.',
        original_reported_asset_multiple=74.44159644694209,
        new_delayed_diagnostic_metrics=summary(result),
        unmatched_positive_target_rows=unmatched,
        qualifies_as_candidate=False, reproducible_online_rule=False,
        future_2026_implementation_available=False,
        upstream_native_signal_formation_and_source_labels_fully_certified=False,
        note='Observed-output diagnostic only; cannot establish70x compliant strategy, native source causality, or a replicable2026 rule.'))
    print('LEGACY_DELAYED_DIAGNOSTIC', json.dumps(summary(result)))


if __name__ == '__main__':
    main()
