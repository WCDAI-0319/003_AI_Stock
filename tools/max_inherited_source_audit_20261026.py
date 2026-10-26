"""Resolve one inherited producer hash without rewriting receipts or rerunning science."""
from pathlib import Path
import ast
import hashlib
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'CODE'))
import numpy as np
import target_research_20261026 as t


def audit():
    row = t.read(t.D / 'HISTORICAL_RESULT_monthly_max_net_shadow_first_quality_strong_recycle.json')
    name = 'CODE/target_research_20261026.py'
    recorded = row['fingerprint']['producer_sources'][name]
    current = t.R / name
    old = t.D / 'PRODUCER_SOURCE' / ('target_research_20261026_' + recorded[:12] + '.py')
    assert t.sha(old) == recorded
    base = '3a1c5d4abf653c90d9b53909f308c4a638ad3c32'
    priorbytes = subprocess.check_output(['git', 'show', base + ':' + name], cwd=t.R)
    # Git stores LF; compare source text, while preserving the actual local byte hash.
    assert priorbytes.decode('utf8').splitlines() == current.read_text(encoding='utf8').splitlines()
    a, b = ast.parse(old.read_text(encoding='utf8')), ast.parse(current.read_text(encoding='utf8'))
    functions = ['keyfor', 'completed', 'frozen_quality', 'benchmark', 'put', 'note']
    for n in functions:
        left = next(x for x in a.body if isinstance(x, ast.FunctionDef) and x.name == n)
        right = next(x for x in b.body if isinstance(x, ast.FunctionDef) and x.name == n)
        assert ast.dump(left, include_attributes=False) == ast.dump(right, include_attributes=False), n
    ai = [ast.dump(x, include_attributes=False) for x in a.body if isinstance(x, (ast.Import, ast.ImportFrom))]
    bi = [ast.dump(x, include_attributes=False) for x in b.body if isinstance(x, (ast.Import, ast.ImportFrom))]
    assert ai == bi
    ns = dict(__name__='old_parent_source_readonly_audit', __file__=str(current))
    exec(compile(old.read_text(encoding='utf8'), str(old), 'exec'), ns)
    version = 'confirmed_regime_first_quality_strong_recycle'
    assert ns['case'](version, 'historical') == t.case(version, 'historical')
    exp = t.Experiment()
    # Both take the existing confirmed_regime cache branch; no target generation.
    assert (t.L / 'contexts/historical_confirmed_regime.npz').exists()
    left = ns['context'](exp, version, 'historical')
    right = t.context(exp, version, 'historical')
    assert left[2:4] == right[2:4] and left[-1] == right[-1]
    for i in (0, 4, 5, 6):
        assert set(left[i]) == set(right[i])
        for field in left[i]:
            np.testing.assert_array_equal(left[i][field], right[i][field])
    np.testing.assert_array_equal(left[1], right[1])
    differences = []
    for n, h in row['fingerprint']['producer_sources'].items():
        if t.sha(t.R / n) != h:
            differences.append(n)
    assert differences == [name]
    evidence = dict(status='PASS_BOUND_BRANCH_EQUIVALENCE_METADATA_CORRECTION_ONLY', id=row['id'],
                    recorded_parent_inherited_sha256=recorded, actual_working_source_sha256=t.sha(current),
                    source_path=name, archived_recorded_source=old.relative_to(t.R).as_posix(),
                    pre_run_git_base=base, pre_run_source_text_matches=True,
                    identical_function_asts=functions, import_asts_identical=True,
                    fixed_case_equal=True, bound_cached_context_arrays_exact_equal=True,
                    input_identities=right[-1], all_other_recorded_producer_files_match=True,
                    recorded_receipt_unchanged_sha256=t.sha(t.R / row['folder'] / 'receipt.json'),
                    audit_tool_sha256=t.sha(__file__), new_accounts=0, numerical_replays=0,
                    limitation='B031 inherited old helper-module hash from parent. Actual working source matches pre-run Git base and unchanged file; no process-level source attestation. This audit verifies only functions/imports and fixed historical cached branch used by MAX, not other branches or old t.run. Original scientific producer/receipt/payload preserved.')
    t.put(t.D / 'MAX_INHERITED_PRODUCER_CORRECTION.json', evidence)
    print(evidence['status'], row['id'], flush=True)
    return evidence


if __name__ == '__main__':
    def forbidden(*args, **kwargs):
        raise RuntimeError('Source audit forbids any portfolio calculation')
    t.rt.simulate = forbidden
    audit()
