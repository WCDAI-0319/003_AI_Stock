"""Resume historical research if a post-search diagnostic improves its incumbent.

The original executed adaptive program remains immutable. This recovery-only
wrapper reopens its saved stopping decisions before its existing loop. Completed
declared waves and trial caches retain their original identities.
"""
from pathlib import Path
import sys
import research_cash as r
import reuse_extension
import adaptive


def reopen(stopped, counts, latest):
    """Only a genuine wealth increase invalidates a saved no-new-high check."""
    stopped = {int(k): dict(v) for k, v in stopped.items()}
    counts = {int(k): int(v) for k, v in counts.items()}
    for cap in list(stopped):
        if latest[cap] > stopped[cap]['wealth'] * (1 + 1e-10):
            del stopped[cap]
            counts[cap] = 0
    return stopped, counts


def main():
    runner = reuse_extension.activate(r.Runner())
    checkpoint = r.OUT / 'CONVERGENCE_CHECKPOINT.json'
    saved = r.json.loads(checkpoint.read_text(encoding='utf-8'))
    latest = {cap: runner.best(cap)['asset_multiple'] for cap in r.CAPS}
    stopped, counts = reopen(saved['stopped'], saved['no_material_high_counts'], latest)
    changed = len(stopped) != len(saved['stopped'])
    if not changed:
        raise RuntimeError('No wealth increase invalidates the saved convergence check; do not replay completed research')
    source_path = Path(adaptive.__file__)
    source = source_path.read_text(encoding='utf-8')
    needle = '    while len(stopped)<4:\n'
    assert source.count(needle) == 1
    replacement = ("    from resume_adaptive import reopen\n"
                   "    stopped,no_high=reopen(stopped,no_high,{k:runner.best(k)['asset_multiple'] for k in r.CAPS})\n"
                   + needle)
    r.put(r.OUT / 'RESUME_DECLARATION.json', dict(
        declared_at_utc=r.stamp(), recovery_only=True, reads2026=False,
        original_adaptive_sha256=r.sha(source_path), wrapper_sha256=r.sha(Path(__file__)),
        previous_checkpoint=saved, latest_wealth=latest,
        reopened_caps=sorted(set(map(int, saved['stopped'])) - set(stopped)),
        reason='A post-search historical diagnostic improves wealth; old convergence evidence cannot cover its new center'))
    stopping = r.OUT / 'STOPPING.json'
    if stopping.exists():
        old = r.json.loads(stopping.read_text(encoding='utf-8'))
        r.put(r.OUT / 'STOPPING_BEFORE_DIAGNOSTIC_REOPEN.json', old)
        stopping.unlink()
    # Compiled filename and __file__ retain the old declared source identity;
    # the wrapper declaration records the one recovery-only injected statement.
    namespace = dict(__name__='adaptive_recovered', __file__=str(source_path))
    exec(compile(source.replace(needle, replacement), str(source_path), 'exec'), namespace)
    namespace['main']()


if __name__ == '__main__':
    main()
