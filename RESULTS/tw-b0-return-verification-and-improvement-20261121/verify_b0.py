"""Rebuild 2017–2025 account records from saved orders, fills, and historical prices."""
from bisect import bisect_right
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
START_CASH = 1_000_000.
LEGACY = "193_original"
LEGACY_PATH = "RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13"
FAIR = ("000", "001", "011", "111")
IDENTITIES = "RESULTS/tw-193-longrun-robustness-alpha-20261117/account_identities.json"
COVERAGE = "RESULTS/tw-193-oddlot-market-fill-integration-20261115/intent_market_coverage.csv.gz"
PANEL = "DATA/local/c1-data-integrity-repair-20261021/panel.npz"
CALENDAR = "DATA/calendars/historical.json"
SOURCE_PINS = {
    IDENTITIES: "06ad9cdd0d715570aff61f7bdce85ded37991d8c4177b94deb506b2ab85a15f8",
    PANEL: "81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08",
    "DATA/local/c1-data-integrity-repair-20261021/targets.npz":
        "9fd9ed282f52721c0fa1fb7e7d030147824b0ffb5b78642aa0a02abdb02dbd95",
    CALENDAR: "5cd197edaeaaa230af356a2cd93a5ba1f561cbcec90bfbc23dba83286e9ecb9f",
    f"{LEGACY_PATH}/COMPLETE.json":
        "e7b8214bdb295396993dcd6640105ae27ff647a8a3d5f2e391a0cce7e2023cab",
    "RESULTS/c1-target-research-20261026/HISTORICAL_RESULT_original_A_strong_recycle.json":
        "80ed0154a3e9e0f7bf1b997c524821aef05ca2915fa6c5b8d2c3418e0a84c3ad",
    COVERAGE: "df20c2c7689ee4799e5c79a1733517ddf65c4c217e29f46e4ee6e298086fabd7",
}
SEGMENTS = [("full", "2017", "2025"), ("2017-21", "2017", "2021"),
            ("2022-25", "2022", "2025"), ("2022-23", "2022", "2023"),
            ("2024-25", "2024", "2025")]


def sha(path, expected=None):
    with path.open("rb") as file:
        actual = hashlib.file_digest(file, "sha256").hexdigest()
    if expected is not None:
        assert actual == expected, (path, actual, expected)
    return actual


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def table(path):
    return pd.read_csv(path, dtype={"code": str, "date": str}, float_precision="round_trip")


def close(saved, rebuilt, tol=.0001):
    a, b = np.asarray(saved, dtype=float), np.asarray(rebuilt, dtype=float)
    np.testing.assert_allclose(a, b, atol=tol, rtol=0, equal_nan=True)
    valid = np.isfinite(a) & np.isfinite(b)
    return float(np.max(np.abs(a[valid] - b[valid]))) if np.any(valid) else 0.


def load_inputs():
    for name, expected in SOURCE_PINS.items():
        sha(ROOT / name, expected)
    with np.load(ROOT / PANEL, allow_pickle=False) as source:
        dates = source["dates"].astype(str)
        assert len(dates) == 2194 and dates[0] == "2017-01-03" and dates[-1] == "2025-12-31"
        assert np.all(dates[1:] > dates[:-1])
        fields = ("open", "high", "low", "close", "volume", "actions", "codes")
        panel = {name: source[name] for name in fields}
    calendar = read_json(ROOT / CALENDAR)["dates"]
    assert calendar == sorted(set(calendar)) and set(dates) <= set(calendar)
    return dates, panel, {day: calendar[bisect_right(calendar, day) + 1] for day in dates}


