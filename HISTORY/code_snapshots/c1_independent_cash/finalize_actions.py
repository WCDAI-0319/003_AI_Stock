"""Fingerprint final independent-cap delivery; no simulation or selection."""
from common_actions import OUT, read, write, sha, stamp, verify_freeze

def main():
    frozen=verify_freeze();locked=sha(OUT/'FREEZE.json')
    audit=read(OUT/'VERIFIED.json');review=read(OUT/'review/FINAL_REVIEW.json')
    assert audit['passed'] and audit['freeze_sha256']==locked
    assert review['passed'] and review['freeze_sha256']==locked
    report=read(OUT/'REPORT_PROVENANCE.json')
    assert report['freeze_sha256']==locked
    forward=read(OUT/'forward/validation_disclosure.json')
    assert forward['sets']==24 and forward['freeze_sha256']==locked
    files={}
    for path in sorted(OUT.rglob('*')):
        if not path.is_file() or path.name in ('DELIVERY_MANIFEST.json','ROOT_CHECKPOINT.json'):
            continue
        relative=path.relative_to(OUT)
        if '__pycache__' in relative.parts or relative.parts[0] in ('trials','targets','cache','features'):
            continue
        files[relative.as_posix()]={'sha256':sha(path),'bytes':path.stat().st_size}
    write(OUT/'DELIVERY_MANIFEST.json',{'completed_at_utc':stamp(),'freeze_sha256':locked,
          'forward_cutoff':forward['actual_cutoff'],'prior2026exposure_disclosed':True,
          'strategies_retuned_after_this_version_forward':False,'files':files})
    write(OUT/'ROOT_CHECKPOINT.json',{'saved_at_utc':stamp(),'phase':'delivered',
          'task':'independent maximum-return strategies at15/20/25/30dailyorders pluscashactivation',
          'selected':frozen['selected'],'freeze_sha256':locked,
          'historical_accounting_passed':True,'independent_final_review_passed':True,
          'forward_cutoff':forward['actual_cutoff'],'one_batch_forward_completed':True,
          'virgin_holdout':False,'report':'REPORT.md',
          'continuation':'UseREADME/frozenreproducer innewoutput. Reusecompletedresults; do not restartcompletedcoarse/adaptive/rolling or2026validation.'})
    print(f'Final delivery saved: {len(files)} fingerprinted artifacts')

if __name__=='__main__':
    main()
