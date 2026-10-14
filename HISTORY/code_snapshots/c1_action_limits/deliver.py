"""Finish from shared target cache; freeze root integrations without changing grid."""
import sys
import json
import search

_PUT=search.put


def finalize(path,data):
    if path.name=='FREEZE.json':
        integrations=['common_actions.py','forward_actions.py','audit_actions.py','report_actions.py','reproduce_actions.py']
        data['code_hashes'].update({f'c1_action_limits/{name}':search.sha(search.OUT/name)
            for name in integrations+['deliver.py']})
        data['integration_hashes_added_at_final_freeze_without_changing_grid_identity']=True
        data['target_cache_reused_without_feature_or_target_recomputation']=True
    return _PUT(path,data)


def main():
    configs=search.grid();keys={search.signal_key(c) for c in configs}
    assert len(keys)==40
    for key in keys:
        assert (search.OUT/'targets'/(key+'.npz')).exists()
        info=json.loads((search.OUT/'targets'/(key+'.json')).read_text())
        assert info['generated_once']
    rows=search.pd.read_csv(search.OUT/'trial_metrics.csv')
    assert len(rows)==576 and not (rows['status']=='FAILED').any()
    # All downstream signal vectors are the existing40cache entries, including
    # rolling16. No second pass through the feature builder is necessary.
    search.signals.features=lambda panel:None
    search.put=finalize
    sys.argv=[sys.argv[0],'--stage','delivery'];search.main()


if __name__=='__main__':main()
