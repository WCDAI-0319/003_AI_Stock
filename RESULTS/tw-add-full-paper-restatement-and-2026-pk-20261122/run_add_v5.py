"""Run the sole Writer's verified v5 input/transaction path with the frozen ADD hooks."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tw-add-paper-cutover-and-comparison-20261122'))

from paper_cutover import NEW, add_identity, add_planner
from paper_rules import digest, execution_011, settle_adapter


RUNTIME_LIBRARY_ID='libfile_7dce892d4cc88191a6d9393e7ac49175'
RUNTIME_LIBRARY_ALIAS='libfile_fde3_f-7dce892d4cc88191a6d9393e7ac49175_3012f7677bac8191b8ec65d8205353a9'


def verify_library_runtime(verify, archive, identity_file, root):
    if identity_file is None:
        return verify(archive,identity_file,root)
    native=json.loads(Path(identity_file).read_bytes())
    if native.get('library_file_id')!=RUNTIME_LIBRARY_ALIAS:
        return verify(archive,identity_file,root)
    # The Library listing supplies this exact alias for the same fixed file.
    # The native identity, including the alias, remains the transaction evidence.
    canonical=dict(native,library_file_id=RUNTIME_LIBRARY_ID)
    with TemporaryDirectory(prefix='add-v5-library-identity-') as temporary:
        check=Path(temporary)/'identity.json'
        check.write_text(json.dumps(canonical),encoding='utf8')
        verify(archive,check,root)
    return native


def install_and_run(args):
    root=args.runtime_tree.resolve()
    sys.path.insert(0,str(root/'strategy193_final'))
    import daily193 as daily
    import planner193 as planner
    import resilient193 as resilient
    from fubon_cost_netting_replay import research_engine,replace_once
    import runtime_identity

    verify_runtime=runtime_identity.verify

    def verify(archive,metadata,runtime_root):
        return verify_library_runtime(verify_runtime,archive,metadata,runtime_root)

    verify(args.runtime_archive,args.runtime_identity,root)
    if daily.read(args.checkpoint/'decision.json').get('schema')=='strategy193.final.v1':
        from read_final193 import summarize
        print(json.dumps(summarize(args.checkpoint),ensure_ascii=False))
        return
    _,_,_,state=daily.check_checkpoint(args.checkpoint)
    settlement=daily.read(args.checkpoint/'settlement.json')
    if abs(float(state['probe']['nav'][-1])-float(settlement['nav']))>.005:
        raise ValueError('checkpoint controller NAV and latest settlement differ')
    if state['strategy']!=NEW:
        raise ValueError('the v5 ADD route requires an independently reconstructed ADD checkpoint')
    initial=state['identity']['add_paper_011']['initial_checkpoint193_sha256']
    identity=add_identity(planner.dependency_identity(),initial)
    if state['identity']!=identity:
        raise ValueError('ADD checkpoint dependency and transition identities differ')

    sim,tax,_,reserve=research_engine(True)
    executor,capacity=execution_011(sim,planner.frozen.rt.simulate,replace_once,tax)
    legacy_plan,dependency=planner.plan,planner.dependency_identity
    legacy_settlement,transaction=daily.settle_fubon,resilient.transact
    argv=sys.argv

    def add_transact(root,day,request,compute):
        request.update(add_paper_011=identity['add_paper_011'],add_v5_adapter_sha256=digest(Path(__file__)))
        return transaction(root,day,request,compute)

    try:
        planner.plan=add_planner(planner,capacity,lambda: identity,identity)
        planner.dependency_identity=lambda: identity
        daily.settle_fubon=settle_adapter(daily.daily_settlement,executor,replace_once,reserve,True)
        resilient.transact=add_transact
        runtime_identity.verify=verify
        if args.sources:
            return resilient.run(args.checkpoint,args.sources,args.output_root,args.runtime_archive,args.runtime_identity)
        import worker193
        sys.argv=[str(Path(worker193.__file__)), '--checkpoint',str(args.checkpoint),
                  '--prior',str(args.prior),'--capture',str(args.capture),'--output-root',str(args.output_root),
                  '--runtime-archive',str(args.runtime_archive),'--runtime-identity',str(args.runtime_identity)]
        return worker193.main()
    finally:
        planner.plan,planner.dependency_identity=legacy_plan,dependency
        daily.settle_fubon,resilient.transact=legacy_settlement,transaction
        runtime_identity.verify=verify_runtime
        sys.argv=argv


def parse_args():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('runtime-tree','runtime-archive','runtime-identity','checkpoint','output-root'):
        p.add_argument('--'+k,required=True,type=Path)
    p.add_argument('--sources',type=Path,help='chronologically sealed inputs for an isolated historical run')
    p.add_argument('--prior',type=Path,help='original same-project source directory needed by the live capture')
    p.add_argument('--capture',type=Path,help='new capture directory under the existing Writer transaction root')
    a=p.parse_args()
    if (a.sources is None and not (a.prior and a.capture)) or (a.sources and (a.prior or a.capture)):
        p.error('choose sealed --sources or both --prior and --capture')
    return a


if __name__=='__main__':
    install_and_run(parse_args())
