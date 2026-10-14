"""Shared identities and read-only evidence for independent-cap/cash research."""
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
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write(path, value):
    path = Path(path)
    if not path.resolve().is_relative_to(OUT.resolve()):
        raise ValueError('New files must remain in this research version')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def verify_freeze():
    frozen = read(OUT / 'FREEZE.json')
    if read(OUT / 'selected.json') != frozen['selected']:
        raise AssertionError('Selections changed after freezing')
    if 'activated_selected' in frozen and read(OUT / 'activated_selected.json') != frozen['activated_selected']:
        raise AssertionError('Cash tradeoff selections changed after freezing')
    for relative, expected in frozen['code_hashes'].items():
        if sha(ROOT / relative) != expected:
            raise AssertionError(f'Frozen code changed: {relative}')
    for filename, field in [('cache/history_ca_aligned.npz', 'historical_panel_sha256'),
                            ('research_70x/revenue_asof_history.npz', 'revenue_cache_sha256')]:
        if sha(ROOT / filename) != frozen[field]:
            raise AssertionError(f'Historical source changed: {filename}')
    assert set(frozen['selected']) == {f'Cap{cap}' for cap in CAPS}
    assert all(frozen['selected'][f'Cap{cap}']['max_orders'] == cap for cap in CAPS)
    if 'stopping_document' in frozen:
        evidence=(OUT/frozen['stopping_document']).resolve()
        assert evidence.is_relative_to(OUT.resolve())
        assert sha(evidence)==frozen['stopping_sha256'], 'Research completion evidence changed after freezing'
    return frozen

def verify_readonly_sources():
    sources = read(ROOT / 'cache/source_manifest.json')
    sources.append(read(ROOT / 'cache/supplementary_evidence.json'))
    for source in sources:
        assert sha(source['path']) == source['sha256'], source['path']
    return len(sources)

def main():
    if (OUT / 'SEAL.json').exists():
        print('Existing seal retained; no future values loaded')
        return
    prior = read(ROOT / 'c1_action_limits/FREEZE.json')
    for relative, expected in prior['code_hashes'].items():
        assert sha(ROOT / relative) == expected, relative
    checked = verify_readonly_sources()
    write(OUT / 'SEAL.json', {
        'sealed_at_utc': stamp(), 'status': 'historical_research_only',
        'selection_period': '2017-01-03 through2025-12-31',
        'caps': list(CAPS), 'initial_capital': 1000000,
        'main_cost_bps_per_side': 10,
        'sealed_2026_panel_sha256': sha(ROOT / 'cache/combined.npz'),
        'opaque_hash_only_no_arrays_loaded': True,
        'planned_cutoff_from_existing_inventory': '2026-10-12',
        'earlier_2026_exposure': True, 'virgin_holdout': False,
        'previously_exposed_versions': ['research_70x', 'c1_action_limits'],
        'historical_research_may_read_2026_values': False,
        'historical_research_may_use_2026_for_selection': False,
        'strategy_changed_after_previous_version_2026_validation': True,
        'new_once_validation_is_only_for_this_version_not_a_new_untouched_period': True,
        'prior_version_freeze_sha256': sha(ROOT / 'c1_action_limits/FREEZE.json'),
        'historical_panel_sha256': sha(ROOT / 'cache/history_ca_aligned.npz'),
        'readonly_source_hashes_checked': checked,
        'unseal_requires': ['four final independent-cap selections', 'historical freeze',
                            'historical accounting PASS', 'independent historical review PASS'],
        'new_output_only': str(OUT),
    })
    print('New historical-only version sealed; existing frozen sources preserved')

if __name__ == '__main__':
    main()
