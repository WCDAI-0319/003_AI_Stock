"""Post-outcome disclosed selection revision; immutable search/grid retained."""
from pathlib import Path
import sys
import json
import shutil
import inspect
import search

_PUT=search.put
POLICY=search.OUT/'SELECTION_POLICY_REVISION.json'
STRICT=search.OUT/'comparison/strict15pct'


def prepare_selection():
    policy=json.loads(POLICY.read_text(encoding='utf-8'))
    assert not policy['2026_unsealed_at_revision'] and not policy['search_grid_changed']
    assert not (search.OUT/'FREEZE.json').exists()
    configs={c['id']:c for c in search.grid()}
    rows=search.pd.read_csv(search.OUT/'trial_metrics.csv',float_precision='round_trip')
    assert len(rows)==576 and not rows['status'].eq('FAILED').any()
    selected={};record={}
    for cap in search.CAPS:
        candidates=rows[rows.max_orders.eq(cap)]
        assert len(candidates)==144
        best=candidates.sort_values(['asset_multiple','id'],ascending=[False,True]).iloc[0]
        selected[f'Cap{cap}']={**configs[best['id']],'max_orders':cap}
        record[f'Cap{cap}']=dict(best.to_dict())
    assert all(c['id']==policy['new_main_rule_id'] for c in selected.values())
    # An atomic directory move preserves every prior strict15%-frontier ledger.
    # Resolve both paths before moving; neither may escape this output root.
    source=(search.OUT/'history').resolve();destination=STRICT.resolve()
    for path in [source,destination]:assert path.is_relative_to(search.OUT.resolve()) and path!=search.OUT.resolve()
    if not STRICT.exists():
        STRICT.parent.mkdir(parents=True,exist_ok=True)
        source.rename(destination)
        shutil.copy2(search.OUT/'selected.json',STRICT/'selected.json')
        shutil.copy2(search.OUT/'frontier.json',STRICT/'frontier.json')
    _PUT(search.OUT/'selected.json',selected)
    _PUT(search.OUT/'selection_revision_results.json',dict(
        objective='maximum10bps terminal wealth over all144 completed candidates independentlypercap',
        policy_sha256=search.sha(POLICY),historical_outcomes_preceded_policy_revision=True,
        original_grid_and_qualification_flags_unchanged=True,comparison_path='comparison/strict15pct',
        selected_records=record,rolling='Original16fixedpool; each prefix maximumwealth across all16, with original qualification flags retained as diagnostics'))


def capture_freeze(path,data):
    if path.name=='FREEZE.json':
        data.update(selection_policy_revision_sha256=search.sha(POLICY),
            selection_objective='maximum10bps terminal wealth over all144 completed candidates independentlypercap',
            strict15percent_is_comparison_not_main_exclusion=True,
            original_qualification_flags_preserved=True,
            historical_outcomes_preceded_policy_revision=True,
            rolling_selection_policy='Original16predeclaredpool; maximumwealth across all16 per expanding-prefix, qualification flags only diagnostic; continuous2020-2025wallet',
            comparison_path='comparison/strict15pct',
            target_cache_reused_without_feature_or_target_recomputation=True)
        data['code_hashes'].update({'c1_action_limits/selection_delivery.py':search.sha(Path(__file__)),
            'c1_action_limits/SELECTION_POLICY_REVISION.json':search.sha(POLICY)})
        # Root integration owners may still edit policy disclosure. Freeze only
        # through the explicit freeze-only step after their final-source notice.
        return _PUT(search.OUT/'FREEZE_PENDING.json',data)
    return _PUT(path,data)


def freeze_only():
    data=json.loads((search.OUT/'FREEZE_PENDING.json').read_text())
    assert not (search.OUT/'FREEZE.json').exists()
    current,_=search.identity()
    for name,value in current['code_hashes'].items():assert data['code_hashes'][name]==value
    assert data['selected']==json.loads((search.OUT/'selected.json').read_text())
    assert data['selection_policy_revision_sha256']==search.sha(POLICY)
    integrations=['common_actions.py','forward_actions.py','audit_actions.py','report_actions.py','reproduce_actions.py']
    data['code_hashes'].update({f'c1_action_limits/{name}':search.sha(search.OUT/name) for name in integrations})
    data['frozen_at_utc']=search.stamp()
    data['integration_hashes_added_at_initial_final_freeze_without_changing_grid_identity']=True
    _PUT(search.OUT/'FREEZE.json',data)
    print('C1CAP_REVISED_FREEZE_COMPLETE',flush=True)


def main():
    if '--freeze-only' in sys.argv:return freeze_only()
    prepare_selection()
    for key in {search.signal_key(c) for c in search.grid()}:
        assert (search.OUT/'targets'/(key+'.npz')).exists()
        assert json.loads((search.OUT/'targets'/(key+'.json')).read_text())['generated_once']
    search.signals.features=lambda panel:None
    search.put=capture_freeze
    # Preserve the entire training-cache and wallet-accounting implementation.
    # This disclosed runtime working copy changes only the post-training chooser
    # from qualified16 to all16; saved qualification diagnostics remain untouched.
    original=inspect.getsource(search.rolling)
    prior="good=[r for r in rows if r['qualified']];assert good,'No qualified prefix rule'"
    assert original.count(prior)==1
    revised=original.replace(prior,"good=rows;assert good,'No completed prefix rule'")
    exec(compile(revised,str(Path(__file__))+'#rolling_maximumwealth','exec'),search.__dict__)
    sys.argv=[sys.argv[0],'--stage','delivery'];search.main()


if __name__=='__main__':main()