def audit_tickets(key, path, dates, panel, dues, orders, fills):
    profile = key.rsplit("_", 1)[-1]
    date_i, code_i = pd.Index(dates), pd.Index(panel["codes"].astype(str))
    prior = dict(zip(dates[1:], dates[:-1]))
    for rows in (orders, fills):
        assert rows.date.isin(dates).all()
        assert rows.code.eq(code_i[rows["index"].to_numpy()]).all()
        assert rows.signal_date.eq(rows.date.map(prior)).all()
        assert rows.settlement_date.eq(rows.date.map(dues)).all()
        assert (rows.quantity > 0).all() and rows.side.isin(["BUY", "SELL"]).all()
        close(rows.qty, rows.quantity, 1e-10)
        assert rows.preopen_funded.all() and not rows.duplicated(["date", "ticket_id"]).any()
        board = rows.venue.eq("BOARD")
        odd = np.where(rows.date < "2020-10-26", "ODD_AFTERHOURS", "ODD_INTRADAY")
        assert np.where(board, rows.quantity.mod(1000).eq(0),
                        rows.quantity.lt(1000) & rows.quantity.mod(1).eq(0)).all()
        assert np.where(board, True, rows.venue.eq(odd)).all()
    assert fills.groupby("date", sort=False).event_time.diff().dropna().ge(-1e-9).all()
    assert fills.activation_time.eq(0).all()
    assert fills.loc[fills.venue.eq("ODD_AFTERHOURS"), "event_time"].eq(4).all()
    assert fills.loc[fills.venue.eq("ODD_INTRADAY"), "event_time"].between(1./9.-1e-10, 3.).all()
    assert fills.loc[fills.venue.eq("BOARD"), "event_time"].between(0., 3.).all()
    keys = ["date", "ticket_id"]
    fields = ["code", "side", "venue", "quantity", "limit_price", "signal_date", "settlement_date"]
    executed = orders[orders.status.isin(["FILLED", "PARTIAL"])].set_index(keys)
    pd.testing.assert_frame_equal(executed[fields].sort_index(),
        fills.set_index(keys)[fields].sort_index(), check_dtype=False)
    orders["requested"] = (orders.submitted_quantity.fillna(orders.quantity)
                           if "submitted_quantity" in orders else orders.quantity)
    assert orders.quantity.lt(orders.requested).eq(orders.status.eq("PARTIAL")).all()
    gross = fills.price * fills.quantity
    rate = .0035 if key == LEGACY else .001425
    board = fills.venue.eq("BOARD")
    minimum = np.where(board, 20., 1.)
    commission = gross*rate if key == LEGACY else np.maximum(gross*rate, minimum)
    tax = np.where(fills.side.eq("SELL"), gross*np.where(fills.code.eq("0050"), .001, .003), 0.)
    if key == LEGACY:
        tax = np.zeros(len(fills))
        assert orders.groupby("date").size().max() <= 15
    fees_error = close(fills.fee, commission+tax)
    close(fills.notional, gross)
    planned = orders.requested*orders.limit_price
    close(orders.reserved_cash, np.where(orders.side.eq("BUY"), planned*(1+rate), 0.))
    i, j = date_i.get_indexer(fills.date), code_i.get_indexer(fills.code)
    upper = np.minimum(panel["high"][i, j], fills.upper_limit)
    lower = np.maximum(panel["low"][i, j], fills.lower_limit)
    assert ((fills.price >= lower-1e-7) & (fills.price <= upper+1e-7)).all()
    assert np.where(fills.side.eq("BUY"), fills.price <= fills.limit_price+1e-7,
                    fills.price >= fills.limit_price-1e-7).all()
    assert np.isclose(panel["actions"][i, j], 1., atol=0, rtol=1e-12).all()
    # Reprice each saved event on the declared OHLC path, then apply adverse slippage
    # and adverse tick rounding in that order. This does not generate new fills.
    points = np.stack([panel[field][i, j] for field in ("open", "high", "low", "close")], axis=1)
    times = np.minimum(fills.event_time.to_numpy(), 3.)
    left = np.minimum(times.astype(int), 2)
    sequence = np.arange(len(fills))
    base_price = points[sequence, left] + (times-left)*(points[sequence, left+1]-points[sequence, left])
    buy = fills.side.eq("BUY").to_numpy()
    slip = .001 if profile in ("001", "011", "111") else 0.
    slipped = base_price*(1+np.where(buy, slip, -slip))
    increment = np.select([slipped < 10, slipped < 50, slipped < 100, slipped < 500, slipped < 1000],
                          [.01, .05, .1, .5, 1.], default=5.)
    increment = np.where(fills.code.eq("0050"), np.where(slipped < 50, .01, .05), increment)
    units = slipped/increment
    units = np.where(np.abs(slipped-np.rint(units)*increment) <= 1e-9, np.rint(units), units)
    priced = np.where(buy, np.ceil(units), np.floor(units))*increment
    price_error = close(fills.price, priced, 1e-7)
    source = np.where(fills.venue.eq("ODD_AFTERHOURS"), "ODD_CLOSE_PROXY",
                      np.where(fills.event_time.eq(0), "OPEN_AUCTION", "DECLARED_PATH_PROXY"))
    assert fills.price_source.eq(source).all()

    capacity = None
    if profile in ("011", "111"):
        volume = panel["volume"]
        daily_qty = fills.groupby(["date", "code"]).quantity.sum()
        i = date_i.get_indexer(daily_qty.index.get_level_values("date"))
        j = code_i.get_indexer(daily_qty.index.get_level_values("code"))
        assert (daily_qty <= np.floor(volume[i, j]*.05)+1e-8).all()
        capacity = table(path / "preopen_capacity.csv.gz")
        i, j = date_i.get_indexer(capacity.date), code_i.get_indexer(capacity.code)
        raw_close = panel["close"]
        valid = np.isfinite(volume) & (volume > 0) & np.isfinite(raw_close) & (raw_close > 0)
        averages = np.full(len(capacity), np.nan)
        for pos, (t, k) in enumerate(zip(i, j)):
            window = slice(max(0, t-20), t)
            sample = volume[window, k][valid[window, k]]
            if t and valid[t-1, k] and len(sample) >= 15:
                averages[pos] = sample.mean()
        np.testing.assert_allclose(capacity.prior20_avg_volume, averages, atol=1e-7, rtol=1e-13)
        close(capacity.preopen_limit, np.floor(averages*.05), 1e-8)
        volume_sent = capacity.groupby(["date", "code"]).preopen_submitted.sum()
        cap = capacity.groupby(["date", "code"]).preopen_limit.first().fillna(0)
        assert (volume_sent <= cap+1e-8).all()
        sent = capacity.groupby(["date", "code", "side"]).preopen_submitted.sum()
        requested = orders.groupby(["date", "code", "side"]).requested.sum()
        assert (requested <= sent.reindex(requested.index, fill_value=0)+1e-8).all()
    if profile == "111":
        assert board.all()
    return dict(commission_twd=float(np.sum(commission)), sale_tax_twd=float(np.sum(tax)),
                max_abs_fee_error=fees_error, max_abs_event_price_error=price_error), capacity


