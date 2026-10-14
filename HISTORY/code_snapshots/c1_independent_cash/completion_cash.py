"""Honest completion evidence: numerical convergence or finite best-tested study.

The parent authorized closing the original at-most-twelve-round study without
making further optimization a completion condition. This never invents an E
pass, and keeps the original non-converged checkpoint intact.
"""
import research_cash as r


def document(runner):
    stopping=r.OUT/'STOPPING.json'
    if stopping.exists():
        data=r.json.loads(stopping.read_text(encoding='utf-8'))
        if all(abs(data['caps'][str(cap)]['wealth']-runner.best(cap)['asset_multiple'])<=
            runner.best(cap)['asset_multiple']*1e-10 for cap in r.CAPS):return stopping
    checkpoint=r.OUT/'CONVERGENCE_CHECKPOINT.json'
    data=r.json.loads(checkpoint.read_text(encoding='utf-8'))
    assert data['round']>=12,'Original numerical method is still running; do not close early'
    assert (r.OUT/f'stages/D_inherit_closure_{data["round"]:02}/RESULT.json').exists()
    path=r.OUT/'FINITE_RESEARCH_CLOSEOUT.json'
    r.put(path,dict(updated_at_utc=r.stamp(),completion_evidence_type='finite_exploration_best_tested',
        numerical_convergence_achieved=False,no_global_optimum_claim=True,
        original_rounds_completed=data['round'],original_checkpoint_sha256=r.sha(checkpoint),
        original_checkpoint_preserved=True,original_no_material_high_counts=data['no_material_high_counts'],
        authorization='Parent instruction: do not turn additional improvement into a completion condition; complete original at-most12 rounds, higheraction F and required ledgers/controls/rolling',
        reads2026=False,current_best={str(cap):runner.best(cap)['asset_multiple'] for cap in r.CAPS},
        source_sha256=r.sha(r.OUT/'completion_cash.py')))
    return path


def is_finite(runner):
    checkpoint=r.OUT/'CONVERGENCE_CHECKPOINT.json'
    if not checkpoint.exists():return False
    if r.json.loads(checkpoint.read_text(encoding='utf-8'))['round']<12:return False
    return document(runner).name=='FINITE_RESEARCH_CLOSEOUT.json'


if __name__=='__main__':
    import reuse_extension
    print(document(reuse_extension.activate(r.Runner())).name)
