"""Read-only fingerprints and locked-rule identities for the action-limit study."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
CAPS = (15, 20, 25, 30)
COSTS = (5, 10, 25)

def stamp():
    return datetime.now(timezone.utc).isoformat()

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write(path, value):
    path = Path(path)
    if not path.resolve().is_relative_to(OUT.resolve()):
        raise ValueError('Write must remain inside this research output')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def verify_freeze():
    frozen = read(OUT / 'FREEZE.json')
    if read(OUT / 'selected.json') != frozen['selected']:
        raise AssertionError('Selected configuration differs from historical freeze')
    for relative, expected in frozen['code_hashes'].items():
        if sha(ROOT / relative) != expected:
            raise AssertionError(f'Frozen program changed: {relative}')
    if sha(OUT / 'SELECTION_POLICY_REVISION.json') != frozen['selection_policy_revision_sha256']:
        raise AssertionError('Historical selection-policy revision changed')
    if sha(ROOT / 'cache/history_ca_aligned.npz') != frozen['historical_panel_sha256']:
        raise AssertionError('Historical panel changed')
    if sha(ROOT / 'research_70x/revenue_asof_history.npz') != frozen['revenue_cache_sha256']:
        raise AssertionError('Historical revenue cache changed')
    selected = frozen['selected']
    if set(selected) != {f'Cap{x}' for x in CAPS}:
        raise AssertionError('Four action-limit selections required')
    for cap in CAPS:
        if selected[f'Cap{cap}']['max_orders'] != cap:
            raise AssertionError('Selected cap identity mismatch')
    return frozen

def verify_readonly_sources():
    sources = read(ROOT / 'cache/source_manifest.json')
    sources.append(read(ROOT / 'cache/supplementary_evidence.json'))
    for row in sources:
        if sha(row['path']) != row['sha256']:
            raise AssertionError(f'Read-only source changed: {row["path"]}')
    return len(sources)

def main():
    seal = OUT / 'SEAL.json'
    if seal.exists():
        print('Existing research seal retained; no future values read')
        return
    prior = read(ROOT / 'research_70x/FREEZE70.json')
    for relative, expected in prior['code_hashes'].items():
        if sha(ROOT / relative) != expected:
            raise AssertionError(f'Prior version changed: {relative}')
    sources = verify_readonly_sources()
    write(seal, {
        'sealed_at_utc': stamp(),
        'status': 'sealed_for_historical_research',
        'selection_period': '2017-01-03 to 2025-12-31',
        'caps': list(CAPS),
        'initial_capital': 1000000,
        'main_cost_bps_per_side': 10,
        'sealed_2026_panel': str(ROOT / 'cache/combined.npz'),
        'sealed_2026_panel_sha256': sha(ROOT / 'cache/combined.npz'),
        'opaque_hash_only_at_seal_no_future_arrays_or_results_loaded': True,
        'planned_cutoff_from_prior_inventory': '2026-10-12',
        'earlier_2026_exposure': True,
        'virgin_holdout': False,
        'prohibited_in_historical_search': ['cache/combined.npz', 'raw_2026', 'forward', 'forward_corrected', 'research_70x/forward', 'research_70x/forward_revenue', 'research_70x/combined_observation'],
        'unseal_requires': ['four fixed selections', 'historical freeze', 'historical verification PASS', 'independent review before forward'],
        'prior_freeze_sha256': sha(ROOT / 'research_70x/FREEZE70.json'),
        'historical_panel_sha256': sha(ROOT / 'cache/history_ca_aligned.npz'),
        'readonly_source_hashes_checked': sources,
        'new_output_only': str(OUT),
    })
    print('2026 sealed; prior programs and historical read-only sources match')

if __name__ == '__main__':
    main()