def projection(bank, pending, due):
    balances = [bank]
    eligible = []
    for day in sorted(set(pending) | {due}):
        claim, bill = pending.get(day, (0., 0.))
        balances.append(balances[-1]+claim-bill)
        if day >= due:
            eligible.append(balances[-1])
    return max(0., min(eligible)), min(balances)


def rebuild(key, path, dates, panel, dues, orders, fills, holdings):
    outstanding = defaultdict(lambda: [0., 0.])
    bank = START_CASH
    prior_nav = START_CASH
    codes = panel["codes"].astype(str)
    qty = np.zeros(len(codes))
    marks = np.full(len(codes), np.nan)
    prior_values = qty.copy()
    last_seen = np.full(len(codes), "", dtype="<U10")
    daily_pnl = np.zeros((len(dates), len(codes)))
    order_days = {d: list(g.itertuples(index=False)) for d, g in orders.groupby("date", sort=False)}
    fill_days = {d: list(g.itertuples(index=False)) for d, g in fills.groupby("date", sort=False)}
    hold_days = {d: g.set_index("code") for d, g in holdings.groupby("date", sort=False)}
    preopen = path / "preopen_state.csv.gz"
    preopen_days = {}
    if preopen.exists():
        history = table(preopen)
        assert not history.duplicated(["date", "code"]).any()
        history["index"] = pd.Index(codes).get_indexer(history.code)
        assert history["index"].ge(0).all() and history.date.isin(dates).all()
        preopen_days = dict(tuple(history.groupby("date", sort=False)))
    result, settlements, episodes, active = [], [], [], {}
    rights, exceptions = [], []
    qty_error, mark_error = 0., 0.

    def settle(day, observed):
        nonlocal bank
        for due in sorted(d for d in outstanding if d <= day):
            claim, bill = outstanding.pop(due)
            before = bank
            bank += claim-bill
            assert bank >= -1e-5, (key, day, bank)
            bank = max(0., bank)
            settlements.append(dict(date=due, observed_on=observed, bank_before=before,
                bank_after=bank, receivable=claim, payable=bill, net_cash_flow=claim-bill))

    for t, day in enumerate(dates):
        yesterday = str(np.datetime64(day)-np.timedelta64(1, "D"))
        settle(yesterday, yesterday)
        claim, bill = np.sum(list(outstanding.values()) or [(0., 0.)], axis=0)
        due = dues[day]
        available, _ = projection(bank, outstanding, due)
        tickets = order_days.get(day, [])
        if day in preopen_days:
            snapshot = preopen_days[day]
            indices = snapshot["index"].to_numpy()
            close(snapshot.prior_units, qty[indices], 1e-6)
            close(snapshot.prior_mark, marks[indices], 1e-7)
        reservations = sum(x.reserved_cash for x in tickets)
        assert reservations <= available+1e-5
        row = dict(bank_cash_preopen=bank, receivables_preopen=claim, payables_preopen=bill,
                   prior_net_cash=bank+claim-bill, confirmed_buying_power_preopen=available,
                   planned_buy_commitment=reservations,
                   unreserved_buying_power_preopen=max(0., available-reservations))
        occupied = set(np.flatnonzero(qty >= 1.))
        row["occupied_preopen_ge1"] = len(occupied)
        row["occupied_preopen_subboard_ge1"] = int(np.count_nonzero((qty >= 1)&(qty < 1000)))
        if key.startswith("B0_"):
            for ticket in tickets:
                if ticket.side == "BUY" and ticket.index not in occupied:
                    assert len(occupied) < 15, (key, day, ticket.code, len(occupied))
                    occupied.add(ticket.index)
        factors = panel["actions"][t]
        for j in np.flatnonzero((qty > 1e-8) & ~np.isclose(factors, 1., atol=0, rtol=1e-12)):
            rights.append(dict(date=str(day), code=codes[j], prior_value=prior_values[j],
                               prior_nav_share=prior_values[j]/prior_nav, factor=factors[j]))
        qty *= factors
        marks /= factors
        after_actions = int(np.count_nonzero(qty >= 1))
        peak = after_actions
        flow = np.zeros(len(codes))
        fees = gross = 0.
        day_fills = fill_days.get(day, [])
        for f in day_fills:
            j = f.index
            fees += f.fee
            gross += f.notional
            if f.side == "BUY":
                debit = f.notional+f.fee
                requirement = f.quantity*f.limit_price
                required_fee = (requirement*.0035 if key == LEGACY else
                                max(20. if f.venue == "BOARD" else 1., requirement*.001425))
                power, _ = projection(bank, outstanding, due)
                assert requirement+required_fee <= power+1e-5
                assert debit <= power+1e-5
                outstanding[due][1] += debit
                flow[j] -= debit
                qty[j] += f.quantity
                if j not in active:
                    active[j] = dict(code=f.code, entry=day, exit="", buy_cost=0., sell_net=0., open_value=0.)
                    episodes.append(active[j])
                active[j]["buy_cost"] += debit
            else:
                assert j in active and f.quantity <= qty[j]+1e-6
                proceeds = f.notional-f.fee
                outstanding[due][0] += proceeds
                flow[j] += proceeds
                active[j]["sell_net"] += proceeds
                qty[j] -= f.quantity
                if qty[j] <= 1e-10:
                    active.pop(j)["exit"] = day
            peak = max(peak, int(np.count_nonzero(qty >= 1)))
        settle(day, day)
        prices = panel["close"][t]
        observed = np.isfinite(prices) & (prices > 0)
        marks[observed] = prices[observed]
        last_seen[observed] = day
        held = qty > 1e-8
        values = qty*np.nan_to_num(marks, nan=0.)
        if held.any():
            saved = hold_days[day].reindex(codes[held])
            assert len(saved) == len(hold_days[day]) and saved.quantity.notna().all()
            qty_error = max(qty_error, close(saved.quantity, qty[held], 1e-6))
            mark_error = max(mark_error, close(saved.mark, marks[held], 1e-7))
            close(saved.value, values[held])
            assert np.array_equal(saved.stale_mark, ~observed[held])
            assert np.array_equal(saved.last_observed_date, last_seen[held])
        else:
            assert day not in hold_days
        daily_pnl[t] = values-prior_values+flow
        claim, bill = np.sum(list(outstanding.values()) or [(0., 0.)], axis=0)
        cash = bank+claim-bill
        nav = cash+values.sum()
        at_close, minimum = projection(bank, outstanding, due)
        assert minimum >= -1e-5 and cash >= -1e-5
        row.update(nav=nav, cash=cash, bank_cash=bank, receivables=claim, payables=bill,
                   pending_net=claim-bill, available_commitment=at_close,
                   strict_settled_available=max(0., bank-bill), minimum_projected_balance=minimum,
                   fill_count=len(day_fills), order_count=len(tickets), fees=fees,
                   turnover=gross/prior_nav, holding_count=int(held.sum()), exposure=values.sum()/nav)
        result.append(row)
        if key.startswith("B0_") and peak > 15:
            exceptions.append(dict(date=str(day), after_actions=after_actions, peak=peak,
                                   close=int(np.count_nonzero(qty >= 1))))
        prior_values, prior_nav = values, nav

    actual = pd.DataFrame(settlements)
    saved = table(path / "settlements.csv")
    for field in saved:
        if field in ("date", "observed_on"):
            assert saved[field].tolist() == actual[field].tolist()
        else:
            close(saved[field], actual[field])
    saved_pending = read_json(path / "pending_obligations.json")
    assert set(outstanding) == set(saved_pending)
    for day, (claim, bill) in outstanding.items():
        close([saved_pending[day]["receivable"], saved_pending[day]["payable"]], [claim, bill])
    data = pd.DataFrame(result, index=pd.Index(dates, name="date"))
    saved = table(path / "daily_account.csv")
    assert np.array_equal(saved.date, dates)
    errors = {name: close(saved[name], data[name]) for name in data if name in saved}
    errors.update(quantity=qty_error, mark=mark_error)
    flow = np.where(fills.side.eq("BUY"), -fills.notional, fills.notional)-fills.fee
    cumulative = pd.Series(flow.to_numpy(), index=fills.date).groupby(level=0).sum().reindex(dates, fill_value=0).cumsum()
    errors["cash_from_trade_flows"] = close(data.cash, START_CASH+cumulative)
    for j, episode in active.items():
        episode["open_value"] = float(prior_values[j])
    episodes = pd.DataFrame(episodes)
    episodes["pnl"] = episodes.sell_net+episodes.open_value-episodes.buy_cost
    episodes["return"] = episodes.pnl/episodes.buy_cost
    pnl = pd.DataFrame(daily_pnl, index=data.index, columns=codes)
    errors["nav_from_symbol_pnl"] = close(data.nav, START_CASH+pnl.sum(axis=1).cumsum())
    code_pnl = episodes.groupby("code").pnl.sum().reindex(codes, fill_value=0.)
    errors["code_pnl_from_episodes"] = close(code_pnl, pnl.sum())
    saved_pnl = table(path / "stock_attribution.csv").set_index("code").net_pnl
    errors["code_pnl_vs_archive"] = close(saved_pnl.reindex(codes, fill_value=0.), pnl.sum())
    return data, errors, episodes, pnl, rights, exceptions


