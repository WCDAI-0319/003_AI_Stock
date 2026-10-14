"""Historical issuer revenue proxy joined only at declared availability dates."""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
sys.path.insert(0, str(ROOT / 'src'))
from data import load_panel, write_json, sha, SOURCE

SOURCE_FILE = SOURCE / 'derived/job3_third_revision/i_revenue_inventory_20260922/i_mops_revenue_issuer_panel_2017_2025.csv.gz'


def attach(panel, records):
    dates = np.asarray(panel['dates']).astype(str)
    codes = np.asarray(panel['codes']).astype(str)
    clock = dates.astype('datetime64[D]')
    shape = (len(dates), len(codes))
    cm = {code: i for i, code in enumerate(codes)}
    result = {name: np.full(shape, np.nan) for name in
              ['revenue_yoy_pct', 'prior_revenue_yoy_pct', 'revenue_age_days']}
    result['revenue_available_at'] = np.full(shape, '', dtype='<U10')
    for code, g in records.groupby('company_code'):
        if code not in cm:
            continue
        g = g.sort_values('available_at').drop_duplicates('available_at', keep='last')
        published = g.available_at.to_numpy(dtype=str)
        found = np.searchsorted(published, dates, side='right') - 1
        known = found >= 0
        ix = np.maximum(found, 0)
        col = cm[code]
        available = published[ix]
        assert np.all(available[known] <= dates[known])
        for name in ['revenue_yoy_pct', 'prior_revenue_yoy_pct']:
            values = pd.to_numeric(g[name], errors='coerce').to_numpy(dtype=float)
            result[name][known, col] = values[ix[known]]
        result['revenue_age_days'][known, col] = (clock[known] - available[known].astype('datetime64[D]')).astype(float)
        result['revenue_available_at'][known, col] = available[known]
    return dict(dates=dates, codes=codes, **result)


def records():
    return pd.read_csv(SOURCE_FILE, dtype={'company_code': str}, usecols=[
        'company_code', 'available_at', 'revenue_yoy_pct', 'prior_revenue_yoy_pct'])


def inject(panel, path=None):
    if path is not None:
        with np.load(path, allow_pickle=False) as z:
            joined = dict(z)
        np.testing.assert_equal(joined.pop('dates'), panel['dates'])
        np.testing.assert_equal(joined.pop('codes'), panel['codes'])
    else:
        joined = attach(panel, records())
        joined.pop('dates')
        joined.pop('codes')
    return {**panel, **joined}


def main():
    panel = load_panel(ROOT / 'cache/history_ca_aligned.npz')
    assert panel['dates'][-1] < '2026-01-01'
    source_before = sha(SOURCE_FILE)
    joined = attach(panel, records())
    np.savez_compressed(OUT / 'revenue_asof_history.npz', **joined)
    assert sha(SOURCE_FILE) == source_before
    valid = np.isfinite(joined['revenue_age_days'])
    write_json(OUT / 'revenue_asof_manifest.json', dict(
        source=str(SOURCE_FILE), source_sha256=source_before,
        program_sha256=sha(Path(__file__)), cache_sha256=sha(OUT / 'revenue_asof_history.npz'),
        sessions=len(panel['dates']), codes=len(panel['codes']),
        joined_known_cells=int(valid.sum()),
        minimum_age_days=float(joined['revenue_age_days'][valid].min()),
        maximum_availability_date=str(np.unique(joined['revenue_available_at'])[-1]),
        availability='available_at<=decision_date; caller orders next session. No backwards availability fill.',
        source_limitation='Source panel uses modeled monthly publication date and may include retrospective vendor revisions; PIT proxy only.',
        forward_limitation='Only available2017-2025 issuer records reused.2026 latest-known data expires under fixed freshness guard; no2026 revenue values guessed.'))
    print('REVENUE_ASOF_READY', OUT / 'revenue_asof_history.npz', flush=True)


if __name__ == '__main__':
    main()
