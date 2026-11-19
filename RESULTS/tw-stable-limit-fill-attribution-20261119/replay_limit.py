"""Replay C/011 with its original planner or one legal upward tick on a flat buy."""
import argparse
from decimal import Decimal
import inspect
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LOCAL = ROOT / "DATA/local" / OUT.name
PREVIOUS = ROOT / "RESULTS/tw-stable-sleeve-architecture-20261119"
PRIOR_DATA = ROOT / "DATA/local" / PREVIOUS.name
PROTOCOL_HASH = "52f040011aac40794ca999eee4ca9e00d0519a0e7a2e8ac8f1275f3ec2cd32ba"


def bind_source():
    sys.path.insert(0, str(PREVIOUS))
    import run_stable as original

    assert original.sha(OUT/"PROTOCOL.md")==PROTOCOL_HASH
    accepted = json.loads((PREVIOUS/"AUDIT.json").read_bytes())
    exact = accepted["accounts"]["C_011"]["result_sha256"]
    folder = PRIOR_DATA/"C_011_v2"
    saved = json.loads((folder/"STABLE_RECEIPT.json").read_bytes())
    assert original.sha(folder/"result.pkl")==exact==saved["result_sha256"]
    assert original.sha(PREVIOUS/"run_stable.py")==saved["fingerprint"]["runner_sha256"]
    assert original.sha(PREVIOUS/"PROTOCOL.md")==saved["fingerprint"]["protocol_sha256"]
    for name,digest in saved["fingerprint"]["prior_execution_components"].items():
        assert original.sha(ROOT/name)==digest,name
    return original, saved


def raise_flat_buys(intents, qty, marks, fee, day, tick, round_price, changes):
    for order in intents:
        index = int(order["index"])
        mark = marks[index]
        if (order["side"] != "BUY" or qty[index] > 1.e-10
                or not np.isfinite(mark) or mark <= 0):
            continue
        code = order["code"]
        old = round_price(order["limit_price"], "BUY", code)
        next_price = Decimal(str(old)) + Decimal(str(tick(old,code)))
        proposed = round_price(float(next_price), "BUY", code)
        limit = min(mark, round_price(order["upper_limit"], "BUY", code))
        if proposed <= old or proposed > limit + 1.e-10:
            continue
        raw_q = order["quantity"]
        order.update(limit_price=proposed,limit=proposed,reserved_cash=raw_q*proposed*(1.+fee))
        changes.append(dict(date=str(day),code=code,old_limit=old,new_limit=proposed,
                            preopen_mark=float(mark),legal_ceil=limit,
                            raw_intent_quantity=raw_q,delta=proposed-old))


def with_price_hook(unlock_quality, add_one_tick, changes):
    if not add_one_tick:
        return unlock_quality
    # Both adapters share the original planner. Insert before its ranked-cash calculation.
    code = inspect.getsource(unlock_quality)
    before = "    env=dict(type(original).plan.__globals__,map_tickets=map_unlimited)"
    assert code.count(before) == 1
    marker = "    # Funding is reserved BEFORE observing quotes or any same-day sell fill."
    intervention = "    self._one_tick(intents,qty,marks,fee,day)\n"
    patch = (f"    needle={marker!r}\n"
             "    assert source.count(needle)==1\n"
             f"    source=source.replace(needle,{intervention!r}+needle,1)\n")
    replaced = code.replace(before,patch+before,1)
    namespace = dict(unlock_quality.__globals__)
    exec(compile(replaced,"<one-tick-pre-funding-planner>","exec"),namespace)
    factory = namespace["unlock_quality_planner"]

    def apply(quality):
        original = quality.original
        from engine_activation import round_price, tick
        original._one_tick = lambda intents,q,marks,fee,day: raise_flat_buys(
            intents,q,marks,fee,day,tick,round_price,changes)
        return factory(quality)

    return apply


def run(variant, train):
    original, base = bind_source()
    assert variant in ("original","one_tick")
    changes = []
    loader = original.load
    initial_local = original.LOCAL

    def wrap_load(name,path):
        module = loader(name,path)
        if name=="stable_uncapped":
            module.unlock_quality_planner = with_price_hook(
                module.unlock_quality_planner, variant=="one_tick", changes)
        return module

    folder = LOCAL / variant
    wallet = folder / ("C_011_train_v2" if train else "C_011_v2")
    try:
        original.LOCAL = folder
        original.load = wrap_load
        original.run("C","011","2021-12-31" if train else None)
    finally:
        original.LOCAL = initial_local
        original.load = loader
    manifest = json.loads((wallet/"STABLE_RECEIPT.json").read_bytes())
    if variant=="original" and not train:
        assert manifest["result_sha256"] == base["result_sha256"], "original 011 account changed"
        for name in ("daily_account.csv","stable_targets.csv","stable_state.csv"):
            assert manifest["files"][name]==base["files"][name],name
    evidence = wallet/"PRICE_INTENTS.csv"
    pd.DataFrame(changes,columns=["date","code","old_limit","new_limit","preopen_mark","legal_ceil","raw_intent_quantity","delta"]).to_csv(
        evidence,index=False,lineterminator="\n")
    original.write_json(wallet/"PRICE_RECEIPT.json",dict(
        variant=variant, stage="train" if train else "full", stable_receipt_sha256=original.sha(wallet/"STABLE_RECEIPT.json"),
        base_result_sha256=base["result_sha256"], price_intents_sha256=original.sha(evidence),
        result_sha256=manifest["result_sha256"], protocol_sha256=PROTOCOL_HASH,
        adapter_sha256=original.sha(Path(__file__)), populated_price_intents=len(changes)))
    return wallet


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("variant",choices=["original","one_tick"])
    p.add_argument("--train",action="store_true")
    a=p.parse_args()
    run(a.variant,a.train)