def summarize_periods(key, data, episodes):
    output = []
    periods = SEGMENTS + [(str(y), str(y), str(y)) for y in range(2017, 2026)]
    for label, start, end in periods:
        selected = data.loc[start:end+"-12-31"]
        first = data.index.get_loc(selected.index[0])
        anchor = float(data.nav.iloc[first-1]) if first else START_CASH
        anchor_date = data.index[first-1] if first else data.index[0]
        elapsed = (pd.Timestamp(selected.index[-1])-pd.Timestamp(anchor_date)).days
        nav = pd.concat([pd.Series([anchor], index=[anchor_date]), selected.nav])
        dd = nav/nav.cummax()-1.
        trough = int(dd.to_numpy().argmin())
        peak = int(nav.iloc[:trough+1].to_numpy().argmax())
        recoveries = nav.iloc[trough+1:]
        recoveries = recoveries[recoveries >= nav.iloc[peak]]
        closed = episodes[episodes.exit.between(selected.index[0], selected.index[-1])]
        wins = int(closed.pnl.gt(0).sum())
        active = (episodes.entry <= selected.index[-1]) & ((episodes.exit == "") | (episodes.exit > selected.index[-1]))
        multiple = float(nav.iloc[-1]/anchor)
        output.append(dict(account=key, period=label, sessions=len(selected), elapsed_days=elapsed,
            start=selected.index[0], end=selected.index[-1], starting_nav=anchor, end_nav=float(nav.iloc[-1]),
            multiple=multiple, total_return=multiple-1, cagr=multiple**(365.25/elapsed)-1,
            mdd=float(dd.iloc[trough]), peak_date=nav.index[peak], trough_date=nav.index[trough],
            recovery_date=str(recoveries.index[0]) if not recoveries.empty else "UNRECOVERED",
            closed=len(closed), wins=wins, open_at_end=int(active.sum()), win_rate=wins/len(closed) if len(closed) else None,
            closed_gain_ge_20pct=int(closed["return"].ge(.2).sum()), fees_twd=float(selected.fees.sum()),
            mean_cash=float((selected.cash/selected.nav).mean()),
            mean_unreserved_power_twd=float(selected.unreserved_buying_power_preopen.mean())))
    return output


