"""Guard old delivery reuse against new nondefault execution thresholds."""
import sys
import search70_stage5 as five
import run_delivery70 as reuse

_REUSE=reuse.reuse_detailed
_WRITE=five.first.write_json


def safe_reuse(panel,weights,cfg,folder,fingerprint,fee=.001,**kwargs):
    if cfg is not None and cfg.get('execution_min_error',.005)!=.005:
        return reuse._DETAILED(panel,weights,cfg,folder,fingerprint,fee,**kwargs)
    return _REUSE(panel,weights,cfg,folder,fingerprint,fee,**kwargs)


def final_write(path,data):
    if path.name=='FREEZE70.json':
        data['code_hashes'].update({f'research_70x/{name}':five.first.sha(five.OUT/name)
            for name in ['deliver_stage5.py','revenue_current70.py']})
        data['nondefault_tracking_artifact_reuse_guard']=True
        data['superseded_invalid_reuse_preserved']='stage5/invalid_reuse'
    return _WRITE(path,data)


def main():
    reuse.reuse_detailed=safe_reuse;five.first.write_json=final_write
    sys.argv=[sys.argv[0],'--stage','delivery'];five.main()


if __name__=='__main__':main()
