"""Verify existing B031, or guard its archival restore; portfolio calls forbidden."""
from pathlib import Path
import pickle
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'CODE'))
import target_research_20261026 as t
from max_context_20261026 import context
from max_recovery_20261026 import validate_payload


def guarded_restore():
    declaration = t.read(t.D / 'BATCH_031.json')
    source = t.R / 'CODE/max_study_20261026.py'
    assert t.sha(source) == declaration['runner_sha256']
    # The original producer remains byte-identical. Only a recovery check is added.
    text = source.read_text(encoding='utf8')
    needle = "saved=pickle.loads(payload.read_bytes());assert saved['case']==c;"
    assert text.count(needle) == 1
    text = text.replace(needle, needle + '_validate_payload(saved,c,fp);')
    ns = dict(__name__='guarded_original_MAX_producer', __file__=str(source), _validate_payload=validate_payload)
    exec(compile(text, '<guarded-original-MAX-recovery-only>', 'exec'), ns)
    def forbidden(*args, **kwargs):
        raise RuntimeError('Recovery forbids any new/repeated portfolio calculation')
    t.rt.simulate = forbidden
    # Existing COMPLETE is independently verified against its current bound context.
    c = ns['case']()
    correction = t.read(t.D / 'MAX_INHERITED_PRODUCER_CORRECTION.json')
    assert correction['id'] == t.keyfor(c)
    assert correction['status'] == 'PASS_BOUND_BRANCH_EQUIVALENCE_METADATA_CORRECTION_ONLY'
    assert correction['audit_tool_sha256'] == t.sha(t.R / 'tools/max_inherited_source_audit_20261026.py')
    assert t.sha(t.R / correction['source_path']) == correction['actual_working_source_sha256']
    assert t.sha(t.R / correction['archived_recorded_source']) == correction['recorded_parent_inherited_sha256']
    row = t.completed(c)
    if row is not None:
        parent, panel, _, _, _, _, ids, proof = context()
        fp = row['fingerprint']
        assert fp['inputs'] == dict(ids, monthly_max_context=proof['context_sha256'])
        assert fp['parent_historical_id'] == parent['id']
        assert fp['parent_receipt_sha256'] == t.sha(t.R / parent['folder'] / 'receipt.json')
        for field in ['settings', 'recipe', 'applied_policy']:
            assert fp[field] == parent['fingerprint'][field]
        assert fp['max_design_sha256'] == declaration['design_sha256']
        assert fp['max_input_diagnosis_sha256'] == declaration['input_diagnosis_sha256']
        assert t.sha(t.D / 'BATCH_030_MAX_CONTEXT_DIAGNOSIS.json') == declaration['input_diagnosis_sha256']
        assert fp['cutoff'] == str(panel['dates'][-1]) == '2025-12-31'
        assert correction['id'] == row['id'] and correction['input_identities'] == ids
        assert correction['recorded_receipt_unchanged_sha256'] == t.sha(t.R / row['folder'] / 'receipt.json')
        for name, digest in fp['producer_sources'].items():
            if name == correction['source_path']:
                assert digest == correction['recorded_parent_inherited_sha256']
                assert t.sha(t.R / name) == correction['actual_working_source_sha256']
                assert t.sha(t.R / correction['archived_recorded_source']) == digest
            else:
                assert t.sha(t.R / name) == digest, name
        payload = t.L / 'numerical' / (row['id'] + '.pkl')
        validate_payload(pickle.loads(payload.read_bytes()), c, fp)
        evidence = dict(status='PASS_EXISTING_IDENTITY_NO_REPLAY', id=row['id'],
                        payload_sha256=t.sha(payload), original_producer_sha256=t.sha(source),
                        guard_module_sha256=t.sha(t.R / 'CODE/max_recovery_20261026.py'),
                        guard_tool_sha256=t.sha(__file__), context_sha256=proof['context_sha256'],
                        new_accounts=0, numerical_replays=0,
                        limitation='Original B031 producer preserved. Future archival recovery uses this adapter; no direct oldrunner payload recovery. Fullfingerprint mismatch stops and preserves files, never recomputes.')
        t.put(t.D / 'MAX_RECOVERY_BINDING_VERIFICATION.json', evidence)
        print(evidence['status'], row['id'], flush=True)
        return row
    # Only a matching already-durable payload can enter the original export path.
    payload = t.L / 'numerical' / (t.keyfor(c) + '.pkl')
    if not payload.exists():
        raise RuntimeError('No durable payload; no recovery or calculation permitted')
    return ns['run']()


if __name__ == '__main__':
    guarded_restore()