def execution_rows(key, path, data, orders, fills, capacity, dates, panel):
    output = []
    date_i = pd.Index(dates)
    by_code = pd.Index(panel["codes"].astype(str))
    blocked = table(path / "blocked_slots.csv.gz") if (path / "blocked_slots.csv.gz").exists() else None
    for label, start, end in SEGMENTS:
        scope = data.loc[start:end+"-12-31"]
        tickets = orders[orders.date.isin(scope.index)]
        executed = fills[fills.date.isin(scope.index)]
        for (side, venue, status), group in tickets.groupby(["side", "venue", "status"]):
            output.append(dict(account=key, period=label, measure="order_rows", side=side, venue=venue,
                status=status, count=len(group), twd=float((group.requested*group.limit_price).sum())))
        for (side, venue, origin), group in executed.groupby(["side", "venue", "price_source"]):
            output.append(dict(account=key, period=label, measure="fill_rows", side=side,
                venue=venue, status=origin, count=len(group), twd=float(group.notional.sum())))
        buy_tickets = tickets[tickets.side.eq("BUY") & ~tickets.status.isin(["FILLED", "PARTIAL"])]
        i = date_i.get_indexer(buy_tickets.date)
        j = by_code.get_indexer(buy_tickets.code)
        lows = panel["low"][i, j]
        slip = .001 if key.endswith(("001", "011", "111")) else 0.
        for reason, mask in {
            "raw_low_above_limit": lows > buy_tickets.limit_price+1e-7,
            "only_slipped_low_above_limit": (lows <= buy_tickets.limit_price+1e-7)&
                (lows*(1+slip) > buy_tickets.limit_price+1e-7),
            "raw_low_missing": ~np.isfinite(lows) | (lows <= 0),
        }.items():
            group = buy_tickets.loc[mask]
            output.append(dict(account=key, period=label, measure="no_fill_buy_low_diagnostic", side="BUY",
                status=reason, count=len(group), twd=float((group.requested*group.limit_price).sum())))
        buy_order_days = scope.index.isin(tickets.loc[tickets.side.eq("BUY"), "date"])
        buy_fill_days = scope.index.isin(executed.loc[executed.side.eq("BUY"), "date"])
        nav_prev = data.nav.shift(1, fill_value=START_CASH).loc[scope.index]
        for measure, mask in {
            "no_buy_fills": ~buy_fill_days,
            "no_buy_tickets": ~buy_order_days,
            "buy_tickets_no_buy_fills": buy_order_days & ~buy_fill_days,
            "unreserved_power_at_least_10pct_prior_nav": scope.unreserved_buying_power_preopen >= .10*nav_prev,
            "no_buy_fills_and_unreserved_at_least_10pct_prior_nav": ~buy_fill_days &
                (scope.unreserved_buying_power_preopen >= .10*nav_prev),
            "all_slots_occupied_preopen": scope.occupied_preopen_ge1 >= 15,
            "15_subboard_slots_occupied_preopen": scope.occupied_preopen_subboard_ge1 >= 15,
        }.items():
            selected = scope.loc[mask]
            output.append(dict(account=key, period=label, measure=measure, count=len(selected),
                twd=float(selected.unreserved_buying_power_preopen.mean()) if not selected.empty else None))
        if blocked is not None:
            output.append(dict(account=key, period=label, measure="slot_blocked_intents",
                count=int(blocked.date.isin(scope.index).sum())))
        if capacity is not None:
            for status, group in capacity[capacity.date.isin(scope.index)].groupby("status"):
                output.append(dict(account=key, period=label, measure="capacity_intents", status=status,
                                   count=len(group)))
    return output


