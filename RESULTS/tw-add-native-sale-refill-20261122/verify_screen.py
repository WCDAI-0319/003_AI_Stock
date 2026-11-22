"""Read-only reconstruction of ADD 011 OHLC's archived sale-refill screen."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PREVIOUS = "RESULTS/tw-b0-return-verification-and-improvement-20261121"
WALLET = "DATA/local/tw-b0-return-verification-and-improvement-20261121/ADD_011_full"
PANEL = "DATA/local/c1-data-integrity-repair-20261021/panel.npz"
FEE_REVIEW = "RESULTS/preopen-us-risk-research-20261110/FUBON_COST_NETTING.md"
SOURCES = {
    f"{PREVIOUS}/CANDIDATE_AUDIT.json":
        "8efacd1461e4c58a4a0e5f85cabb76310c7cd93f4e69e14bef348c249080b79a",
    f"{WALLET}/VERIFIED.json":
        "299a4cdd97a76ec9dc81a9633ed04813f8efa324c714fad1c7536faaa5b6bf7d",
    f"{PREVIOUS}/priority.py":
        "b113e12f03f5b1ba09b54ca18a1e73ea7327c413484a28ccd882c0363fc79b27",
    f"{PREVIOUS}/replay_b0.py":
        "7df96483adf32230398e2dfd179aa3c04a4316da72ce5276aa984e90b4a68ab6",
    PANEL: "81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08",
    FEE_REVIEW: "eb79e223916523311adc73333255d1925e2e0f0ad5557267bfb367b946f06042",
}
OPEN = 0.
CLOSE = 3.
AFTERHOURS = 4.
EPS = 1e-7
INITIAL = 1_000_000.


def sha(path, expected=None):
    with path.open("rb") as file:
        actual = hashlib.file_digest(file, "sha256").hexdigest()
    if expected is not None:
        assert actual == expected, path
    return actual


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def table(path, file):
    return pd.read_csv(path / file, dtype={"code": str}, float_precision="round_trip")


def nearly(observed, expected, tolerance=1e-5):
    a, b = np.asarray(observed, dtype=float), np.asarray(expected, dtype=float)
    np.testing.assert_allclose(a, b, rtol=0., atol=tolerance, equal_nan=True)
    return float(np.max(np.abs(a-b))) if a.size else 0.


def bind_wallet():
    for name, expected in SOURCES.items():
        sha(ROOT / name, expected)
    archive = ROOT / WALLET
    receipt = read_json(archive / "VERIFIED.json")
    saved = read_json(ROOT / PREVIOUS / "CANDIDATE_AUDIT.json")["accounts"]["ADD_011"]
    assert saved["receipt_sha256"] == SOURCES[f"{WALLET}/VERIFIED.json"]
    assert receipt["files"]["daily_account.csv"] == saved["daily_sha256"]
    for name, expected in receipt["files"].items():
        sha(archive / name, expected)
    execution = read_json(archive / "EXECUTION.json")
    assert execution == receipt["fingerprint"]
    assert execution["account_id"] == "ADD_011_full" and execution["profile"] == "011"
    assert execution["holdout_2026"] == "SEALED" and execution["initial_capital"] == INITIAL
    assert execution["profile_parameters"] == {"send": .05, "fill": .05, "odd": True, "slip": .001}
    assert execution["funding"] == "preopen"
    assert read_json(archive / "assumptions.json")["path"] == "OHLC"
    return archive, receipt["files"]


def audit_reservation(archive, daily):
    reserve = table(archive, "reservation.csv").set_index("date")
    assert reserve.index.tolist() == daily.index[1:].tolist()
    daily_actual = daily.loc[reserve.index]
    policy_room = np.maximum(0., daily_actual.confirmed_buying_power_preopen-300.)
    budget_error = nearly(reserve.confirmed_twd, policy_room)
    expected = reserve.desired_twd > reserve.confirmed_twd+EPS
    assert np.array_equal(expected, reserve.funding_needed)
    assert (reserve.variant_reserve_twd <= reserve.confirmed_twd+1e-5).all()
    assert daily.planned_buy_commitment.le(daily.confirmed_buying_power_preopen+1e-5).all()
    reserve["funding_gap_twd"] = (reserve.desired_twd-reserve.confirmed_twd).clip(lower=0.)
    return reserve, budget_error


def order_timing(archive, daily):
    orders = table(archive, "orders.csv.gz")
    fills = table(archive, "fills.csv.gz")
    known = ["date", "ticket_id", "code", "side", "venue", "quantity", "limit_price",
             "signal_date", "settlement_date"]
    assert not orders.duplicated(["date", "ticket_id"]).any()
    assert not fills.duplicated(["date", "ticket_id"]).any()
    expected = orders[orders.status.isin(["FILLED", "PARTIAL"])][known]
    pd.testing.assert_frame_equal(expected.sort_values(known[:2]).reset_index(drop=True),
        fills[known].sort_values(known[:2]).reset_index(drop=True), check_dtype=False)
    preceding_session = dict(zip(daily.index[1:], daily.index[:-1]))
    assert orders.signal_date.eq(orders.date.map(preceding_session)).all()
    assert orders.settlement_date.gt(orders.date).all()
    assert orders.groupby("date").settlement_date.nunique().eq(1).all()
    assert fills.groupby("date", sort=False).event_time.diff().dropna().ge(-1e-9).all()
    assert fills.activation_time.eq(OPEN).all()
    assert fills.loc[fills.venue.eq("BOARD"), "event_time"].between(OPEN, CLOSE).all()
    assert fills.loc[fills.venue.eq("ODD_AFTERHOURS"), "event_time"].eq(AFTERHOURS).all()
    assert fills.loc[fills.venue.eq("ODD_INTRADAY"), "event_time"].between(1/9-1e-12, CLOSE).all()
    assert not (fills.date.lt("2020-10-26") & fills.venue.eq("ODD_INTRADAY")).any()
    assert not (fills.date.ge("2020-10-26") & fills.venue.eq("ODD_AFTERHOURS")).any()
    assert np.where(fills.side.eq("BUY"), fills.price <= fills.limit_price+EPS,
                    fills.price >= fills.limit_price-EPS).all()
    quantities = orders.submitted_quantity.fillna(orders.quantity)
    assert orders.quantity.le(quantities+EPS).all()
    assert orders.status.eq("PARTIAL").eq(orders.quantity.lt(quantities-EPS)).all()
    orders["requested"] = quantities
    ratio_fee = orders.requested*orders.limit_price*(1+.001425)
    nearly(orders.reserved_cash, np.where(orders.side.eq("BUY"), ratio_fee, 0.))
    saved_commitments = orders.groupby("date").reserved_cash.sum().reindex(daily.index, fill_value=0.)
    nearly(daily.planned_buy_commitment, saved_commitments)
    gross = fills.quantity*fills.price
    commission = np.maximum(np.where(fills.venue.eq("BOARD"), 20., 1.), gross*.001425)
    tax = np.where(fills.side.eq("SELL"), gross*np.where(fills.code.eq("0050"), .001, .003), 0.)
    fee_error = nearly(fills.fee, commission+tax)
    nearly(fills.notional, gross)
    fills["sale_receivable_twd"] = (fills.notional-fills.fee).where(fills.side.eq("SELL"), 0.)
    fills["buy_payable_twd"] = (fills.notional+fills.fee).where(fills.side.eq("BUY"), 0.)
    assert fills.loc[fills.side.eq("SELL"), "sale_receivable_twd"].gt(0.).all()
    return orders, fills, fee_error


def audit_cash(archive, daily, fills, orders):
    settled = table(archive, "settlements.csv").set_index("date")
    saved_tail = read_json(archive / "pending_obligations.json")
    booked = fills_by_day(fills)
    due_by_trade = orders.groupby("date").settlement_date.first()
    settlements = defaultdict(list)
    for due, row in settled.iterrows():
        settlements[row.observed_on].append((due, row))
    bank = INITIAL
    pending = defaultdict(lambda: np.zeros(2))
    combined = {}
    for date, rows in booked.items():
        booked_by_due = rows.groupby("settlement_date")[["sale_receivable_twd", "buy_payable_twd"]].sum()
        assert len(booked_by_due) == 1 and booked_by_due.index[0] == due_by_trade[date]
        combined[date] = (booked_by_due.index[0], booked_by_due.to_numpy()[0])

    def settle_entries(observed_on):
        nonlocal bank
        for due, saved in settlements.get(observed_on, []):
            assert due <= observed_on
            due_cash = pending.pop(due)
            nearly([saved.receivable, saved.payable], due_cash)
            nearly(saved.bank_before, bank)
            bank += due_cash[0]-due_cash[1]
            nearly(saved.net_cash_flow, due_cash[0]-due_cash[1])
            assert bank >= -1e-5
            bank = max(0., bank)
            nearly(saved.bank_after, bank)

    book_checks, min_projected = [], []
    for date, row in daily.iterrows():
        yesterday = str(np.datetime64(date)-np.timedelta64(1, "D"))
        if yesterday != str(daily.index[daily.index.get_loc(date)-1]) or date == daily.index[0]:
            settle_entries(yesterday)
        assert all(due >= date for due in pending)
        opening = np.sum(list(pending.values()) or [(0., 0.)], axis=0)
        book_checks.append(nearly([row.bank_cash_preopen, row.receivables_preopen, row.payables_preopen,
                                  row.prior_net_cash], [bank, *opening, bank+opening[0]-opening[1]]))
        if date in due_by_trade:
            due = due_by_trade[date]
            balance, after_due = bank, []
            for old_due in sorted(set(pending) | {due}):
                claim, bill = pending.get(old_due, (0., 0.))
                balance += claim-bill
                if old_due >= due:
                    after_due.append(balance)
            book_checks.append(nearly(row.confirmed_buying_power_preopen, max(0., min(after_due))))
        if date in combined:
            due, change = combined[date]
            pending[due] += change
        settle_entries(date)
        closing = np.sum(list(pending.values()) or [(0., 0.)], axis=0)
        book_checks.append(nearly([row.bank_cash, row.receivables, row.payables, row.cash],
                                  [bank, *closing, bank+closing[0]-closing[1]]))
        balance, minimum = bank, bank
        for due in sorted(pending):
            claim, bill = pending[due]
            balance += claim-bill
            minimum = min(minimum, balance)
        book_checks.append(nearly(row.minimum_projected_balance, minimum))
        min_projected.append(minimum)
    assert set(pending) == set(saved_tail)
    for due, amount in pending.items():
        nearly(amount, [saved_tail[due]["receivable"], saved_tail[due]["payable"]])
    minimum = min(min_projected)
    assert minimum >= -1e-5
    return dict(settlement_rows=len(settled), order_days_with_checked_prior_t2_projection=len(due_by_trade),
        max_cash_balance_discrepancy_twd=max(book_checks), minimum_projected_t2_twd=minimum,
        trailing_due_dates_only=sorted(pending))


def fills_by_day(fills):
    return {date: rows for date, rows in fills.groupby("date", sort=False)}


def load_historical_prices(daily):
    with np.load(ROOT / PANEL, allow_pickle=False) as raw:
        dates = raw["dates"].astype(str)
        assert dates.tolist() == daily.index.tolist()
        assert dates[-1] == "2025-12-31"
        return (pd.Index(dates), pd.Index(raw["codes"].astype(str)),
                {k: raw[k] for k in ("open", "high", "low", "close", "volume", "actions")})


def pricing_and_capacity(archive, panel, index, codes, orders, fills):
    r, c = index.get_indexer(fills.date), codes.get_indexer(fills.code)
    assert (r >= 0).all() and (c >= 0).all()
    points = np.stack([panel[k][r, c] for k in ("open", "high", "low", "close")], axis=1)
    assert ((fills.price >= points[:, 2]-EPS) & (fills.price <= points[:, 1]+EPS)).all()
    assert np.isclose(panel["actions"][r, c], 1., rtol=1e-12, atol=0.).all()
    clock = np.minimum(fills.event_time.to_numpy(), CLOSE)
    left = np.minimum(clock.astype(int), 2)
    seq = np.arange(len(fills))
    interpolated = points[seq, left]+(clock-left)*(points[seq, left+1]-points[seq, left])
    buy = fills.side.eq("BUY")
    adverse = interpolated*np.where(buy, 1.001, .999)
    tick = np.select([adverse < 10, adverse < 50, adverse < 100, adverse < 500, adverse < 1000],
                     [.01, .05, .1, .5, 1.], default=5.)
    tick = np.where(fills.code.eq("0050"), np.where(adverse < 50, .01, .05), tick)
    units = adverse/tick
    nearest = np.rint(units)
    units = np.where(abs(adverse-nearest*tick) <= 1e-9, nearest, units)
    price_error = nearly(fills.price, np.where(buy, np.ceil(units), np.floor(units))*tick, EPS)

    market = table(archive, "capacity.csv.gz")
    r, c = index.get_indexer(market.date), codes.get_indexer(market.code)
    assert (r >= 0).all() and (c >= 0).all()
    volume, close = panel["volume"], panel["close"]
    good = np.isfinite(volume) & (volume > 0) & np.isfinite(close) & (close > 0)
    mean = np.full(len(market), np.nan)
    for pos, (d, j) in enumerate(zip(r, c)):
        window = slice(max(0, d-20), d)
        valid = volume[window, j][good[window, j]]
        if d > 0 and good[d-1, j] and len(valid) >= 15:
            mean[pos] = valid.mean()
    np.testing.assert_allclose(market.prior20_avg_volume, mean, atol=1e-7, rtol=1e-13, equal_nan=True)
    nearly(market.preopen_limit, np.floor(.05*mean))
    cap = market.groupby(["date", "code"]).preopen_limit.first().fillna(0.)
    submitted = market.groupby(["date", "code"]).preopen_submitted.sum()
    assert submitted.le(cap+EPS).all()
    requested = orders.groupby(["date", "code"]).requested.sum()
    assert requested.le(submitted.reindex(requested.index, fill_value=0.)+EPS).all()
    traded = fills.groupby(["date", "code"]).quantity.sum()
    r = index.get_indexer(traded.index.get_level_values("date"))
    c = codes.get_indexer(traded.index.get_level_values("code"))
    assert (traded <= np.floor(.05*volume[r, c])+EPS).all()
    return market, price_error



def screen_daily(archive, daily, reserve, orders, fills, market, price, dates, codes):
    sales = fills[fills.side.eq("SELL")]
    early_sales = sales[sales.event_time.lt(CLOSE)]
    late = sales[sales.event_time.ge(CLOSE)]
    assert early_sales.event_time.lt(1.).all()
    screened = reserve.index[reserve.funding_needed & reserve.index.isin(early_sales.date)]
    assert len(screened) == 836 and reserve.funding_needed.sum() == 1131
    summary = reserve.join(daily[["nav", "planned_buy_commitment",
                                  "confirmed_buying_power_preopen", "minimum_projected_balance"]])
    summary["prior_nav"] = daily.nav.shift(1).reindex(summary.index)
    summary["candidate_day"] = summary.index.isin(screened)
    summary["screen_state"] = np.select(
        [summary.candidate_day, summary.funding_needed & summary.index.isin(late.date), summary.funding_needed],
        ["FUNDING_GAP_AND_SALE_BEFORE_CLOSE", "FUNDING_GAP_SALE_ONLY_LATE", "FUNDING_GAP_NO_SALE"],
        default="NO_FUNDING_GAP")

    def amount(frame):
        return frame.groupby("date").sale_receivable_twd.sum().reindex(summary.index, fill_value=0.)

    for label, subset in (
        ("sale_open", early_sales[early_sales.event_time.eq(OPEN)]),
        ("sale_after_open_through_odd_start", early_sales[early_sales.event_time.gt(OPEN) &
                                                           early_sales.event_time.le(1/9+1e-12)]),
        ("sale_after_odd_start_before_close", early_sales[early_sales.event_time.gt(1/9+1e-12)]),
        ("sale_early", early_sales), ("sale_late", late),
        ("sale_early_board", early_sales[early_sales.venue.eq("BOARD")]),
        ("sale_early_odd", early_sales[early_sales.venue.eq("ODD_INTRADAY")]),
        ("sale_early_partial", early_sales[early_sales._partial]),
    ):
        summary[f"{label}_twd"] = amount(subset)
        summary[f"{label}_fills"] = subset.groupby("date").size().reindex(summary.index, fill_value=0)

    early_group = early_sales.groupby("date")
    summary["first_early_sale_event"] = early_group.event_time.min()
    summary["last_early_sale_event"] = early_group.event_time.max()
    summary["sale_to_gap_envelope_twd"] = np.minimum(summary.funding_gap_twd, summary.sale_early_twd)
    summary["sale_covers_gap"] = summary.candidate_day & summary.sale_early_twd.ge(summary.funding_gap_twd)
    buys = orders[orders.side.eq("BUY")].copy()
    buys["original_unfilled_qty"] = buys.requested - buys.quantity.where(buys.status.isin(["FILLED", "PARTIAL"]), 0.)
    buys["first_early_sale_event"] = buys.date.map(summary.first_early_sale_event)
    row, col = dates.get_indexer(buys.date), codes.get_indexer(buys.code)
    afterhours = buys.venue.eq("ODD_AFTERHOURS")
    event_price = np.where(afterhours, price["close"][row, col], price["low"][row, col])
    # The archived early sells all precede t=1, so both t=2 low and t=4 are later.
    has_later_price = buys.first_early_sale_event.notna() & np.isfinite(event_price) & (event_price > 0)
    pass_price = has_later_price & ((event_price*1.001) <= buys.limit_price+EPS)
    eligible_bar = ~buys.status.isin(["STALE_ACTION", "STALE_MARK", "INVALID_BAR", "LOCKED_LIMIT"])
    for label, selected in (
        ("submitted_buy", buys), ("submitted_buy_still_unfilled", buys[buys.original_unfilled_qty.gt(EPS)]),
        ("submitted_buy_later_proxy_supports_limit", buys[pass_price & eligible_bar]),
        ("submitted_buy_unfilled_later_proxy_supports_limit",
         buys[pass_price & eligible_bar & buys.original_unfilled_qty.gt(EPS)]),
    ):
        summary[f"{label}_tickets"] = selected.groupby("date").size().reindex(summary.index, fill_value=0)
    blocked = table(archive, "blocked_slots.csv")
    summary["archived_slot_blocked_buy_rows"] = blocked[blocked.side.eq("BUY")].groupby("date").size().reindex(
        summary.index, fill_value=0)
    for status in ("CAPPED", "UNKNOWN_PRIOR_VOLUME"):
        m = market[market.side.eq("BUY") & market.status.eq(status)]
        summary[f"archived_buy_capacity_{status.lower()}_rows"] = m.groupby("date").size().reindex(
            summary.index, fill_value=0)
    return summary


def period_statistics(summary):
    s = summary[summary.candidate_day]
    return dict(planning_days=len(summary), funding_gap_days=int(summary.funding_needed.sum()),
        days_with_early_sale=int(summary.sale_early_fills.gt(0).sum()),
        days_with_any_sale=int((summary.sale_early_fills+summary.sale_late_fills).gt(0).sum()),
        gap_no_sale_counts=summary.loc[summary.funding_needed, "screen_state"].value_counts().to_dict(),
        candidate_days=len(s), competition_days=int(s.competition.sum()), slots_full_days=int(s.slots_full.sum()),
        candidates_with_open_sales=int(s.sale_open_fills.gt(0).sum()),
        candidates_with_no_sale_until_after_open=int(s.sale_open_fills.eq(0).sum()),
        cash_phase={name: dict(fills=int(s[f"{name}_fills"].sum()), twd=float(s[f"{name}_twd"].sum()))
            for name in ("sale_open", "sale_after_open_through_odd_start", "sale_after_odd_start_before_close",
                         "sale_early", "sale_late", "sale_early_board", "sale_early_odd", "sale_early_partial")},
        early_sale_cash_median_twd=float(s.sale_early_twd.median()),
        early_sale_cash_mean_twd=float(s.sale_early_twd.mean()),
        early_sale_cash_quartiles_twd={str(q): float(s.sale_early_twd.quantile(q)) for q in (.25, .5, .75)},
        early_sale_cash_mean_share_of_prior_nav=float((s.sale_early_twd/s.prior_nav).mean()),
        aggregate_planner_gap_twd=float(s.funding_gap_twd.sum()),
        min_sale_vs_aggregate_gap_envelope_twd=float(s.sale_to_gap_envelope_twd.sum()),
        candidate_days_sale_covers_aggregate_gap=int(s.sale_covers_gap.sum()),
        candidate_days_no_submitted_buy=int(s.submitted_buy_tickets.eq(0).sum()),
        candidate_known_open_buy_proxy={
            "archived_submitted_unfilled_tickets": int(s.submitted_buy_still_unfilled_tickets.sum()),
            "archived_submitted_unfilled_tickets_with_later_price_support":
                int(s.submitted_buy_unfilled_later_proxy_supports_limit_tickets.sum()),
            "days_with_such_tickets": int(s.submitted_buy_unfilled_later_proxy_supports_limit_tickets.gt(0).sum()),
        },
        slot_blocked_rows=int(s.archived_slot_blocked_buy_rows.sum()),
        prior_volume_buy_capped_rows=int(s.archived_buy_capacity_capped_rows.sum()),
        prior_volume_buy_unknown_rows=int(s.archived_buy_capacity_unknown_prior_volume_rows.sum()))


def main():
    archive, files = bind_wallet()
    daily = table(archive, "daily_account.csv").set_index("date")
    assert len(daily) == 2194 and daily.index.is_unique and daily.index.is_monotonic_increasing
    assert daily.index[0] == "2017-01-03" and daily.index[-1] == "2025-12-31"
    assert daily.nav.iloc[0] == INITIAL
    nearly(daily.nav.iloc[-1], 87_572_666.62721996)
    reserve, reservation_error = audit_reservation(archive, daily)
    orders, fills, fee_error = order_timing(archive, daily)
    cash_evidence = audit_cash(archive, daily, fills, orders)
    dates, codes, raw = load_historical_prices(daily)
    market, price_error = pricing_and_capacity(archive, raw, dates, codes, orders, fills)
    rows = screen_daily(archive, daily, reserve, orders, fills, market, raw, dates, codes)
    by_period = {"full": period_statistics(rows), "2017-21": period_statistics(rows.loc[:"2021-12-31"]),
                 "2022-25": period_statistics(rows.loc["2022-01-01":])}
    annual = {year: period_statistics(frame) for year, frame in rows.groupby(rows.index.str[:4])}
    assert by_period["2017-21"]["candidate_days"] == 415 and by_period["2022-25"]["candidate_days"] == 421
    exported = OUT / "ARCHIVE_SCREEN.csv"
    rows.to_csv(exported, lineterminator="\n")
    result = dict(
        wallet=WALLET, anchor_sha256=SOURCES[f"{WALLET}/VERIFIED.json"],
        source_sha256=SOURCES, files_sha256=files, historical_window="2017-2025", holdout="2026_SEALED",
        modeled_starting_nav_twd=INITIAL, modeled_ending_nav_twd=float(daily.nav.iloc[-1]),
        modeled_orders=len(orders), modeled_fills=len(fills), sessions=len(daily),
        screen_rule="reservation.desired_twd > reservation.confirmed_twd + 1e-7, at least one saved model SELL with event_time < 3.0",
        planning_cash_twd="max(0, confirmed T+2 preopen projection less 300 TWD)",
        cash= cash_evidence, max_budget_error_twd=reservation_error, max_fee_error_twd=fee_error,
        max_ohlc_event_price_error_twd=price_error, cap_rows_independently_checked=len(market),
        period=by_period, year=annual,
        supplementary_buy_price_scope="Already submitted archival buys only; t=2 ordinary low or t=4 ordinary close, after archived early sale. Joint price, venue, queue, released cash and capacity are unproven.",
        exact_unfunded_per_intent_remainder_in_archive="UNKNOWN",
        broker_intraday_buying_power="UNKNOWN", actual_odd_lot_queue="UNKNOWN",
        output_sha256={exported.name: sha(exported), "verify_screen.py": sha(Path(__file__))})
    (OUT / "ARCHIVE_SCREEN.json").write_text(json.dumps(result, ensure_ascii=False, indent=2,
        allow_nan=False)+"\n", encoding="utf-8", newline="\n")
    print(json.dumps(result["period"], indent=2), flush=True)
    print("ARCHIVE_SCREEN_WALLET_AND_CLOCK_PASS", flush=True)


if __name__ == "__main__":
    main()
