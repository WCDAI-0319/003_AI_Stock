"""Standalone 003 stable-sleeve factorial on the frozen historical engine."""
import argparse
import ast
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import pickle
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LOCAL = ROOT / "DATA/local" / OUT.name
RESULTS = ROOT / "RESULTS"
ARMS = ("C", "L", "P", "LP")
PROFILES = ("000", "001", "011")
MIN_VALUE = 20_000_000
WEIGHT = 1 / 15
EPS = 1.e-10


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def corrected(fn):
    path = RESULTS / "tw-193-oddlot-market-fill-integration-20261115/corrected_replay.py"
    definition = next(node for node in ast.parse(path.read_text(encoding="utf-8")).body
                      if isinstance(node, ast.FunctionDef) and node.name == "make_corrected")
    scope = {"inspect": inspect}
    exec(compile(ast.Module(body=[definition], type_ignores=[]), str(path), "exec"), scope)
    return scope["make_corrected"](fn)


def rolling(values, window, stat):
    frame = pd.DataFrame(values)
    return getattr(frame.rolling(window, min_periods=window), stat)().to_numpy()


def lag(values, n):
    result = np.full(values.shape, np.nan)
    result[n:] = values[:-n]
    return result


def price_features(panel, adjusted_index):
    dates = np.asarray(panel["dates"]).astype(str)
    assert len(dates) and dates[-1] <= "2025-12-31"
    codes = np.asarray(panel["codes"]).astype(str)
    stock = np.asarray([len(code) == 4 and not code.startswith("0") for code in codes])
    close, volume = (np.asarray(panel[name], float) for name in ("close", "volume"))
    high, low = (np.asarray(panel[name], float) for name in ("high", "low"))
    index = np.asarray(adjusted_index[:len(dates)], float)
    valid = np.isfinite(close) & (close > 0) & np.isfinite(volume) & (volume > 0)
    valid &= np.isfinite(index) & (index > 0)
    checked_index = np.where(valid, index, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        returns = checked_index / lag(checked_index, 1) - 1
        trend = checked_index / lag(checked_index, 60) - 1
    ma = rolling(checked_index, 60, "mean")
    downside = np.sqrt(rolling(np.minimum(returns, 0.)**2, 60, "mean"))
    above = np.isfinite(ma) & (checked_index > ma)
    below = np.isfinite(ma) & (checked_index < ma)
    eligible = np.asarray(panel["eligible"], bool) & valid & stock[None, :]
    base = eligible & above & (trend > 0.) & np.isfinite(downside)

    continuous = np.isclose(panel["actions"], 1., rtol=0, atol=1.e-12)
    band = valid & np.isfinite(high) & np.isfinite(low) & (high >= low) & (low > 0)
    usable = band & continuous
    raw = np.where(usable, close, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        intraday = np.where(usable, (high - low) / close, np.nan)
        tick = np.select([close < 10, close < 50, close < 100, close < 500, close < 1000],
                         [.01, .05, .1, .5, 1.], default=5.) / close
    traded = rolling(np.where(usable, close * volume, np.nan), 20, "median")
    recent = rolling(intraday, 5, "median")
    previous = lag(rolling(intraday, 20, "median"), 5)
    band_high = lag(rolling(raw, 10, "max"), 1)
    band_low = lag(rolling(raw, 10, "min"), 1)
    known_gate = np.isfinite(recent) & np.isfinite(previous) & np.isfinite(traded)
    known_gate &= np.isfinite(band_high) & np.isfinite(band_low) & np.isfinite(raw)
    liquidity = (traded >= MIN_VALUE) & (tick <= .0075)
    contraction = (recent <= .75 * previous) & (band_high <= 1.08 * band_low)
    recovery = (raw >= (band_high + band_low) / 2) & (raw <= 1.01 * band_high)

    etf = list(codes).index("0050")
    ret = pd.Series(returns[:, etf])
    vol20 = ret.rolling(20, min_periods=20).std().to_numpy()
    vol60 = ret.rolling(60, min_periods=60).std().to_numpy()
    market_known = np.isfinite(vol20) & np.isfinite(vol60) & np.isfinite(ma[:, etf])
    market_known &= np.isfinite(checked_index[:, etf])
    market = np.where(market_known, (checked_index[:, etf] < ma[:, etf]) & (vol20 > vol60), -1)
    return dict(dates=dates, codes=codes, base=base, downside=downside, trend=trend,
                below=below, eligible=eligible, gate_known=known_gate,
                liquid=liquidity, contraction=contraction, recovery=recovery, market=market)


class StablePlanner:
    def __init__(self, planner, features, filter_orders, arm):
        self.base = planner
        self.policy = self.base.policy
        self.f = features
        self.filter_orders = filter_orders
        self.liquidity = "L" in arm
        self.pressure = "P" in arm
        self.dates = features["dates"]
        self.codes = features["codes"]
        self.axis = {day: t for t, day in enumerate(self.dates)}
        self.exiting = np.zeros(len(self.codes), bool)
        self.bad = np.zeros(len(self.codes), np.int8)
        self.first = np.full(len(self.codes), -1)
        self.last_pressure = False
        self.daily = []
        self.targets = []

    def ranked(self, mask, j):
        ids = np.flatnonzero(mask)
        risk = np.where(np.isfinite(self.f["downside"][j, ids]), self.f["downside"][j, ids], np.inf)
        trend = np.where(np.isfinite(self.f["trend"][j, ids]), self.f["trend"][j, ids], -np.inf)
        order = np.lexsort((self.codes[ids], -trend, risk))
        return ids[order]

    def plan(self, qty, marks, cash, weights, fee, cfg, budget, confirmed, day):
        f = self.f
        t = self.axis[str(day)]
        j = t - 1
        held = qty > EPS
        occupy = qty >= 1.
        values = qty * np.where(np.isfinite(marks) & (marks > 0), marks, 0.)
        held_value = float(values.sum())
        nav = float(cash + held_value)
        assert nav > 0
        self.bad = np.where(held & f["below"][j], np.minimum(self.bad + 1, 2), 0).astype(np.int8)
        self.exiting &= held
        self.exiting |= held & (self.bad >= 2)
        regime = int(f["market"][j])
        if regime >= 0:
            self.last_pressure = regime == 1
        constrained = self.pressure and self.last_pressure
        max_slots = 9 if constrained else 15
        retained = self.ranked(held & ~self.exiting, j)
        if constrained and len(retained) > max_slots:
            self.exiting[retained[max_slots:]] = True
            retained = retained[:max_slots]
        treated = f["base"][j] & ~held
        gate_known = f["gate_known"][j]
        stage_liq = treated & gate_known & f["liquid"][j]
        stage_con = stage_liq & f["contraction"][j]
        stage_rec = stage_con & f["recovery"][j]
        admitted = (stage_rec if self.liquidity else treated).copy()
        if self.pressure and regime == -1:
            admitted[:] = False

        self.first[~admitted] = -1
        new = admitted & (self.first < 0)
        self.first[new] = t
        desired = np.zeros(len(self.codes))
        desired[retained[occupy[retained]]] = WEIGHT
        room = max(0, max_slots - int(occupy.sum()))
        # An actual sell may free a slot on a later day. It never frees today's capacity.
        for index in retained[~occupy[retained]]:
            desired[index] = min(WEIGHT, values[index] / nav) if room == 0 else WEIGHT
            if room > 0:
                room -= 1
        selected = self.ranked(admitted, j)[:room]
        desired[selected] = WEIGHT
        allowed_cash = min(confirmed, max(0., .60 * nav - held_value)) if constrained else confirmed
        orders = self.base.plan(qty, marks, cash, desired, fee, dict(cfg, parking_enabled=False),
                                budget, allowed_cash, day)
        orders = self.filter_orders(orders, qty, 15)
        buys = {int(order["index"]) for order in orders if order["side"] == "BUY"}
        for rank, index in enumerate(selected, 1):
            self.targets.append(dict(date=str(day), signal_date=f["dates"][j],
                                     first_signal_date=f["dates"][self.first[index]-1],
                                     first_eligible_session=f["dates"][self.first[index]], code=self.codes[index],
                                     selected_rank=rank, intended_at_planner=int(index) in buys))
        self.daily.append(dict(date=str(day), signal_date=f["dates"][j], market=regime,
                               pressure_cap_active=constrained, preexisting_slots=int(occupy.sum()),
                               expected_slots=max_slots, eligible=int(f["eligible"][j].sum()), pre_filter=int(treated.sum()),
                               gate_unknown=int((treated & ~gate_known).sum()),
                               liquidity_pass=int(stage_liq.sum()), contraction_pass=int(stage_con.sum()),
                               filtered_pass=int(stage_rec.sum()), ranked_candidates=int(admitted.sum()),
                               new_targets=len(selected), target_weight=float(desired.sum()),
                               exiting_held=int(self.exiting.sum()), nav_preopen=nav, holdings_preopen=held_value,
                               confirmed_before=confirmed, confirmed_after=allowed_cash,
                               planner_new_intents=sum(int(index) in buys for index in selected)))
        return orders


def write_json(path, record):
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False)+"\n",
                    encoding="utf-8", newline="\n")


