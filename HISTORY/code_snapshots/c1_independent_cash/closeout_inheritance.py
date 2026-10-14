"""Exact feasible-set inheritance closure; no new signal or execution search."""
from pathlib import Path
import research_cash as r
import adaptive


def apply(runner):
    proposal=adaptive.inheritance(runner)
    stage='DELIVERY_INHERIT_'+r.digest(proposal)[:12]
    adaptive.wave(runner,stage,proposal,Path(__file__),
        'Final feasibleclosure:largerpermission copies existinglowerwinner with exactlysame internalbudget/targets/policy; cached path only')
    assert all(runner.best(high)['asset_multiple']>=runner.best(low)['asset_multiple']-1e-8
        for high in r.CAPS for low in r.CAPS if high>low)
