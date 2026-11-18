"""Run the predeclared limit and exit-slot changes on the frozen R runner."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PREV = ROOT / 'RESULTS/tw-entry-selection-market-longrun-20261117'
SOURCE = PREV / 'run_selection.py'
LOCAL = ROOT / 'DATA/local' / OUT.name
CASES = {'L': (False,True,False), 'X': (False,False,True),
         'LX': (False,True,True), 'ILX': (True,True,True)}


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Frozen runner contract changed: ' + old)
    return source.replace(old,new,1)


def run(case, period, profile):
    immediate, raise_limit, clear_exit_slots = CASES[case]
    original = SOURCE.read_text(encoding='utf-8')
    source = original.split("\nif __name__=='__main__':",1)[0]
    source = replace_once(source,"    assert not (L/account).exists()", "    account=CASE+'_'+PERIOD+'_'+profile\n    assert not (L/account).exists()")
    source = replace_once(source,"            planner.policy['stable_gate']=.02", """            planner.policy['stable_gate']=.02
            if CLEAR_EXIT_SLOTS:
                assert planner.policy.get('exit_band') is not None
                planner.policy['exit_min_error']=0.0""")
    source = replace_once(source,"        if BUY_GATE==0:cfg=dict(cfg,buy_min_error=0.)", """        if BUY_GATE==0:cfg=dict(cfg,buy_min_error=0.)
        if RAISE_LIMIT:
            assert cfg['execution_buy_band']==.99
            cfg=dict(cfg,execution_buy_band=1.0)""")
    source = replace_once(source,"'grid_family':FAMILY", "'increment_profile':INCREMENT_PROFILE,'grid_family':FAMILY")
    source = replace_once(source,'env=dict(cp.cost.__dict__,O=O,L=L,setup=setup,hook=hook,save=save,account=account,','env=dict(cp.cost.__dict__,O=O,L=L,setup=setup,hook=hook,save=save,account=account,INCREMENT_PROFILE=INCREMENT_PROFILE,')
    for name in ['causal_multi_score.npy','fallback_score.npy','market.npy','breadth.npy','market_vol.npy']:
        source = source.replace("L/"+repr(name),"INPUTS/"+repr(name))
    source = replace_once(source, "(L/name).read_bytes()", "(INPUTS/name).read_bytes()")
    source = replace_once(source, "np.load(L/('causal_multi_score.npy'", "np.load(INPUTS/('causal_multi_score.npy'")
    source = replace_once(source, "(O/'selection_core.py').read_bytes()", "(BASE_SOURCE/'selection_core.py').read_bytes()")
    sys.path.insert(0,str(PREV))
    spec=importlib.util.spec_from_file_location('frozen_selection_runner',SOURCE)
    module=importlib.util.module_from_spec(spec)
    env=module.__dict__
    exec(compile(source,str(SOURCE),'exec'),env)
    env.update(O=OUT,L=LOCAL,INPUTS=ROOT/'DATA/local'/PREV.name,BASE_SOURCE=PREV,CASE=case,
               RAISE_LIMIT=raise_limit,CLEAR_EXIT_SLOTS=clear_exit_slots,
               INCREMENT_PROFILE=dict(case=case,raise_buy_limit_to_previous_mark=raise_limit,
                                      clear_eligible_exit_slot_without_minimum_error=clear_exit_slots,
                                      source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
               PERIOD=period,CUTOFF='2021-12-31' if period=='train' else '2025-12-31',
               FAMILY='R',P1='0.8',P2='1',SCORE_KIND='multi',NEW_EXIT=False,IMMEDIATE=immediate,
               SWITCH=False,NAME_RISK=None,TOTAL_RISK=None,BUY_GATE=.02,EXTRA_G=None,EXTRA_US=None,VERIFY=False,RECOVERY=False)
    env['policy'].FAMILY='R'
    env['run']('X',profile)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('case',choices=CASES)
    p.add_argument('period',choices=['train','full'])
    p.add_argument('profile',choices=['000','001','011'])
    args=p.parse_args()
    run(args.case,args.period,args.profile)
