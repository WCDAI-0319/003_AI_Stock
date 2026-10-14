"""Resume the same validation after a pre-simulation cache layout error."""
from common_actions import OUT, read, sha, write, stamp, verify_freeze
from revenue_cache_adapter import install


def main():
    verify_freeze()
    repair=read(OUT/'SOURCE_INTERFACE_REPAIR.json')
    review=read(OUT/'review/INTERFACE_REPAIR_REVIEW.json')
    assert repair['freeze_sha256']==sha(OUT/'FREEZE.json')
    assert review['passed'] and review['freeze_sha256']==repair['freeze_sha256']
    for name,digest in repair['adapter_code_hashes'].items():
        assert sha(OUT/name)==digest
        assert review['adapter_code_hashes'][name]==digest
    # Preserve first completed batch; no repeated arrays, targets or simulation.
    if (OUT/'forward/validation_disclosure.json').exists():
        print('Completed validation retained; adapter resume performs no further simulation')
        return
    cases=list((OUT/'forward').rglob('RUN_STARTED.json')) if (OUT/'forward').exists() else []
    assert not cases, 'Do not blindly restart an already attempted simulation case'
    install()
    import forward_actions
    forward_actions.main()
    write(OUT/'forward/INTERFACE_REPAIR_EXECUTION.json',{
        'completed_at_utc':stamp(),'freeze_sha256':repair['freeze_sha256'],
        'repair_sha256':sha(OUT/'SOURCE_INTERFACE_REPAIR.json'),
        'repair_review_sha256':sha(OUT/'review/INTERFACE_REPAIR_REVIEW.json'),
        'adapter_code_hashes':repair['adapter_code_hashes'],
        'same_frozen_strategy':True,'no_retuning':True,'same_one_batch_resumed':True,
        'first_failed_invocation_simulated_cases':0})


if __name__=='__main__': main()

