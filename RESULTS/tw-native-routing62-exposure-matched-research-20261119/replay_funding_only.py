"""Replay with the same causal ceiling on funding, preserving each original target weight."""
import argparse
from pathlib import Path
import types


HERE = Path(__file__).resolve()
BASE = HERE.with_name('replay.py')
CASES = {'RF': (False,False,False), 'XF': (False,False,True)}


def run(case,period,profile):
    src=BASE.read_text(encoding='utf-8').split("\nif __name__=='__main__':",1)[0]
    key="module.__file__=str(OUT/'replay.py')"
    assert src.count(key)==1
    src=src.replace(key,"module.__file__=str(OUT/'replay_funding_only.py')",1)
    key="INCREMENT_PROFILE=dict(case=case,exposure_reference=REFERENCE_SHA,lookback=LOOKBACK,"
    assert src.count(key)==1
    src=src.replace(key,key+"funding_only=True,",1)
    module=types.ModuleType('funding_only_case')
    module.__file__=str(HERE)
    exec(compile(src,str(BASE),'exec'),module.__dict__)
    module.CASES=CASES
    module.cap_target=lambda weights,ceiling: weights
    module.run(case,period,profile)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('case',choices=CASES)
    p.add_argument('period',choices=['train','full'])
    p.add_argument('profile',choices=['000','001','011'])
    run(**vars(p.parse_args()))
