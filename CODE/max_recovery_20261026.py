"""Recovery-only guard; never changes a saved scientific producer or result."""
def validate_payload(saved, expected_case, expected_fingerprint):
    if saved.get('case') != expected_case or saved.get('fingerprint') != expected_fingerprint:
        raise ValueError('MAX_PAYLOAD_SCIENTIFIC_IDENTITY_MISMATCH_PRESERVE_NO_RETRY')
