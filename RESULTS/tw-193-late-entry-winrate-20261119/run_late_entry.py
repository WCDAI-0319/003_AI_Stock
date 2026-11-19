"""Run the fixed 193 entry-study arms on the locked 2017–2025 panel."""
import argparse
import inspect
import json
from pathlib import Path
import sys
import textwrap
from types import MethodType

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
LOCAL = ROOT / "DATA/local" / OUT.name
PRIOR = ROOT / "RESULTS/tw-193-validation-and-trade-quality-20261112"
sys.path.insert(0, str(ROOT / "CODE"))


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Locked adapter seam unavailable: {before!r}")
    return source.replace(before, after, 1)


class PriorFeatures:
    def __init__(self, panel):
        dates = np.asarray(panel["dates"]).astype(str)
        if len(dates) == 0 or dates[-1] >= "2026-01-01":
            raise ValueError("sealed or empty input")
        self.codes = np.asarray(panel["codes"]).astype(str)
        self.axis = {day: i for i, day in enumerate(dates)}
        self.close = close = np.asarray(panel["close"], float)
        volume = np.asarray(panel["volume"], float)
        actions = np.asarray(panel["actions"], float)
        self.etf = list(self.codes).index("0050")
        self.known = np.zeros(close.shape, bool)
        self.rally = np.zeros(close.shape, bool)
        self.weak = np.zeros(close.shape, bool)
        self.recovery = np.zeros(close.shape, bool)
        self.market_down = np.full(len(dates), None, object)
        valid = np.isfinite(close) & (close > 0) & np.isfinite(volume) & (volume > 0)
        valid &= np.isclose(actions, 1., rtol=0., atol=1.e-12)
        for t in range(21, len(dates)):
            w = close[t-21:t]
            ok = valid[t-21:t].all(axis=0)
            peak = np.max(w[10:-1], axis=0)
            self.known[t] = ok
            self.rally[t] = ok & (peak >= 1.15 * w[0])
            self.weak[t] = ok & (w[-1] <= .95 * peak) & (w[-1] < w[-4])
            self.recovery[t] = ok & (w[-1] > w[-2]) & (w[-1] >= w[-6:-1].mean(axis=0))
            if ok[self.etf]:
                self.market_down[t] = bool(w[-1, self.etf] < w[0, self.etf])
        self.dates = dates


class EntryOverlay:
    def __init__(self, mode, features):
        self.mode = mode
        self.features = features
        self.pending = {}
        self.events = []

    def orders(self, orders, qty, weights, t):
        if self.mode == "base":
            return orders
        f = self.features
        for i, (initial, state) in list(self.pending.items()):
            if qty[i] > 1.e-10 or weights[i] <= 1.e-12:
                del self.pending[i]
            elif state == "WAIT":
                if t - initial > 5:
                    self.pending[i] = initial, "EXPIRED"
                elif f.recovery[t, i]:
                    self.pending[i] = initial, "RECOVERED"
        result = []
        for order in orders:
            i = int(order["index"])
            if order["side"] != "BUY" or i == f.etf or qty[i] > 1.e-10:
                result.append(order)
                continue
            triggered = f.rally[t, i] and f.weak[t, i]
            state = "UNCHANGED"
            new_qty = order["quantity"]
            if self.mode == "delay":
                if i not in self.pending and triggered:
                    self.pending[i] = t, "WAIT"
                if i in self.pending:
                    _, state = self.pending[i]
                    if state in {"WAIT", "EXPIRED"}:
                        new_qty = 0
            elif triggered:
                state = "HALF"
                new_qty = int(np.floor(order["quantity"] * .5))
            if state != "UNCHANGED":
                self.events.append({
                    "date": f.dates[t], "code": f.codes[i], "action": state,
                    "original_qty": order["quantity"], "applied_qty": new_qty,
                })
            if new_qty > 0:
                if new_qty != order["quantity"]:
                    order = dict(order, quantity=new_qty, qty=new_qty,
                                 reserved_cash=new_qty * order["limit_price"] * (1. + order["fee_rate"]))
                result.append(order)
        return result


