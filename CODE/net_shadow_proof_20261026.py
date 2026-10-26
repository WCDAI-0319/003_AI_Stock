"""Bind saved feature diagnosis to the exact declared inputs without replay."""


def validate_binding(proof,declaration,parent_id,input_identities,context_sha256):
    if proof.get('status')!='PASS_MECHANISM_EXERCISED_NOT_PERFORMANCE':raise ValueError('Passing input diagnosis required')
    for field in ['module_sha256','design_sha256']:
        if not proof.get(field) or proof[field]!=declaration.get(field):raise ValueError('Stale input diagnosis: '+field)
    if proof.get('parent_id')!=parent_id or declaration.get('parent_id')!=parent_id:raise ValueError('Input diagnosis parent mismatch')
    if proof.get('input_identities')!=input_identities:raise ValueError('Input diagnosis source mismatch')
    if not context_sha256 or proof.get('context_sha256')!=context_sha256:raise ValueError('Input diagnosis context mismatch')