def run(arm, profile, cutoff=None):
    cap_file = RESULTS / "tw-193-executable-capacity-realistic-fills-20261112/replay_capacity.py"
    unc_file = RESULTS / "tw-193-uncapped-actions-holdings-policy-20261112/uncapped.py"
    slot_file = RESULTS / "tw-193-ignore-subshare-position-cap-20261112/subshare.py"
    cp = load("stable_capacity", cap_file)
    unc = load("stable_uncapped", unc_file)
    slot = load("stable_slot", slot_file)
    cost = cp.cost
    tr = cost.tr
    exp = tr.Experiment()
    panel, raw, calendar, offset, _, f, _, ids = tr.context(exp, "original_A_strong_recycle", "historical")
    assert len(panel["dates"]) == 2194 and str(panel["dates"][-1]) == "2025-12-31" and offset == 0
    if cutoff:
        n = int(np.sum(panel["dates"].astype(str) <= cutoff))
        panel = {k: (v if k == "codes" else v[:n]) for k, v in panel.items()}
        raw = raw[:n]
    features = price_features(panel, f["index"])
    dates, codes = features["dates"], features["codes"]
    base = exp.catalog["strategies"]["preopen"]["settings"]
    cfg = dict(base["cfg"], max_orders=2*len(codes)+2, action_budget=len(codes)+1)
    etf = list(codes).index("0050")
    state_map = {"UNKNOWN":0, "STRONG":1, "WEAK":2, "MIXED":3}
    stock = np.asarray([[state_map[label] for label in tr.classify(f, t-1, etf)[1]]
                        for t in range(len(dates))], dtype=np.uint8)
    original = tr.IntegrationPlanner(codes, dict(base["policy"], stable_gate=.02), "ranked_cash",
                                     dict(kind="ticket_quota", sell_tickets=6))
    quality = unc.unlock_quality_planner(tr.frozen_quality()(original, stock, dates))
    stable = StablePlanner(quality, features, slot.filter_orders, arm)
    settings = dict(send=.05, fill=.05 if profile == "011" else 1.e9, odd=True, slip=.001)
    planner = cp.CapPlanner(stable, panel, settings) if profile == "011" else stable
    sim, _, _, _ = cost.build_engine("fractional")
    sim.__globals__["map_tickets"] = unc.map_unlimited
    if profile != "000":
        sim.__globals__["execute_batch"] = corrected(cp.patched_execution)(sim, settings)
    wallet = LOCAL / f"{arm}_{profile}{'_train' if cutoff else ''}_v2"
    if wallet.exists():
        raise ValueError(f"Existing account preserved: {wallet.name}")
    result = sim(panel, np.zeros_like(raw), .001425, cfg, calendar, path="OHLC", funding="preopen",
                 integer=True, initial_capital=1.e6, odd_lots=True, controller=None,
                 record_ledgers=True, allow_forward=False, planner=planner)
    assert len(result["dates"]) == len(dates)
    wallet.mkdir(parents=True)
    # Controller-less runs still retain a meaningful risk CSV for the ledger tooling.
    result["risk"] = stable.daily
    (wallet/"result.pkl").write_bytes(pickle.dumps(result, protocol=pickle.HIGHEST_PROTOCOL))
    tr.rt.ledger_storage.OUT = LOCAL.resolve()
    fingerprint = dict(arm=arm, profile=profile, cost="Fubon listed fee/tax proxy, no monetary rounding",
                       profile_parameters=settings if profile != "000" else None,
                       first_date=str(dates[0]), last_date=str(dates[-1]), source_ids=ids,
                       protocol_sha256=sha(OUT/"PROTOCOL.md"), runner_sha256=sha(Path(__file__)),
                       prior_execution_components={p.relative_to(ROOT).as_posix():sha(p)
                           for p in (cap_file, unc_file, slot_file, Path(cost.__file__))},
                       signal_clock="last completed TW session", holdout_2026="SEALED",
                       initial_cash=1.e6, funding="preopen", component_limit=15, new_core_stable_gate=.02)
    tr.rt.save_result(result, wallet, fingerprint, "historical")
    pd.DataFrame(stable.daily).to_csv(wallet/"stable_state.csv", index=False, lineterminator="\n")
    pd.DataFrame(stable.targets, columns=["date","signal_date","first_signal_date","first_eligible_session","code","selected_rank","intended_at_planner"]).to_csv(
        wallet/"stable_targets.csv", index=False, lineterminator="\n")
    if profile == "011":
        pd.DataFrame(planner.rows).to_csv(wallet/"preopen_capacity.csv", index=False, lineterminator="\n")
    receipt = dict(fingerprint=fingerprint, result_sha256=sha(wallet/"result.pkl"))
    receipt["files"] = {p.name:sha(p) for p in sorted(wallet.iterdir()) if p.is_file()}
    write_json(wallet/"STABLE_RECEIPT.json", receipt)
    print(wallet.name, "done", result["metrics"]["asset_multiple"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arm", choices=ARMS)
    p.add_argument("profile", choices=PROFILES)
    p.add_argument("--train", action="store_true")
    a = p.parse_args()
    run(a.arm, a.profile, "2021-12-31" if a.train else None)
