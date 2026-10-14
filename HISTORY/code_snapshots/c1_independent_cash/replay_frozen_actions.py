"""Run the original frozen replay with the verified cache layout adapter."""
from common_actions import OUT, read, sha, verify_freeze
from revenue_cache_adapter import install


def main():
    verify_freeze()
    review=read(OUT/'review/INTERFACE_REPAIR_REVIEW.json')
    repair=read(OUT/'SOURCE_INTERFACE_REPAIR.json')
    assert review['passed'] and review['freeze_sha256']==sha(OUT/'FREEZE.json')
    for name,digest in repair['adapter_code_hashes'].items():
        assert sha(OUT/name)==digest==review['adapter_code_hashes'][name]
    install()
    import reproduce_actions
    reproduce_actions.main()


if __name__=='__main__': main()