def attribution(key, data, pnl, episodes):
    rows = []
    gain = float(data.nav.iloc[-1]-START_CASH)
    symbol_pnl = pnl.sum()
    for rank, (code, value) in enumerate(symbol_pnl.nlargest(10).items(), start=1):
        if value > 0:
            rows.append(dict(account=key, view="top_code_pnl", rank=rank, code=code,
                             pnl_twd=value, share_of_full_gain=value/gain))
    for view, frame, field in (("top_closed_pnl", episodes[episodes.exit.ne("")], "pnl"),
                               ("top_closed_return", episodes[episodes.exit.ne("")], "return"),
                               ("top_open_pnl", episodes[episodes.exit.eq("")], "pnl")):
        for rank, e in enumerate(frame.nlargest(8, field).to_dict("records"), start=1):
            rows.append(dict(account=key, view=view, rank=rank, code=e["code"], entry=e["entry"], exit=e["exit"],
                pnl_twd=e["pnl"], position_return=e["return"], buy_cost=e["buy_cost"], sell_net=e["sell_net"],
                open_value=e["open_value"], share_of_full_gain=e["pnl"]/gain))
    year_pnl = pnl.groupby(pnl.index.str[:4]).sum()
    year_nav = data.nav.groupby(data.index.str[:4]).last()
    year_return = year_nav/year_nav.shift(1, fill_value=START_CASH)-1.
    full_log = float(np.log(data.nav.iloc[-1]/START_CASH))
    for year, values in year_pnl.iterrows():
        rows.append(dict(account=key, view="annual_pnl", year=year, pnl_twd=values.sum(),
            share_of_full_gain=values.sum()/gain, log_growth_share=np.log1p(year_return[year])/full_log))
        for rank, (code, value) in enumerate(values.nlargest(3).items(), start=1):
            rows.append(dict(account=key, view="annual_top_code_pnl", year=year, rank=rank,
                code=code, pnl_twd=value, share_of_full_gain=value/gain))
    strongest = str(year_return.idxmax())
    elapsed = (pd.Timestamp(data.index[-1])-pd.Timestamp(data.index[0])).days
    neutral_end = float(data.nav.iloc[-1]/(1+year_return[strongest]))
    shorter = elapsed-(366 if pd.Timestamp(f"{strongest}-01-01").is_leap_year else 365)
    sensitivity = dict(strongest_year=dict(year=strongest, return_in_year=float(year_return[strongest]),
        net_pnl_twd=float(year_pnl.loc[strongest].sum()),
        log_growth_share=float(np.log1p(year_return[strongest])/full_log), neutral_end_nav=neutral_end,
        same_window_cagr=(neutral_end/START_CASH)**(365.25/elapsed)-1,
        elapsed_less_one_calendar_year_cagr=(neutral_end/START_CASH)**(365.25/shorter)-1))
    sensitivity["top_codes_pnl_removed"] = {}
    for n in (1, 3, 5):
        winners = symbol_pnl.nlargest(n)
        reduced = float(data.nav.iloc[-1]-winners.sum())
        sensitivity["top_codes_pnl_removed"][str(n)] = dict(codes=list(winners.index),
            removed_twd=float(winners.sum()), share_of_gain=float(winners.sum()/gain),
            adjusted_end_nav=reduced, same_window_cagr=(reduced/START_CASH)**(365.25/elapsed)-1)
    return rows, sensitivity


