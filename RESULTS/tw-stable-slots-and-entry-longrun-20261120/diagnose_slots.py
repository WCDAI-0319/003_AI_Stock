"""Attribute C/011 slot occupation from two frozen 2017–2025 ledgers."""

from bisect import bisect_left
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DATA = ROOT / "DATA/local"
PRIOR = ROOT / "RESULTS/tw-stable-limit-fill-attribution-20261119"
SLEEVE = ROOT / "RESULTS/tw-stable-sleeve-architecture-20261119"
SOURCE_PANEL = DATA / "c1-data-integrity-repair-20261021/panel.npz"
FEATURES = DATA / "c1-data-integrity-repair-20261021/controller_features.npz"
CATALOG = ROOT / "MODEL/c1_execution_activation_20261014/strategies.json"
ARMS = {"original": 352, "one_tick": 646}
EPS = 1.e-10
FEE = .001425
UNKNOWN = "UNKNOWN"
HORIZONS = (5, 10, 20)
HISTORICAL_FILES = (
    "stable_state.csv", "stable_targets.csv", "daily_account.csv", "holdings.csv.gz",
    "fills.csv.gz", "orders.csv.gz", "preopen_capacity.csv",
)
KEYS = ["arm", "code", "first_signal_date"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_script(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def json_file(path):
    return json.loads(path.read_bytes())


def read(path):
    return pd.read_csv(path, dtype={"date": str, "code": str}, float_precision="round_trip")


def share_band(qty):
    if qty < 1:
        return "<1"
    if qty < 100:
        return "1-<100"
    return "100-<1000" if qty < 1000 else ">=1000"


def origin(qty, historical_action, trade_depletion, crossing):
    if qty < 1:
        return "SUBSHARE_NON_SLOT"
    if crossing:
        return "ACTION_CROSSING_SLOT"
    if qty >= 100:
        return "NORMAL_SIZE"
    if trade_depletion:
        return "SMALL_MIXED_ACTION_AND_SELL" if historical_action else "PROVEN_TRADING_RESIDUE"
    return "SMALL_WITH_ACTION_HISTORY" if historical_action else "SMALL_UNRESOLVED"


def cap_quantity(qty, past_volume):
    if not np.isfinite(past_volume):
        return 0, "UNKNOWN_PRIOR_VOLUME"
    result = min(qty, int(np.floor(.05*past_volume)))
    return result, "CAP_CUT" if result < qty else "WITHIN_CAP"


def single_release_reaches_candidate(occupied, fractional_retained, prior_clears):
    return occupied == 15 and fractional_retained == 0 and bool(prior_clears)


class ProbeCash:
    """Single-session fixed confirmed cash. No credits from a hypothetical sell."""

    def __init__(self, amount):
        self.remaining = amount

    def due_date(self, _):
        return "ISOLATED_CONFIRMED_T_PLUS_2"

    def available(self, *_):
        return self.remaining

    def can_buy(self, requirement, *_):
        return requirement <= self.remaining + 1.e-7

    def add(self, _, amount):
        if amount < 0:
            self.remaining += amount

    def minimum_projected_balance(self):
        return self.remaining

    @property
    def economic_cash(self):
        return self.remaining


class Model:
    def __init__(self):
        self.sources = {}
        with np.load(SOURCE_PANEL, allow_pickle=False) as panel:
            self.panel = {k:panel[k] for k in ("dates","codes","open","high","low","close","volume","actions","eligible")}
        self.dates = self.panel["dates"].astype(str)
        self.codes = self.panel["codes"].astype(str)
        assert tuple(self.dates[[0,-1]]) == ("2017-01-03", "2025-12-31")
        assert len(self.dates) == 2194 and np.all(self.dates[1:] > self.dates[:-1])
        self.di = dict(zip(self.dates, range(len(self.dates))))
        self.ci = dict(zip(self.codes, range(len(self.codes))))
        self.ordinary = np.array([len(c) == 4 and not c.startswith("0") for c in self.codes])
        assert len(self.ci) == len(self.codes)
        for path in (FEATURES, CATALOG, SLEEVE/"run_stable.py", OUT/"PROTOCOL.md", OUT/"INPUT.md",
                     PRIOR/"EXECUTION_AUDIT.json", PRIOR/"FUNDING_AND_ORDER_BRIDGE.csv", Path(__file__).resolve()):
            self.pin(path)
        stable = load_script("slot_diagnostic_stable", SLEEVE/"run_stable.py")
        with np.load(FEATURES, allow_pickle=False) as package:
            self.features_source = {k: package[k] for k in ("dates", "codes", "index", "ma20", "ma60", "r20",
                                                            "coverage20", "coverage60")}
        assert np.array_equal(self.features_source["dates"].astype(str), self.dates)
        assert np.array_equal(self.features_source["codes"].astype(str), self.codes)
        self.features = stable.price_features(self.panel, self.features_source["index"])
        first = json_file(DATA/PRIOR.name/"original/C_011_v2/STABLE_RECEIPT.json")
        assert self.pin(SOURCE_PANEL) == first["fingerprint"]["source_ids"]["historical_panel"]
        assert self.sources[(SLEEVE/"run_stable.py").relative_to(ROOT).as_posix()] == first["fingerprint"]["runner_sha256"]
        for name, expected in first["fingerprint"]["prior_execution_components"].items():
            assert self.pin(ROOT/name) == expected
        capacity_file = ROOT/"RESULTS/tw-193-executable-capacity-realistic-fills-20261112/replay_capacity.py"
        self.pin(ROOT/"RESULTS/tw-193-oddlot-market-fill-integration-20261115/corrected_replay.py")
        capacity = load_script("slot_diagnostic_capacity", capacity_file)
        self.avg_volume = capacity.past_volume(self.panel)
        self.classify = capacity.cost.tr.classify
        self.pin(Path(self.classify.__code__.co_filename))
        self.pin(Path(capacity.cost.tr.rt.simulate.__code__.co_filename))
        sim, _, _, self.reserve = capacity.cost.build_engine("fractional")
        params = first["fingerprint"]["profile_parameters"]
        assert params == {"send": .05, "fill": .05, "odd": True, "slip": .001}
        self.execute = stable.corrected(capacity.patched_execution)(sim, params)
        self.map_tickets = capacity.cost.tr.rt.simulate.__globals__["map_tickets"]
        self.round = self.map_tickets.__globals__["round_price"]
        settings = json_file(CATALOG)["strategies"]["preopen"]["settings"]
        self.cfg, self.policy = settings["cfg"], settings["policy"]
        self.buy_band = self.cfg["execution_buy_band"]
        self.exit_band = self.policy.get("exit_band", self.cfg["execution_sell_band"])
        self.index0050 = self.ci["0050"]
        self.ohlc = np.stack([self.panel[k] for k in ("open","high","low","close")],axis=-1)
        o, h, l, c = (self.ohlc[:,:,i] for i in range(4))
        v = self.panel["volume"]
        self.valid = (np.isfinite(self.ohlc).all(axis=-1) & (l>0) & (o>=l-EPS) & (o<=h+EPS)
                      & (c>=l-EPS) & (c<=h+EPS) & (h>=l) & np.isfinite(v) & (v>0))
        self.normal_action = np.isclose(self.panel["actions"],1.,rtol=1.e-12,atol=0.)
        assert (self.panel["actions"]>0).all() and np.isfinite(self.panel["actions"]).all()

    def pin(self, path):
        value = digest(path)
        self.sources[path.relative_to(ROOT).as_posix()] = value
        return value

    def rank(self, admitted, j):
        feature = self.features
        ids = np.flatnonzero(admitted)
        return ids[np.lexsort((self.codes[ids],-feature["trend"][j,ids],feature["downside"][j,ids]))]

    def probe(self, side, t, i, mark, desired, confirmed, held):
        if not self.normal_action[t,i]:
            return dict(status="STALE_ACTION")
        if not self.valid[t,i]:
            return dict(status="INVALID_BAR")
        code = self.codes[i]
        band = self.buy_band if side == "BUY" else self.exit_band
        limit = self.round(mark*band, side, code)
        if side == "BUY":
            raw_cash_qty = confirmed/(mark*band*(1+FEE))
            desired = min(desired, raw_cash_qty)
        q, cap_status = cap_quantity(desired, self.avg_volume[t,i])
        row = dict(limit=limit, prior20_avg_volume=self.avg_volume[t,i], submitted_qty=np.floor(q),
                   preopen_cap_status=cap_status)
        if q < 1:
            status = cap_status if cap_status == "UNKNOWN_PRIOR_VOLUME" else "INSUFFICIENT_CASH_OR_PREOPEN_CAP"
            return dict(**row, status=status)
        intent = dict(index=0, code=code, side=side, quantity=float(q), qty=float(q),
                      limit_price=limit, limit=limit, reserved_cash=0, fee_rate=FEE,
                      lower_limit=mark*.9, upper_limit=mark*1.1, parking_release=False, preopen_funded=True)
        batch = self.map_tickets([intent], self.dates[t], 2, True, True)
        if not batch:
            return dict(**row, status="NO_MODEL_TICKET")
        row["reserved"] = sum(self.reserve(tkt, FEE) for tkt in batch) if side == "BUY" else 0.
        if row["reserved"] > confirmed + 1.e-7:
            return dict(**row, status="INSUFFICIENT_CONFIRMED_WITH_TICKET_MINIMUMS")
        account = ProbeCash(confirmed)
        qty = np.array([held], dtype=float)
        events = self.execute(batch, self.ohlc[t,i:i+1], self.panel["volume"][t,i:i+1], qty,
                              account, self.dates[t], FEE, "OHLC", "preopen")
        filled_qty = sum(evt["quantity"] for evt in events)
        filled_value = sum(evt["notional"] for evt in events)
        return dict(**row, status="MODEL_PATH_PASS" if filled_qty > 0 else "MODEL_PATH_NO_FILL",
                    ticket_status="|".join(item["status"] for item in batch),
                    filled_qty=filled_qty, remaining_qty=qty[0],
                    vwap=filled_value/filled_qty if filled_qty else np.nan,
                    fill_notional=filled_value, fill_fee=sum(evt["fee"] for evt in events))

    def fixed_returns(self, t, i, buy):
        result = {}
        for h in HORIZONS:
            end = t+h
            basis = slice(t,end+1)
            for label, j in (("stock",i), ("benchmark",self.index0050)):
                economic_tax = .003 if label == "stock" else .001
                valid = end < len(self.dates) and self.valid[basis,j].all() and self.normal_action[basis,j].all()
                mult = self.panel["close"][end,j] / self.panel["open"][t,j] if valid else np.nan
                result[f"{label}_net_{h}"] = mult * (1-FEE-economic_tax)/(1+FEE) - 1
                result[f"{label}_status_{h}"] = ("KNOWN" if valid else "OUT_OF_WINDOW" if end >= len(self.dates)
                                               else "INVALID_BAR" if not self.valid[basis,j].all() else "ACTION_OR_RIGHTS")
            result[f"excess_net_{h}"] = result[f"stock_net_{h}"] - result[f"benchmark_net_{h}"]
            gross_in = buy.get("fill_notional",0) + buy.get("fill_fee",0)
            if result[f"stock_status_{h}"] == "KNOWN" and gross_in > 0 and buy.get("filled_qty",0)>0:
                close_notional = self.panel["close"][end,i] * buy["filled_qty"]
                result[f"isolated_possible_pnl_twd_{h}"] = close_notional*(1-FEE-.003)-gross_in
            else:
                result[f"isolated_possible_pnl_twd_{h}"] = np.nan
        return result


def groups(frame, side):
    return {k:g for k,g in frame[frame.side.eq(side)].groupby(["date","code"],sort=False)}


def analyze(m, arm):
    wallet = DATA/PRIOR.name/arm/"C_011_v2"
    proof = json_file(PRIOR/"EXECUTION_AUDIT.json")["both_variant_identity"][arm]
    m.pin(wallet/"PRICE_RECEIPT.json")
    assert json_file(wallet/"PRICE_RECEIPT.json") == proof
    assert m.pin(wallet/"STABLE_RECEIPT.json") == proof["stable_receipt_sha256"]
    receipt = json_file(wallet/"STABLE_RECEIPT.json")
    assert receipt["result_sha256"] == proof["result_sha256"] == m.pin(wallet/"result.pkl")
    for name in HISTORICAL_FILES:
        assert m.pin(wallet/name) == receipt["files"][name]

    state, targets, daily, holdings, fills, orders, cap = (read(wallet/name) for name in HISTORICAL_FILES)
    for frame in (state,targets,daily,holdings,fills,orders,cap):
        assert frame.date.between(m.dates[0],m.dates[-1]).all() and set(frame.date)<=set(m.dates)
    state, daily = state.set_index("date"), daily.set_index("date")
    assert list(state.index)==list(m.dates[1:]) and list(daily.index)==list(m.dates)
    assert not holdings.duplicated(["date","code"]).any()
    assert not orders.duplicated(["date","ticket_id"]).any()
    assert not fills.duplicated(["date","ticket_id"]).any()
    assert not cap.duplicated(["date","code","side"]).any()
    checked=fills.merge(orders[["date","ticket_id","code","side","status"]],on=["date","ticket_id"],
                        how="left",validate="one_to_one",suffixes=("","_order"))
    assert checked.status_order.isin(["FILLED","PARTIAL"]).all()
    assert checked.code.eq(checked.code_order).all() and checked.side.eq(checked.side_order).all()
    assert orders.status.isin(["FILLED","PARTIAL"]).sum() == len(fills)
    snapshots = {day:b.set_index("code") for day,b in holdings.groupby("date",sort=False)}
    target_groups = {day:b.sort_values("selected_rank") for day,b in targets.groupby("date",sort=False)}
    fill_groups = {day:b for day,b in fills.groupby("date",sort=False)}
    empty_targets, empty_fills = targets.iloc[:0],fills.iloc[:0]
    sell_cap, sell_orders, sell_fills = (groups(frame,"SELL") for frame in (cap,orders,fills))
    sell_fill_calendar = {code: sorted(m.di[when] for when in part.date.unique())
                          for code,part in fills[fills.side.eq("SELL")].groupby("code")}
    buy_fills = groups(fills,"BUY")
    actual_by_spell = {}
    for row in targets.itertuples(index=False):
        key = (row.code,row.first_signal_date)
        dates = actual_by_spell.setdefault(key,{"selected":[],"filled":[]})
        dates["selected"].append(row.date)
        if (row.date,row.code) in buy_fills:
            dates["filled"].append(row.date)

    n = len(m.codes)
    held_qty = np.zeros(n)
    bad, exit_age = np.zeros(n,dtype=int), np.zeros(n,dtype=int)
    exiting = np.zeros(n,dtype=bool)
    first = np.full(n,-1,dtype=int)
    opened, prev_intent, prev_ticket, prev_sell, previous_action = (np.full(n,-1,dtype=int) for _ in range(5))
    action_in_holding, crossing_held, trade_depletion = (np.zeros(n,dtype=bool) for _ in range(3))
    daily_rows, holding_rows, candidates = [], [], []
    prior_clears = {}
    max_units_error = 0.
    origin_counts = {}
    for session, day in enumerate(m.dates[1:],start=1):
        j = session-1
        earlier = m.dates[j]
        before = snapshots.get(earlier)
        pre = state.loc[day]
        account = daily.loc[day]
        indices = [m.ci[c] for c in before.index] if before is not None else []
        marks = np.full(n,np.nan)
        if before is not None:
            marks[indices] = before.mark
            assert np.max(np.abs(held_qty[indices]-before.quantity.to_numpy()),initial=0) < 1.e-6
        held = held_qty > EPS
        occupied = held_qty >= 1.
        slots = int(occupied.sum())
        assert slots == pre.preexisting_slots and pre.expected_slots == 15 and pre.signal_date == earlier
        assert not pre.pressure_cap_active
        nav = float(pre.nav_preopen)
        assert abs(float(np.nansum(held_qty*marks))-pre.holdings_preopen) < 1.e-5
        assert abs(max(0.,account.confirmed_buying_power_preopen-300.)-pre.confirmed_before) < 1.e-5
        assert abs(pre.confirmed_before-pre.confirmed_after) < 1.e-5
        assert abs(account.unreserved_buying_power_preopen
                   - max(0,account.confirmed_buying_power_preopen-account.planned_buy_commitment)) < 1.e-5
        free_cash = max(0.,pre.confirmed_after-account.planned_buy_commitment)
        bad = np.where(held & m.features["below"][j],np.minimum(bad+1,2),0)
        exiting &= held
        exiting |= held & (bad>=2)
        exit_age = np.where(exiting,exit_age+1,0)
        assert exiting.sum() == pre.exiting_held
        admitted = m.features["base"][j] & ~held
        first = np.where(admitted, np.where(first>=0,first,session), -1)
        ranked = m.rank(admitted,j)
        assert pre.ranked_candidates == len(ranked)
        fractional_retained = int((held & ~exiting & ~occupied).sum())
        room = max(0,15-slots-fractional_retained)
        observed_targets = target_groups.get(day,empty_targets)
        expected = ranked[:room]
        assert list(observed_targets.code)==list(m.codes[expected])
        assert list(observed_targets.first_signal_date)==list(m.dates[first[expected]-1])
        assert pre.new_targets==len(expected)

        eligible_clears = {}
        by_origin = {}
        full = slots >= 15
        for i in indices:
            qty = held_qty[i]
            code = m.codes[i]
            key = (day,code)
            category = origin(qty,action_in_holding[i],trade_depletion[i],crossing_held[i])
            mark = marks[i]
            amount = float(qty*mark)
            prior_volume = m.panel["volume"][j,i]
            due_action = not m.normal_action[session,i]
            fresh = np.isfinite(mark) and mark>0 and before.loc[code,"last_observed_date"]==earlier
            if full and occupied[i]:
                by_origin[category] = by_origin.get(category,0)+1
            rule = bool(exit_age[i]>=3 and 1<=qty<100 and m.ordinary[i] and 0<amount/nav<=.0025
                        and fresh and np.isfinite(prior_volume) and prior_volume>0 and key not in sell_cap
                        and key not in sell_orders)
            sell_probe = m.probe("SELL",session,i,mark,np.floor(qty),0.,qty) if rule else {}
            can_clear = sell_probe.get("status") == "MODEL_PATH_PASS" and sell_probe["remaining_qty"] < 1
            proven_manageable = bool(can_clear and category == "PROVEN_TRADING_RESIDUE")
            if can_clear and not action_in_holding[i]:
                eligible_clears[i] = (category, amount, sell_probe["filled_qty"])
            actual_sell = sell_fills.get(key)
            actual_sent = sell_orders.get(key)
            actual_intent = sell_cap.get(key)
            nearest = lambda ordinal: session-ordinal if ordinal>=0 else np.nan
            day_for = lambda ordinal: m.dates[ordinal] if ordinal>=0 else UNKNOWN
            future_sells = sell_fill_calendar.get(code,())
            offset = bisect_left(future_sells,session)
            next_sell = future_sells[offset] if offset<len(future_sells) else -1
            holding_rows.append(dict(
                arm=arm,date=day,asof_prior_close=earlier,code=code,portfolio_full=full,
                quantity=qty,quantity_band=share_band(qty),slot=bool(occupied[i]),mark=mark,value_twd=amount,
                nav_fraction=amount/nav,days_held=nearest(opened[i]),days_exiting=int(exit_age[i]),
                prior_sell_intent_distance=nearest(prev_intent[i]),
                prior_sell_ticket_distance=nearest(prev_ticket[i]),
                prior_sell_fill_distance=nearest(prev_sell[i]),
                latest_past_sell_intent_date=day_for(prev_intent[i]),
                latest_past_sell_ticket_date=day_for(prev_ticket[i]),
                latest_past_sell_fill_date=day_for(prev_sell[i]),
                next_observed_sell_fill_date=day_for(next_sell),
                next_observed_sell_fill_distance=next_sell-session if next_sell>=0 else np.nan,
                today_sell_intent_to_capacity=actual_intent is not None,
                today_sell_capacity_status=actual_intent.iloc[0].status if actual_intent is not None else UNKNOWN,
                today_sell_ticket_statuses="|".join(actual_sent.status) if actual_sent is not None else UNKNOWN,
                today_sell_ticket_count=len(actual_sent) if actual_sent is not None else 0,
                today_actual_sell_fill_qty=actual_sell.quantity.sum() if actual_sell is not None else 0.,
                actual_sell_fee_twd=actual_sell.fee.sum() if actual_sell is not None else 0.,
                past_action_since_open=bool(action_in_holding[i]),
                most_recent_action_in_position=day_for(previous_action[i]),
                previous_action_crossing_origin=bool(crossing_held[i]),
                today_action_factor=m.panel["actions"][session,i],
                today_action_cancels_tickets=due_action,actual_entitlement_or_queue=UNKNOWN,fresh_previous_mark=fresh,
                residue_origin=category,cleanup_preopen_rule=rule,
                cleanup_isolated_status=sell_probe.get("status",UNKNOWN),
                cleanup_isolated_sell_tickets=sell_probe.get("ticket_status",UNKNOWN),
                cleanup_isolated_quantity=sell_probe.get("filled_qty",np.nan),
                cleanup_isolated_limit=sell_probe.get("limit",np.nan),
                cleanup_isolated_below_one=can_clear,cleanup_proven_trade_residue=proven_manageable,
            ))

        top = ranked[0] if full and len(ranked) else None
        if top is not None:
            code = m.codes[top]
            signal = m.dates[first[top]-1]
            assert len(observed_targets)==0
            key = (code,signal)
            later = actual_by_spell.get(key,{"selected":[],"filled":[]})
            selected_days = [a for a in later["selected"] if a>day]
            filled_days = [a for a in later["filled"] if a>day]
            verified_clears = [(i, p) for i,p in prior_clears.items() if occupied[i]]
            verified_clears.sort(key=lambda record:(record[1][1],m.codes[record[0]]))
            clear_could_release = single_release_reaches_candidate(slots,fractional_retained,verified_clears)
            clear_proven = clear_could_release and any(p[0]=="PROVEN_TRADING_RESIDUE" for _,p in verified_clears)
            mark = m.panel["close"][j,top]
            _, quality = m.classify(m.features_source,j,m.index0050)
            quality = quality[top]
            if not m.valid[j,top]:
                buy = dict(status="UNKNOWN_PREVIOUS_BAR")
            elif quality == "WEAK":
                buy = dict(status="ORIGINAL_QUALITY_VETO")
            else:
                q = (nav/15)/(mark*m.buy_band if m.cfg.get("quantity_reference")=="limit" else mark)
                buy = m.probe("BUY",session,top,mark,q,free_cash,0.)
            opportunity = dict(
                arm=arm,code=code,first_signal_date=signal,first_eligible_date=m.dates[first[top]],
                date=day,original_excluded_rank=1,market=int(pre.market),remaining_fractional_first=fractional_retained,
                slot_fill_state=slots,free_confirmed_twd=free_cash,
                prior_close=mark,original_limit_expected=m.round(mark*m.buy_band,"BUY",code),
                quality=quality,possible_lower_bound=bool(clear_could_release and buy["status"]=="MODEL_PATH_PASS"),
                possible_with_proven_trade_residue=bool(clear_proven and buy["status"]=="MODEL_PATH_PASS"),
                cleared_trade_residue_exists=bool(clear_proven),
                prior_session=m.dates[j],previous_isolated_clear_still_held_count=len(verified_clears),
                sole_freed_slot_could_reach_candidate=clear_could_release,
                clearing_codes="|".join(m.codes[i] for i,_ in verified_clears) or UNKNOWN,
                later_actual_selected_date=min(selected_days,default=UNKNOWN),
                later_actual_fill_date=min(filled_days,default=UNKNOWN),
                proven_actual_displacement=UNKNOWN,
                **{f"buy_{k}":v for k,v in buy.items()},
                **m.fixed_returns(session,top,buy),
            )
            candidates.append(opportunity)
        else:
            opportunity = {}

        for i in indices:
            sec = (day,m.codes[i])
            if sec in sell_cap:
                prev_intent[i] = session
            if sec in sell_orders:
                prev_ticket[i] = session
            if sec in sell_fills:
                prev_sell[i] = session
        after = snapshots.get(day)
        official = np.zeros(n)
        if after is not None:
            official[[m.ci[code] for code in after.index]] = after.quantity
        post_action = held_qty * m.panel["actions"][session]
        tick_buys, tick_sells = np.zeros(n),np.zeros(n)
        for f in fill_groups.get(day,empty_fills).itertuples(index=False):
            target = tick_buys if f.side=="BUY" else tick_sells
            target[m.ci[f.code]] += f.quantity
        assert not ((tick_buys>0) & (tick_sells>0)).any()
        max_units_error=max(max_units_error,float(np.max(np.abs(official-(post_action+tick_buys-tick_sells)))))
        assert max_units_error<1.e-6
        action_now = held & ~m.normal_action[session]
        crossing_today = (held_qty<1.) & (post_action>=1.) & action_now & (official>=1.)
        was_small_after_trade = (post_action>=100) & (official<100) & (official>=1) & (tick_sells>0)
        opened = np.where((~held) & (official>EPS),session,np.where(official>EPS,opened,-1))
        action_in_holding = (action_in_holding|action_now) & (official>EPS)
        previous_action = np.where(action_now,session,np.where(official>EPS,previous_action,-1))
        crossing_held = (crossing_held|crossing_today) & (official>=1.) & (tick_buys==0)
        trade_depletion = (trade_depletion|was_small_after_trade) & (official>=1.) & (official<100) & (tick_buys==0)
        prev_intent = np.where(official>EPS,prev_intent,-1)
        prev_ticket = np.where(official>EPS,prev_ticket,-1)
        prev_sell = np.where(official>EPS,prev_sell,-1)
        for name,count in by_origin.items():
            origin_counts[name]=origin_counts.get(name,0)+count
        stock_days = sorted(eligible_clears)
        daily_rows.append(dict(
            arm=arm,date=day,prior_close_session=earlier,occupied_slots=slots,full_slots=full,
            count_prior_below_one=int((held & ~occupied).sum()),
            count_prior_1_to_99=int((occupied & (held_qty<100)).sum()),
            retained_fractional_first=fractional_retained,
            full_day_proven_trade_slots=by_origin.get("PROVEN_TRADING_RESIDUE",0),
            full_day_action_crossing_slots=by_origin.get("ACTION_CROSSING_SLOT",0),
            prior_close_nav_twd=nav, confirmed_buying_power_preopen=pre.confirmed_before,
            account_confirmed_buying_power_preopen=account.confirmed_buying_power_preopen,
            unreserved_buying_power_preopen=account.unreserved_buying_power_preopen,
            unused_after_native_cash_buffer_twd=free_cash,
            prior_holdings_value_twd=pre.holdings_preopen,actual_close_exposure=account.exposure,
            admitted_flat_candidates=len(ranked),original_selection_days=len(expected),
            today_isolated_clearable_no_past_action=len(stock_days),
            today_isolated_clearable_codes="|".join(m.codes[i] for i in stock_days) or UNKNOWN,
            today_model_action_cross_up=int(crossing_today.sum()),
            top_excluded_code=opportunity.get("code",UNKNOWN),
            top_excluded_buy_probe=opportunity.get("buy_status",UNKNOWN),
            top_excluded_could_follow_clear=opportunity.get("possible_lower_bound",False),
        ))
        held_qty = official
        prior_clears = eligible_clears

    dd, rr, cc = (pd.DataFrame(a) for a in (daily_rows,holding_rows,candidates))
    later = dd.date.ge("2022-01-01")
    assert int(dd.loc[later,"full_slots"].sum())==ARMS[arm]
    return dd,rr,cc,dict(max_position_unit_error=max_units_error,
                         full_2022_2025=int(dd.loc[later,"full_slots"].sum()),
                         source_result_sha256=receipt["result_sha256"],
                         full_window_origin_counts=origin_counts)


def distinct_opportunities(rows):
    rows = rows.sort_values(["date","arm","code"])
    first = rows.drop_duplicates(KEYS,keep="first")
    next_session = rows[rows.sole_freed_slot_could_reach_candidate].drop_duplicates(KEYS,keep="first")
    next_session = next_session.rename(columns={k:f"next_session_{k}" for k in next_session.columns if k not in KEYS})
    any_pass = rows[rows.possible_lower_bound].groupby(KEYS,sort=False).date.min()
    proven = rows[rows.possible_with_proven_trade_residue].groupby(KEYS,sort=False).date.min()
    detail = first.merge(next_session,on=KEYS,how="left",validate="one_to_one")
    detail = detail.join(any_pass.rename("first_any_next_session_pass_date"),on=KEYS)
    return detail.join(proven.rename("first_proven_trade_next_session_pass_date"),on=KEYS)


def summaries(daily, holding, candidates):
    out=[]
    periods=[("2017-2025",2017,2025),("2017-2021",2017,2021),("2022-2025",2022,2025)]
    periods.extend((str(y),y,y) for y in range(2017,2026))
    for arm in ARMS:
        for label, lo, hi in periods:
            def segment(f):
                return f[f.arm.eq(arm) & f.date.str[:4].astype(int).between(lo,hi)]
            d, h, c=(segment(a) for a in (daily,holding,candidates))
            full = h[h.portfolio_full & h.slot]
            sm = full[full.quantity.lt(100)]
            next_days=c[c.sole_freed_slot_could_reach_candidate]
            narrow=next_days.drop_duplicates(KEYS,keep="first")
            wide=c.drop_duplicates(KEYS,keep="first")
            success=narrow[narrow.possible_lower_bound]
            any_success=next_days[next_days.possible_lower_bound].drop_duplicates(KEYS,keep="first")
            actual_supported=next_days[next_days.possible_with_proven_trade_residue].drop_duplicates(KEYS,keep="first")
            row=dict(arm=arm,period=label,full_preopen_sessions=int(d.full_slots.sum()),
                     exact_15_preopen_sessions=int(d.occupied_slots.eq(15).sum()),
                     over_15_preopen_sessions=int(d.occupied_slots.gt(15).sum()),
                     mean_unused_cash_full_twd=d.loc[d.full_slots,"unreserved_buying_power_preopen"].mean(),
                     small_full_slot_days=len(sm), full_days_with_small_slots=sm.date.nunique(),
                     mean_small_slot_mark_twd=sm.value_twd.mean(),
                     full_day_sum_of_small_slot_marks_twd=sm.value_twd.sum(),
                     proven_trading_full_slot_days=int(full.residue_origin.eq("PROVEN_TRADING_RESIDUE").sum()),
                     action_crossing_full_slot_days=int(full.residue_origin.eq("ACTION_CROSSING_SLOT").sum()),
                     mixed_action_and_sell_full_slot_days=int(full.residue_origin.eq("SMALL_MIXED_ACTION_AND_SELL").sum()),
                     unknown_small_full_slot_days=int(full.residue_origin.isin(["SMALL_WITH_ACTION_HISTORY","SMALL_UNRESOLVED"]).sum()),
                     cleanup_preopen_rule_days=int(h.cleanup_preopen_rule.sum()),
                     cleanup_preopen_rule_full_slot_days=int(full.cleanup_preopen_rule.sum()),
                     cleanup_isolated_subone_days=int(h.cleanup_isolated_below_one.sum()),
                     cleanup_isolated_subone_full_slot_days=int(full.cleanup_isolated_below_one.sum()),
                     cleanup_proven_trade_full_slot_days=int(full.cleanup_proven_trade_residue.sum()),
                     top_candidate_full_day_rows=len(c), deduplicated_top_candidate_spells=len(wide),
                     broad_first_anchor_buy_path_pass=int(wide.buy_status.eq("MODEL_PATH_PASS").sum()),
                     broad_first_anchor_buy_unknown=int(wide.buy_status.isin(["UNKNOWN_PREVIOUS_BAR","UNKNOWN_PRIOR_VOLUME","INVALID_BAR","STALE_ACTION"]).sum()),
                     sessions_with_next_session_rank_path_gap=len(next_days),
                     deduplicated_next_session_spells=len(narrow),next_session_first_anchor_buy_path_pass=len(success),
                     next_session_any_later_anchor_buy_path_pass=len(any_success),next_session_proven_trade_buy_path_pass=len(actual_supported),
                     top_candidate_later_actual_first_fills=int(wide.later_actual_fill_date.ne(UNKNOWN).sum()),
                     confirmed_real_missed_execution=UNKNOWN)
            for name, cohort in (("wide",wide),("narrow",narrow),("isolated",success),("proven",actual_supported)):
                for horizon in HORIZONS:
                    r=cohort[f"stock_net_{horizon}"]
                    q=cohort[f"excess_net_{horizon}"]
                    p=cohort[f"isolated_possible_pnl_twd_{horizon}"]
                    row.update({
                        f"{name}_known_h{horizon}":int(r.notna().sum()),
                        f"{name}_unknown_h{horizon}":int(r.isna().sum()),
                        f"{name}_positive_h{horizon}":int(r.gt(0).sum()),
                        f"{name}_negative_h{horizon}":int(r.lt(0).sum()),
                        f"{name}_mean_h{horizon}":r.mean(), f"{name}_median_h{horizon}":r.median(),
                        f"{name}_p05_h{horizon}":r.quantile(.05), f"{name}_mean_excess_h{horizon}":q.mean(),
                        f"{name}_positive_proxy_twd_h{horizon}":p[p>0].sum() if p.notna().any() else np.nan,
                        f"{name}_avoided_negative_proxy_twd_h{horizon}":-p[p<0].sum() if p.notna().any() else np.nan,
                    })
            out.append(row)
    return pd.DataFrame(out)


def main():
    m = Model()
    variants = [analyze(m,arm) for arm in ARMS]
    daily, holdings, candidates = (pd.concat([a[i] for a in variants],ignore_index=True) for i in range(3))
    opportunities = distinct_opportunities(candidates)
    summary = summaries(daily,holdings,candidates)
    assert not opportunities.duplicated(KEYS).any()
    assert (candidates.possible_with_proven_trade_residue <= candidates.possible_lower_bound).all()
    assert holdings.loc[holdings.cleanup_proven_trade_residue,"residue_origin"].eq("PROVEN_TRADING_RESIDUE").all()
    assert holdings.loc[holdings.cleanup_isolated_below_one,"cleanup_preopen_rule"].all()
    assert not holdings.loc[holdings.quantity.lt(1),"cleanup_isolated_below_one"].any()
    files = {"SLOT_DAILY.csv.gz":daily,"SLOT_RESIDUES.csv.gz":holdings,
             "SLOT_OPPORTUNITIES.csv.gz":opportunities,"SLOT_SUMMARY.csv":summary}
    for name, frame in files.items():
        compression = {"method":"gzip","mtime":0} if name.endswith(".gz") else None
        with (OUT/name).open("wb") as stream:
            frame.to_csv(stream,index=False,compression=compression,lineterminator="\n",na_rep=UNKNOWN)
    audit = dict(
        status="PASS_FROZEN_011_SLOT_ATTRIBUTION_NO_ACCOUNT_REPLAY",holdout_2026="SEALED",
        source_sha256=m.sources,output_sha256={name:digest(OUT/name) for name in files},
        accounts={arm:a[3] for arm,a in zip(ARMS,variants)},
        definitions=dict(
            slots="Use previous closing shares before today's synthetic action or execution. Reconstruct original candidate ranking, first eligibility, active exit age and NAV against both saved source ledgers.",
            provenance="Proven trade depletion is a saved sell fill that takes at least 100 shares down to the 1 to under 100 range, followed by no new buy nor any synthetic action in that open holding. A crossing is a synthetic action taking a previous subshare above one without a same-day buy. This certifies model inventory timing only. Mixed and unresolved positions stay separate.",
            cleanup="Three active exit sessions, ordinary stock, 1 to under 100 shares, 0.25 percent NAV or less, fresh prior mark and positive prior volume, and no original sell intent. The isolated corrected 011 fill must take position units below one. The conservative next-session envelope excludes holdings with synthetic action history.",
            buy_scope="Take the top excluded ordinary C candidate from proven original ranks on each full day. A single freed slot can reach that candidate only with exactly 15 previously occupied slots and no retained fractional position entitled to use the freed slot first. Use the common original limit for both ledgers. Reserve the source planner's NT$300 cash buffer and original booked reservations against actual confirmed buying power. Retain the native quality veto and both 011 limits without same-day credit.",
            opportunity="Deduplicate arm, code and first eligibility signal. Keep first full-day anchor and first potential next-session anchor. Later feasible days stay separately timestamped. Each period summary takes the first anchors within that period. Never infer actual market execution.",
            returns="For each candidate and simultaneous 0050, start at the execution-day opening price and take ordinal T+5/10/20 closes, with proportional commission and sales tax. Exclude invalid, truncated or rights-affected windows. Isolated TWD diagnostic uses potential buy quote and fees, ending close and proportional hypothetical selling costs. Never add diagnostics to account P&L.",
            caveats="The isolated model retains 011 crossing times, adverse rounding, funding and capacity. A full batch can add event times from other stocks. Real execution, legal ownership rights and counterfactual causal displacement stay UNKNOWN.",
        ),
    )
    (OUT/"SLOT_AUDIT.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(summary.loc[summary.period.eq("2022-2025"),[
        "arm","full_preopen_sessions","small_full_slot_days","proven_trading_full_slot_days",
        "action_crossing_full_slot_days","cleanup_preopen_rule_full_slot_days",
        "cleanup_isolated_subone_full_slot_days","deduplicated_top_candidate_spells",
        "next_session_first_anchor_buy_path_pass","next_session_proven_trade_buy_path_pass",
    ]].to_string(index=False))


if __name__ == "__main__":
    main()
