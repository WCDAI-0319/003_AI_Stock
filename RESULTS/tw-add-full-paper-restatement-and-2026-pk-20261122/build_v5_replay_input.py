"""Build the prior-session input for a historical v5 acceptance check."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tw-add-paper-cutover-and-comparison-20261122'))

from paper_cutover import add_identity
from paper_rules import digest


def build(args):
    sys.path.insert(0,str(args.runtime_tree.resolve()/'strategy193_final'))
    import daily193 as daily
    import planner193 as planner

    trace=json.loads((args.restated/'11_SESSION_LEDGER.json').read_bytes())
    record=trace[-1]
    if record['plan']['date']!='2026-11-20':
        raise ValueError('11/20 is the preselected historical verification session')
    approved=json.loads((args.restated/'ARCHIVED_RESTATEMENT_PROOF.json').read_bytes())
    if digest(args.archive19)!=approved['archive_proofs']['2026-11-19']['zip_sha256']:
        raise ValueError('wrong original archival source for 11/19')
    with ZipFile(args.archive19) as archive:
        meta=json.loads(archive.read('checkpoint/checkpoint193.json'))
        market=archive.read('checkpoint/market.npz')
        if sha256(market).hexdigest()!=meta['files']['market.npz']:
            raise ValueError('original 11/19 archive market changed')
    latest=args.restated/'legacy_v18_checkpoint/checkpoint193.json'
    original=json.loads(latest.read_bytes())
    if original['runtime']['sha256']!=digest(args.runtime_archive):
        raise ValueError('the v18-recorded runtime archive and downloaded file differ')
    identity=add_identity(planner.dependency_identity(),digest(latest))
    state=dict(record['controller'],schema='strategy193.controller.v1',identity=identity)
    account=record['account']
    if abs(float(state['probe']['nav'][-1])-float(trace[-2]['settlement']['nav']))>.005:
        raise ValueError('historical 11/20 input contains a non-causal probe NAV')
    decision=dict(schema='strategy193.decision.v1',plan=record['plan'],
                  account_sha256=planner.digest(account),state_sha256=planner.digest(state))
    checkpoint=args.dest/'checkpoint'
    checkpoint.mkdir(parents=True,exist_ok=False)
    (checkpoint/'market.npz').write_bytes(market)
    for name,value in [('account',account),('decision',decision),('next_state',state),('settlement',trace[-2]['settlement'])]:
        daily.write(checkpoint/(name+'.json'),value)
    meta.update(files={name:digest(checkpoint/name) for name in meta['files']},
                settlement_sha256=digest(checkpoint/'settlement.json'))
    daily.write(checkpoint/'checkpoint193.json',meta)
    daily.check_checkpoint(checkpoint)
    daily.write(args.dest/'historical_runtime_identity.json',original['runtime'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('runtime-tree','runtime-archive','archive19','restated','dest'):
        p.add_argument('--'+name,required=True,type=Path)
    build(p.parse_args())