def odd_lot_coverage():
    rows = table(ROOT / COVERAGE)
    baseline = rows[rows.account.eq("subshare_plain_slots15_v2")]
    statuses = baseline.quote_status.value_counts().to_dict()
    known = baseline.quote_status.isin(["QUOTE_AVAILABLE", "NO_MARKET_TRADE"])
    return dict(account="B0_000", all_intents=len(baseline), statuses=statuses,
                no_source=int((~known).sum()), known_notional_share=float(
                    baseline.loc[known, "intent_notional"].sum()/baseline.intent_notional.sum()),
                actual_order_fill="UNKNOWN")


def main():
    dates, panel, dues = load_inputs()
    pinned = read_json(ROOT / IDENTITIES)
    identities = {key: pinned[key] for case in FAIR for key in ("B0_"+case, "0050_"+case)}
    identities[LEGACY] = dict(path=LEGACY_PATH, files=read_json(ROOT / LEGACY_PATH / "COMPLETE.json")["files"])
    audit = dict(holdout="2026_SEALED", historical_prices_end=str(dates[-1]),
        settlement_calendar_tail_only=sorted({d for d in dues.values() if d > dates[-1]}),
        new_strategy_or_benchmark_accounts=0, source_sha256=SOURCE_PINS, accounts={},
        prior_odd_market_coverage=odd_lot_coverage())
    period_rows, execution, contributors = [], [], []
    by_account_code_pnl = {}
    by_account_episodes = {}
    for key, identity in identities.items():
        path = ROOT / identity["path"]
        for name, expected in identity["files"].items():
            sha(path / name, expected)
        if "result_sha256" in identity:
            sha(path / "result.pkl", identity["result_sha256"])
        orders, fills, holdings = (table(path / f"{name}.csv.gz")
                                  for name in ("orders", "fills", "holdings"))
        fee_evidence, capacity = audit_tickets(key, path, dates, panel, dues, orders, fills)
        data, errors, episodes, pnl, rights, exceptions = rebuild(key, path, dates, panel, dues, orders, fills, holdings)
        p = summarize_periods(key, data, episodes)
        period_rows.extend(p)
        execution.extend(execution_rows(key, path, data, orders, fills, capacity, dates, panel))
        full = p[0]
        expected = read_json(path / "metrics.json")
        close([expected["asset_multiple"], expected["cagr"], expected["max_drawdown"]],
              [full["multiple"], full["cagr"], full["mdd"]], 1e-9)
        if key.startswith("B0_"):
            by_account_code_pnl[key] = pnl.sum()
            by_account_episodes[key] = episodes
        if key == "B0_011":
            assert (full["closed"], full["wins"], full["open_at_end"]) == (857, 351, 50)
            close([p[2]["cagr"], p[2]["mdd"]], [.3295531975960353, -.25659797643866], 1e-9)
        sensitivity = {}
        if key.startswith("0050"):
            assert set(fills.code) == {"0050"} and fills.side.eq("BUY").all()
            assert full["closed"] == 0 and full["open_at_end"] == 1
        else:
            rows, sensitivity = attribution(key, data, pnl, episodes)
            contributors.extend(rows)
        final = holdings[holdings.date.eq(dates[-1])]
        dd = data.nav/data.nav.cummax()-1
        boundaries = np.flatnonzero(np.diff(np.r_[False, dd.lt(0).to_numpy(), False]))
        runs = [(int(b-a), str(data.index[a]), str(data.index[b-1]))
                for a, b in zip(boundaries[::2], boundaries[1::2])]
        audit["accounts"][key] = dict(path=identity["path"], result_sha256=identity.get("result_sha256"),
            ledger_files_verified=len(identity["files"]), max_abs_daily_errors=errors,
            orders=len(orders), fills=len(fills), **fee_evidence,
            min_preopen_unreserved=float(data.unreserved_buying_power_preopen.min()),
            min_projected_cash=float(data.minimum_projected_balance.min()),
            ending_bank=float(data.bank_cash.iloc[-1]), ending_economic_cash=float(data.cash.iloc[-1]),
            ending_receivable=float(data.receivables.iloc[-1]), ending_payable=float(data.payables.iloc[-1]),
            ending_position_value=float(final.value.sum()), ending_subshare_codes=int(final.quantity.lt(1).sum()),
            ending_1_to_999_share_codes=int(final.quantity.between(1, 1000, inclusive="left").sum()),
            ending_codes_ge_1=int(final.quantity.ge(1).sum()), actual_fill="UNKNOWN",
            synthetic_held_action_count=len(rights),
            synthetic_held_action_ge_5pct=int(sum(x["prior_nav_share"] >= .05 for x in rights)),
            top_five_synthetic_held_actions=sorted(rights, key=lambda x: -x["prior_nav_share"])[:5],
            above_15_intraday_modelled=exceptions, longest_underwater_sessions=max(runs, default=None),
            sensitivity=sensitivity)
        print(key, len(dates), len(orders), len(fills), f"{full['multiple']:.9f}x",
              full["closed"], full["wins"], full["open_at_end"], flush=True)
    periods = pd.DataFrame(period_rows)
    for case in FAIR:
        benchmark = periods[periods.account.eq("0050_"+case)].set_index("period")
        mask = periods.account.eq("B0_"+case)
        periods.loc[mask, "paired_0050_return"] = periods.loc[mask, "period"].map(benchmark.total_return)
        periods.loc[mask, "excess_return_vs_paired_0050"] = periods.loc[mask, "total_return"]-periods.loc[mask, "paired_0050_return"]
        annual = periods.loc[mask & periods.period.str.fullmatch(r"\d{4}")]
        audit["accounts"]["B0_"+case]["annual_wins_vs_paired_0050"] = int(annual.excess_return_vs_paired_0050.gt(0).sum())
    reference_codes = by_account_code_pnl["B0_011"].nlargest(5).index
    for key, net in by_account_code_pnl.items():
        positions = by_account_episodes[key]
        for rank, code in enumerate(reference_codes, start=1):
            own = positions[positions.code.eq(code)]
            contributors.append(dict(account=key, view="b0_011_top_code_cross_account", rank=rank, code=code,
                pnl_twd=float(net[code]), closed_count=int(own.exit.ne("").sum()), open_count=int(own.exit.eq("").sum())))
    outputs = {"BASELINE_PERIODS.csv": periods, "BASELINE_EXECUTION.csv": pd.DataFrame(execution),
               "BASELINE_ATTRIBUTION.csv": pd.DataFrame(contributors)}
    for name, data in outputs.items():
        data.to_csv(OUT / name, index=False, lineterminator="\n")
    audit["outputs_sha256"] = {name: sha(OUT / name) for name in (*outputs, "verify_b0.py")}
    (OUT / "BASELINE_AUDIT.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2)+"\n",
                                          encoding="utf-8", newline="\n")
    print("B0_BASELINE_LEDGER_CHECKS_PASS", flush=True)


if __name__ == "__main__":
    main()
