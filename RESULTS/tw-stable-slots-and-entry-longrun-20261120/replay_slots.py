"""Fixed C/S/E/ES variants through the archived 011 account engine."""
import argparse
import importlib.util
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
PROTOCOL_SHA = "508b08ef66c91660b9ce82c09dc1de3b707295b434b28611e7849fbede0195c0"
PANEL_SHA = "81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08"
CAL_SHA = "5cd197edaeaaa230af356a2cd93a5ba1f561cbcec90bfbc23dba83286e9ecb9f"
PANEL = ROOT / "DATA/local/c1-data-integrity-repair-20261021/panel.npz"
CALENDAR = ROOT / "DATA/calendars/historical.json"
CLEANUP_COLUMNS = ["date", "code", "quantity", "mark", "age", "value_twd",
                   "nav_share", "raw_limit", "prior_volume"]


def bind_source():
    loader = importlib.util.spec_from_file_location("run_stable", PREVIOUS/"run_stable.py")
    prior = importlib.util.module_from_spec(loader)
    sys.modules[loader.name] = prior
    loader.loader.exec_module(prior)
    wallet = PRIOR_DATA/"C_011_v2"
    exact = json.loads((PREVIOUS/"AUDIT.json").read_bytes())
    receipt = json.loads((wallet/"STABLE_RECEIPT.json").read_bytes())
    assert prior.sha(OUT/"PROTOCOL.md") == PROTOCOL_SHA
    assert prior.sha(PANEL) == exact["panel_sha256"] == PANEL_SHA
    assert prior.sha(CALENDAR) == exact["calendar_sha256"] == CAL_SHA
    assert prior.sha(wallet/"result.pkl") == exact["accounts"]["C_011"]["result_sha256"] == receipt["result_sha256"]
    assert prior.sha(PREVIOUS/"run_stable.py") == receipt["fingerprint"]["runner_sha256"]
    assert prior.sha(PREVIOUS/"PROTOCOL.md") == receipt["fingerprint"]["protocol_sha256"]
    for name, digest in receipt["fingerprint"]["prior_execution_components"].items():
        assert prior.sha(ROOT/name) == digest, name
    return prior, receipt


def cleanup_intents(day, j, qty, marks, nav, cfg, policy, feature, ages, unclear_rights, orders, fee):
    values = qty * marks
    known_sell = {o["index"] for o in orders if o["side"] == "SELL"}
    candidate = (ages >= 3) & (qty >= 1) & (qty < 100)
    candidate &= ~unclear_rights & feature["ordinary"] & np.isfinite(values) & (values > 0) & (values / nav <= .0025)
    candidate &= np.isclose(marks, feature["close"][j], rtol=0, atol=1.e-9)
    volume = feature["volume"][j]
    candidate &= np.isfinite(volume) & (volume > 0)
    selected = sorted(set(np.flatnonzero(candidate)) - known_sell,
                      key=lambda i: (values[i], feature["codes"][i]))
    band = policy.get("exit_band")
    if band is None:
        band = cfg["execution_sell_band"]
    intents, trace = [], []
    for i in selected:
        code, mark = str(feature["codes"][i]), float(marks[i])
        q, limit = int(np.floor(qty[i])), mark * band
        intents.append(dict(index=int(i), code=code, side="SELL", quantity=q, qty=q,
                            limit_price=limit, limit=limit, reserved_cash=0., fee_rate=fee,
                            lower_limit=mark*.9, upper_limit=mark*1.1, parking_release=False))
        trace.append(dict(date=str(day), code=code, quantity=q, mark=mark, age=int(ages[i]),
                          value_twd=float(values[i]), nav_share=float(values[i]/nav),
                          raw_limit=limit, prior_volume=float(volume[i])))
    return intents, trace