class TracedPlanner:
    def __init__(self, quality, features, core, mode):
        self.quality = quality
        self.policy = quality.policy
        self.features = features
        self.core = core
        self.overlay = EntryOverlay(mode, features)
        self.snapshots = []
        if mode == "base":
            original = quality.original
            method = type(original).plan
            code = textwrap.dedent(inspect.getsource(method))
            before = "errors=weights*nav-values;error=cfg.get('execution_min_error',.01)"
            code = replace_once(
                code, before,
                before + "\n    errors_before_quality=errors.copy()\n    errors=self._quality_owner.apply(errors,qty,day)",
            )
            before = "    if 'backfill' in self.modes:"
            code = replace_once(code, before, (
                "    self._late_entry_observe(errors_before_quality, errors, buys, desired, intents)\n" + before
            ))
            namespace = dict(method.__globals__)
            exec(compile(code, "<fixed-planner-trace>", "exec"), namespace)
            original._late_entry_observe = self.capture
            original.plan = MethodType(namespace["plan"], original)

    def capture(self, pre_quality, post_quality, buy_indices, desired, funded):
        self.observed = (pre_quality, post_quality, {i: n for n, i in enumerate(buy_indices, 1)}, {
            o["index"]: (int(np.floor(d["quantity"] + 1.e-9)), int(np.floor(o["quantity"] + 1.e-9)))
            for d, o in zip(desired, funded) if o["side"] == "BUY"
        })

    def plan(self, qty, marks, cash, weights, fee, cfg, budget, confirmed, day):
        self.observed = None
        orders = self.quality.plan(qty, marks, cash, weights, fee, cfg, budget, confirmed, day)
        f = self.features
        t = f.axis[str(day)]
        if self.overlay.mode == "base":
            if self.observed is None:
                pre = post = np.zeros(len(weights))
                ranks, quantities = {}, {}
            else:
                pre, post, ranks, quantities = self.observed
            proposed = {x["index"] for x in orders if x["side"] == "BUY"}
            native = self.core[t-1]
            for i in np.flatnonzero((qty > 1.e-10) | (weights > 1.e-12) | (native > 1.e-12)):
                desired_qty, funded_qty = quantities.get(i, (0, 0))
                constraint = "UNKNOWN"
                if weights[i] > 1.e-12 and qty[i] <= 1.e-10:
                    if not np.isfinite(f.close[t-1, i]) or f.close[t-1, i] <= 0:
                        constraint = "NO_FRESH_MARK"
                    elif pre[i] > 0 and post[i] == 0:
                        constraint = "ORIGINAL_QUALITY_WEAK"
                    elif self.observed is not None and i not in ranks:
                        constraint = "BELOW_BUY_ERROR"
                    elif i in proposed:
                        constraint = "PLANNED_INTENT"
                    elif desired_qty >= 1 and funded_qty < 1:
                        constraint = "CONFIRMED_BUYING_POWER"
                    elif funded_qty >= 1:
                        constraint = "DAILY_TICKET_CAP"
                    elif i in ranks:
                        constraint = "SUBSHARE_DESIRED"
                known = bool(f.known[t, i])
                self.snapshots.append({
                    "date": str(day), "decision_date": f.dates[t-1], "code": f.codes[i],
                    "prior_units": float(qty[i]), "target_weight": float(weights[i]),
                    "native_core_weight": float(native[i]), "execution_eligible": (i in ranks) if self.observed is not None else None,
                    "planner_buy_rank": ranks.get(i), "pre_funding_qty_floor": desired_qty,
                    "post_funding_qty_floor": funded_qty, "confirmed_cash_twd": confirmed,
                    "funding_blocked": constraint == "CONFIRMED_BUYING_POWER" if desired_qty >= 1 else None,
                    "ticket_blocked": constraint == "DAILY_TICKET_CAP" if funded_qty >= 1 else None,
                    "constraint_reason": constraint,
                    "price_known": known, "rally": bool(f.rally[t, i]) if known else None,
                    "weak": bool(f.weak[t, i]) if known else None, "market_down": f.market_down[t],
                    "limit_not_touched": None,
                })
        return self.overlay.orders(orders, qty, weights, t)


def run(arm, pressure):
    import importlib.util

    spec = importlib.util.spec_from_file_location("locked_cost_comparison", PRIOR / "replay_cost.py")
    cost = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cost)
    instances = []

    class PlannerFactory:
        def __call__(self, planner, panel, native):
            wrapper = TracedPlanner(planner, PriorFeatures(panel), native, arm)
            instances.append(wrapper)
            return wrapper

    source = inspect.getsource(cost.run)
    before = " if cost_type=='flat35_buffer':"
    source = replace_once(
        source, before,
        " if mode!='benchmark':\n  native=exp.data('historical')[1]\n"
        "  planner=planner_factory(planner,panel,native)\n" + before,
    )
    source = replace_once(source, "folder=L/key", "folder=L/(arm+'_'+key)")
    source = replace_once(source, "(O/(key+'.json'))", "(O/(arm+'_'+key+'.json'))")
    source = replace_once(source, "'account_id':key,'period'", "'account_id':arm+'_'+key,'late_entry_arm':arm,'period'")
    env = dict(cost.__dict__, L=LOCAL, O=LOCAL, planner_factory=PlannerFactory(), arm=arm)
    exec(compile(source, "<task-locked-cost-run>", "exec"), env)
    LOCAL.mkdir(parents=True, exist_ok=True)
    capacity = .05 if pressure else None
    env["run"]("benchmark" if arm == "0050" else "base", capacity=capacity)
    key = ("benchmark" if arm == "0050" else "base") + "_OHLC_fractional" + ("_cap5" if pressure else "")
    folder = LOCAL / (arm + "_" + key)
    if arm != "0050":
        wrapper, = instances
        if arm == "base":
            signal = pd.DataFrame(wrapper.snapshots)
            signal.to_csv(folder / "signal_state.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
        else:
            events = pd.DataFrame(wrapper.overlay.events, columns=["date", "code", "action", "original_qty", "applied_qty"])
            events.to_csv(folder / "overlay_events.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arm", choices=["base", "delay", "half", "0050"])
    p.add_argument("--pressure", action="store_true")
    args = p.parse_args()
    run(args.arm, args.pressure)
