"""Add a shared, observable pre-open exposure ceiling to the frozen R and X accounts."""
import argparse
import hashlib
import json
from pathlib import Path
import types

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LOCAL = ROOT/'DATA/local'/OUT.name
PREV = ROOT/'RESULTS/tw-entry-selection-market-longrun-20261117'
REPLAY = ROOT/'RESULTS/tw-routing-cash-execution-attribution-20261118/replay.py'
CASES = {'RC': (False,False,False), 'XC': (False,False,True)}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(source, old, new):
    if source.count(old)!=1:
        raise ValueError('Frozen replay contract changed: '+old)
    return source.replace(old,new,1)


def reference(profile, lookback=1):
    ids=json.loads((PREV/'account_identities.json').read_bytes())
    prior=ids['R_'+profile]
    wallet=ROOT/prior['path']
    assert sha(wallet/'result.pkl')==prior['result_sha256']
    daily=pd.read_csv(wallet/'daily_account.csv',dtype={'date':str})
    assert len(daily)==2194 and daily.date.is_monotonic_increasing and daily.date.iloc[-1]=='2025-12-31'
    y=daily.exposure.astype(float)
    prior_budget=y.shift(1).rolling(lookback,min_periods=1).mean().fillna(0)
    assert y.between(0,1+1e-9).all()
    return dict(zip(daily.date,prior_budget.clip(0,1))),prior['result_sha256']


def cap_target(weights, ceiling):
    # At zero, stop fresh buying via funding. Preserve existing per-position exit intent.
    total=np.sum(weights)
    return weights * (ceiling/total) if 0<ceiling<total else weights


def cap_funding(confirmed, current_value, planning_nav, ceiling, fee):
    # Full-price reserve plus small cushion for rounding and costs; charge no unfilled sells as credit.
    limit=max(0.,ceiling*planning_nav-current_value)
    return max(0.,min(confirmed,limit/(1.+fee)))


def run(case,period,profile):
    prior,reference_sha=reference(profile)
    mechanism=case[:-2] if case.endswith('20') else case
    if case.endswith('20'):
        prior,reference_sha=reference(profile,20)
    source=REPLAY.read_text(encoding='utf-8').split("\nif __name__=='__main__':",1)[0]
    addition='''    source = replace_once(source,"        return self.base.plan(qty,marks,cash,w,fee,cfg,budget,confirmed,day)", """        ceiling=EXPOSURE_LIMIT[str(day)]
        held_value=float(np.sum(np.asarray(qty)*np.where(np.isfinite(marks),marks,0.)))
        capped=CAP_TARGET(w,ceiling)
        available=CAP_FUNDING(confirmed,held_value,nav,ceiling,fee)
        self.daily[-1].update(exposure_ceiling=ceiling,prior_holdings_value=held_value,old_target=float(w.sum()),new_target=float(capped.sum()),confirmed_before_cap=confirmed,confirmed_after_cap=available)
        return self.base.plan(qty,marks,cash,capped,fee,cfg,budget,available,day)""")
'''
    source=replace_once(source,'    sys.path.insert(0,str(PREV))',addition+'    sys.path.insert(0,str(PREV))')
    source=replace_once(source,"env.update(O=OUT,L=LOCAL,INPUTS=ROOT/'DATA/local'/PREV.name,BASE_SOURCE=PREV,CASE=case,",
        "env.update(O=OUT,L=LOCAL,INPUTS=ROOT/'DATA/local'/PREV.name,BASE_SOURCE=PREV,CASE=case,EXPOSURE_LIMIT=EXPOSURE_LIMIT,CAP_TARGET=CAP_TARGET,CAP_FUNDING=CAP_FUNDING,")
    source=replace_once(source,'INCREMENT_PROFILE=dict(case=case,','INCREMENT_PROFILE=dict(case=case,exposure_reference=REFERENCE_SHA,lookback=LOOKBACK,')
    module=types.ModuleType('prior_release_exposure_replay')
    module.__file__=str(OUT/'replay.py')
    exec(compile(source,str(REPLAY),'exec'),module.__dict__)
    module.__dict__.update(CASES={case:CASES[mechanism]},EXPOSURE_LIMIT=prior,CAP_TARGET=cap_target,CAP_FUNDING=cap_funding,
                           REFERENCE_SHA=reference_sha,LOOKBACK=20 if case.endswith('20') else 1)
    module.run(case,period,profile)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('case',choices=[*CASES,'RC20','XC20'])
    p.add_argument('period',choices=['train','full'])
    p.add_argument('profile',choices=['000','001','011'])
    args=p.parse_args()
    run(**vars(args))