def planner_for(prior_class, cleanup, early, trace):
    class VariantPlanner(prior_class):
        def __init__(self, *args):
            super().__init__(*args)
            self.exit_age = np.zeros(len(self.codes), dtype=np.int32)
            self.unclear_rights = np.zeros(len(self.codes), dtype=bool)
            self.held = None

        def ranked(self, mask, j):
            if not early or not mask.any() or (mask & self.held).any():
                return super().ranked(mask, j)
            ids = np.flatnonzero(mask)
            risk = self.f["downside"][j, ids]
            trend = self.f["trend"][j, ids]
            score = self.f["early_score"][j, ids]
            assert np.isfinite(risk).all() and np.isfinite(trend).all() and np.isfinite(score).all()
            return ids[np.lexsort((self.codes[ids], -trend, risk, -score))]

        def plan(self, qty, marks, cash, weights, fee, cfg, budget, confirmed, day):
            self.held = qty > 1.e-10
            orders = super().plan(qty, marks, cash, weights, fee, cfg, budget, confirmed, day)
            if not cleanup:
                return orders
            self.exit_age = np.where(self.exiting & self.held, self.exit_age + 1, 0)
            previous = self.axis[str(day)] - 1
            # A synthetic adjustment during this holding spell cannot certify a sellable share.
            self.unclear_rights = self.held & (self.unclear_rights | self.f["action_affected"][previous])
            added, proof = cleanup_intents(
                day, previous, qty, marks, self.daily[-1]["nav_preopen"],
                cfg, self.policy, self.f, self.exit_age, self.unclear_rights, orders, fee)
            trace.extend(proof)
            return orders + added

    return VariantPlanner


def run(arm, train):
    assert arm in {"S", "E", "ES"}
    prior, base = bind_source()
    cleanup, early = "S" in arm, "E" in arm
    build_features = prior.price_features
    trace, diagnostics = [], {}
    if early:
        from early_signal import build_early_signal

    def variant_features(panel, adjusted_index):
        features = build_features(panel, adjusted_index)
        if cleanup:
            features.update(close=panel["close"], volume=panel["volume"],
                            ordinary=np.array([len(c) == 4 and not c.startswith("0") for c in features["codes"]]),
                            action_affected=~np.isclose(panel["actions"],1.,rtol=0,atol=1.e-12))
        if early:
            signal = build_early_signal(panel, adjusted_index, features)
            features["base"] = signal["active"]
            features["early_score"] = signal["score"]
            diagnostics.update(active_code_sessions=int(signal["active"].sum()),
                               trigger_code_sessions=int(signal["trigger"].sum()))
        return features

    prior.price_features = variant_features
    prior.StablePlanner = planner_for(prior.StablePlanner, cleanup, early, trace)
    prior.LOCAL = LOCAL
    prior.run(arm, "011", "2021-12-31" if train else None)
    wallet = LOCAL / f"{arm}_011{'_train' if train else ''}_v2"
    evidence = wallet/"CLEANUP_INTENTS.csv"
    pd.DataFrame(trace, columns=CLEANUP_COLUMNS).to_csv(evidence, index=False, lineterminator="\n")
    receipt = json.loads((wallet/"STABLE_RECEIPT.json").read_bytes())
    prior.write_json(wallet/"VARIANT_RECEIPT.json", dict(
        arm=arm, stage="train" if train else "full", result_sha256=receipt["result_sha256"],
        stable_receipt_sha256=prior.sha(wallet/"STABLE_RECEIPT.json"),
        base_result_sha256=base["result_sha256"], cleanup_intents_sha256=prior.sha(evidence),
        cleanup_intents=len(trace), signal=diagnostics, protocol_sha256=PROTOCOL_SHA,
        adapter_sha256=prior.sha(Path(__file__)),
        early_signal_sha256=prior.sha(OUT/"early_signal.py") if early else None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arm", choices=["S", "E", "ES"])
    parser.add_argument("--train", action="store_true")
    args = parser.parse_args()
    run(args.arm, args.train)
