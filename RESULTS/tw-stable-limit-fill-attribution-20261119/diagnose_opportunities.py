"""Rebuild selected C/011 entry spells and compare fixed-window price diagnostics."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
HISTORY = ROOT / "DATA/local"
WALLET = HISTORY / "tw-stable-sleeve-architecture-20261119/C_011_v2"
PANEL = HISTORY / "c1-data-integrity-repair-20261021/panel.npz"
PRIOR = ROOT / "RESULTS/tw-stable-sleeve-architecture-20261119"
ACCOUNT_RESULT = "fd3b61cb8118212a0bc3e61eaeec0cc79b98532afc4ef70f65a580cbbf451cc0"
HORIZONS = (5, 10, 20)
GROUPS = ("MODEL_FILL", "RAW_NO_TOUCH", "RAW_TOUCH_SLIPPED_NO_TOUCH",
          "SLIPPED_TOUCH_UNFILLED", "NO_TICKET", "UNKNOWN")
STRATA = ["year", "market", "rank_group", "liquidity_group"]
TOUCH_EPS = 1.e-7
SLIPPAGE = .001
COMMISSION = .001425
TAX = {"stock": .003, "benchmark": .001}
UNKNOWN = "UNKNOWN"
MISSING = ("OUT_OF_WINDOW", "INVALID_PRICE_OR_VOLUME", "RIGHTS_ACTION_OR_UNKNOWN")
TICKET_KEY = ["date", "code", "ticket_id"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return pd.read_csv(path, dtype={"code": str, "date": str}, float_precision="round_trip")


def verify_sources():
    receipt = json.loads((WALLET / "STABLE_RECEIPT.json").read_bytes())
    fingerprint = receipt["fingerprint"]
    assert receipt["result_sha256"] == ACCOUNT_RESULT == digest(WALLET / "result.pkl")
    assert (fingerprint["arm"], fingerprint["profile"], fingerprint["holdout_2026"]) == ("C", "011", "SEALED")
    assert fingerprint["profile_parameters"] == {"send": .05, "fill": .05, "odd": True, "slip": SLIPPAGE}
    paths = [WALLET / name for name in ("stable_targets.csv", "stable_state.csv", "orders.csv.gz",
                                       "fills.csv.gz", "preopen_capacity.csv", "daily_account.csv", "EXECUTION.json")]
    hashes = {str(path.relative_to(ROOT)): digest(path) for path in paths}
    assert all(hashes[str(path.relative_to(ROOT))] == receipt["files"][path.name] for path in paths)
    panel_hash = digest(PANEL)
    assert panel_hash == fingerprint["source_ids"]["historical_panel"]
    assert digest(PRIOR / "PROTOCOL.md") == fingerprint["protocol_sha256"]
    for path in (PRIOR / "PROTOCOL.md", PRIOR / "REPORT.md", PRIOR / "ENTRY_TARGETS.csv.gz",
                 PRIOR / "ENTRY_SPELLS.csv.gz", WALLET / "STABLE_RECEIPT.json", OUT / "INPUT.md",
                 OUT / "PROTOCOL.md", Path(__file__).resolve()):
        hashes[str(path.relative_to(ROOT))] = digest(path)
    hashes[str(PANEL.relative_to(ROOT))] = panel_hash
    return hashes


def price_valid(panel):
    open_, high, low, close, vol = (panel[key] for key in ("open", "high", "low", "close", "volume"))
    return (
        np.isfinite(open_) & np.isfinite(high) & np.isfinite(low) & np.isfinite(close) & np.isfinite(vol)
        & (open_ > 0) & (low > 0) & (close > 0) & (vol > 0)
        & (high + TOUCH_EPS >= np.maximum(open_, close))
        & (low - TOUCH_EPS <= np.minimum(open_, close)) & (high >= low)
    )


def classify_day(filled, low, limits):
    if filled:
        return "MODEL_FILL"
    if not len(limits):
        return "NO_TICKET"
    if not np.isfinite(low) or not np.isfinite(limits).all() or min(limits) <= 0:
        return UNKNOWN
    upper = max(limits)
    if low > upper + TOUCH_EPS:
        return "RAW_NO_TOUCH"
    if low * (1 + SLIPPAGE) > upper + TOUCH_EPS:
        return "RAW_TOUCH_SLIPPED_NO_TOUCH"
    return "SLIPPED_TOUCH_UNFILLED"


def window_return(open_, close, valid, normal_action, t, h, sale_tax):
    end = t + h
    if end >= len(open_):
        return np.nan, np.nan, "OUT_OF_WINDOW"
    window = slice(t, end + 1)
    if not valid[window].all():
        return np.nan, np.nan, "INVALID_PRICE_OR_VOLUME"
    if not normal_action[window].all():
        return np.nan, np.nan, "RIGHTS_ACTION_OR_UNKNOWN"
    ratio = close[end] / open_[t]
    return ratio - 1, ratio * (1 - COMMISSION - sale_tax) / (1 + COMMISSION) - 1, "KNOWN"


def liquidity_value(panel, normal_action, t, c):
    if t < 20:
        return np.nan
    idx = slice(t - 20, t)
    close, volume, high, low = (panel[k][idx, c] for k in ("close", "volume", "high", "low"))
    usable = (
        np.isfinite(close) & (close > 0) & np.isfinite(volume) & (volume > 0)
        & np.isfinite(high) & np.isfinite(low) & (high >= low) & (low > 0)
        & normal_action[idx, c]
    )
    return float(np.median(close * volume)) if usable.all() else np.nan


def grouped_records(frame):
    return {(day, code): rows for (day, code), rows in frame.groupby(["date", "code"], sort=False)}


def join_status(values):
    return "|".join(sorted(set(values))) if len(values) else UNKNOWN


def order_evidence(orders, fills, capacity, low):
    limit = orders.limit_price.to_numpy()
    known_limits = np.isfinite(limit) & (limit > 0) & np.isfinite(low)
    raw = low <= limit + TOUCH_EPS
    slipped = low * (1 + SLIPPAGE) <= limit + TOUCH_EPS
    tickets = []
    filled_tickets = set(fills.ticket_id)
    for row, known, raw_touch, slipped_touch in zip(orders.itertuples(index=False), known_limits, raw, slipped):
        tickets.append({
            "ticket": int(row.ticket_id), "venue": row.venue, "status": row.status,
            "limit": float(row.limit_price) if np.isfinite(row.limit_price) else None,
            "raw_touch_possible": bool(raw_touch) if known else UNKNOWN,
            "slipped_touch_possible": bool(slipped_touch) if known else UNKNOWN,
            "model_fill": row.ticket_id in filled_tickets,
        })
    evidence = dict(
        classification=classify_day(bool(len(fills)), low, limit),
        first_day_max_buy_limit=limit.max() if len(limit) else np.nan,
        first_day_ticket_statuses=join_status(orders.status), first_day_order_tickets=len(orders),
        first_day_fill_tickets=len(fills),
        first_day_tickets=json.dumps(tickets, ensure_ascii=False, separators=(",", ":")),
        first_day_touch_evidence_known_tickets=int(known_limits.sum()),
        first_day_raw_touch_tickets=int((raw & known_limits).sum()) if known_limits.any() else np.nan,
        first_day_slipped_touch_tickets=int((slipped & known_limits).sum()) if known_limits.any() else np.nan,
        first_day_post_placement_volume_rejections=int(orders.status.eq("INSUFFICIENT_DAILY_VOLUME_PROXY").sum()),
        first_day_post_placement_partial_volume=int(orders.status.eq("PARTIAL").sum()),
        first_day_capacity_status=UNKNOWN, first_day_capacity_requested_units=np.nan,
        first_day_capacity_submitted_units=np.nan, first_day_capacity_cut_units=np.nan,
        first_day_funding_evidence="ISSUED_PREOPEN_RESERVED" if len(orders) and orders.preopen_funded.all() else UNKNOWN,
        first_day_funding_block_reason=UNKNOWN, first_day_slot_block_reason=UNKNOWN,
        first_day_suspension_reason=UNKNOWN, real_queue_execution=UNKNOWN,
    )
    if capacity is not None:
        record = capacity.iloc[0]
        evidence.update(first_day_capacity_status=record.status,
                        first_day_capacity_requested_units=record.desired,
                        first_day_capacity_submitted_units=record.preopen_submitted)
        if record.status in {"WITHIN_CAP", "CAPPED"}:
            evidence["first_day_capacity_cut_units"] = record.desired - record.preopen_submitted
    return evidence


def build_rows(target, state, orders, fills, capacity, panel):
    dates, codes = panel["dates"].astype(str), panel["codes"].astype(str)
    day_index, code_index = ({value: i for i, value in enumerate(axis)} for axis in (dates, codes))
    assert len(day_index) == len(dates) == 2194 and dates[0] == "2017-01-03" and dates[-1] == "2025-12-31"
    assert np.all(dates[1:] > dates[:-1])
    assert set(target.code) <= set(codes) and set(target.date) <= set(dates)
    assert not target.duplicated(["date", "code"]).any()
    assert state.date.tolist() == dates[1:].tolist() and state.signal_date.tolist() == dates[:-1].tolist()
    assert not orders.duplicated(TICKET_KEY).any() and not fills.duplicated(TICKET_KEY).any()
    link = fills.merge(orders[TICKET_KEY + ["status", "venue", "side"]], on=TICKET_KEY,
                       how="left", validate="one_to_one", suffixes=("", "_order"))
    assert link.status_order.isin(["FILLED", "PARTIAL"]).all()
    assert link.venue.eq(link.venue_order).all() and link.side.eq(link.side_order).all()
    assert orders.status.isin(["FILLED", "PARTIAL"]).sum() == len(fills)
    assert not capacity.duplicated(["date", "code", "side"]).any()

    buys, filled, preopen = (frame.loc[frame.side.eq("BUY")] for frame in (orders, fills, capacity))
    by_order, by_fill, by_cap = map(grouped_records, (buys, filled, preopen))
    empty_orders, empty_fills = buys.iloc[:0], filled.iloc[:0]
    state = state.set_index("date")
    valid = price_valid(panel)
    normal_action = np.isclose(panel["actions"], 1., atol=1.e-12, rtol=0)
    benchmark = code_index["0050"]
    quotes = panel["open"], panel["close"]
    seen_days = []
    for row in target.itertuples(index=False):
        key = row.date, row.code
        t, c = day_index[row.date], code_index[row.code]
        assert row.signal_date == dates[t-1]
        assert day_index[row.first_signal_date] + 1 == day_index[row.first_eligible_session] <= t
        order_set = by_order.get(key, empty_orders)
        fill_set = by_fill.get(key, empty_fills)
        assert order_set.signal_date.eq(row.signal_date).all()
        low = panel["low"][t, c]
        quote = low if valid[t, c] else np.nan
        selected = order_evidence(order_set, fill_set, by_cap.get(key), quote)
        selected.update(
            date=row.date, code=row.code, signal_date=row.signal_date, first_signal_date=row.first_signal_date,
            first_eligible_session=row.first_eligible_session, selected_rank=row.selected_rank,
            planner_intent=row.intended_at_planner, earliest_event=float(fill_set.event_time.min()),
            fill_vwap=float(fill_set.notional.sum() / fill_set.quantity.sum()) if len(fill_set) else np.nan,
            first_day_panel_open=panel["open"][t,c], first_day_panel_low=low,
            first_day_slipped_low_bound=quote*(1+SLIPPAGE),
            first_day_panel_valid_for_touch=bool(valid[t,c]),
            first_day_prior_rule_raw_no_touch=bool(len(order_set) and not len(fill_set)
                                                  and np.isfinite(low)
                                                  and low > order_set.limit_price.max()+TOUCH_EPS),
            first_day_model_fill_ticket_ids="|".join(fill_set.sort_values("event_time").ticket_id.astype(str)) or UNKNOWN,
        )
        seen_days.append(selected)
    events = pd.DataFrame(seen_days).sort_values(["date", "code"])
    membership = events[["date", "code", "first_signal_date", "first_day_order_tickets",
                         "first_day_fill_tickets", "first_day_prior_rule_raw_no_touch"]]
    prior = read(PRIOR / "ENTRY_TARGETS.csv.gz")
    prior = prior.loc[prior.candidate_account.eq("C_011")]
    check = membership.merge(prior, on=["date", "code", "first_signal_date"], how="outer",
                             validate="one_to_one", indicator=True)
    assert check._merge.eq("both").all()
    assert check.first_day_order_tickets.gt(0).eq(check.placed).all()
    assert check.first_day_fill_tickets.gt(0).eq(check.filled).all()
    assert check.first_day_prior_rule_raw_no_touch.eq(check.execution_evidence.eq("NO_DAILY_LIMIT_TOUCH")).all()
    placed = int(events.first_day_order_tickets.gt(0).sum())
    model_filled = int(events.first_day_fill_tickets.gt(0).sum())
    prior_no_touch = int(events.first_day_prior_rule_raw_no_touch.sum())
    assert (len(events), placed, model_filled, prior_no_touch) == (4291, 3839, 253, 3397)
    assert events.groupby("date").size().reindex(state.index, fill_value=0).eq(state.new_targets).all()

    spells = []
    for (code, signal), g in events.groupby(["code", "first_signal_date"], sort=False):
        first = g.iloc[0].to_dict()
        start = first.pop("date")
        t, c = day_index[start], code_index[code]
        ordered = g[g.first_day_order_tickets.gt(0)]
        execution = g[g.first_day_fill_tickets.gt(0)]
        first_order = ordered.iloc[0] if len(ordered) else None
        first_fill = execution.iloc[0] if len(execution) else None
        order_day = first_order.date if first_order is not None else None
        fill_day = first_fill.date if first_fill is not None else None
        rank = int(first["selected_rank"])
        assert 1 <= rank <= 15
        market = {-1: UNKNOWN, 0: "NORMAL", 1: "PRESSURE"}[int(state.loc[start, "market"])]
        amount = liquidity_value(panel, normal_action, t, c)
        liquidity = UNKNOWN if not np.isfinite(amount) else "GE_20M" if amount >= 20_000_000 else "LT_20M"
        assert g.first_eligible_session.nunique() == 1
        def lag(day):
            return day_index[day] - t if day is not None else np.nan

        first.pop("earliest_event")
        first.pop("fill_vwap")
        first.update(
            opportunity_id=f"{code}:{signal}", year=int(start[:4]),
            first_selected_date=start, last_selected_date=g.iloc[-1].date, selected_sessions=len(g),
            issued_sessions=len(ordered), filled_sessions=len(execution), market=market,
            rank_group=("1-5", "6-10", "11-15")[(rank-1)//5], prior20_median_turnover_twd=amount,
            liquidity_group=liquidity, first_order_date=order_day, first_fill_date=fill_day,
            first_order_day_class=first_order.classification if first_order is not None else UNKNOWN,
            first_order_day_tickets=first_order.first_day_tickets if first_order is not None else "[]",
            first_fill_ticket_ids=first_fill.first_day_model_fill_ticket_ids if first_fill is not None else UNKNOWN,
            first_fill_event_time=first_fill.earliest_event if first_fill is not None else np.nan,
            first_fill_modeled_vwap=first_fill.fill_vwap if first_fill is not None else np.nan,
            first_fill_modeled_vwap_relative_to_selected_open=(
                first_fill.fill_vwap / first["first_day_panel_open"] - 1
                if first_fill is not None and valid[t,c] else np.nan
            ),
            signal_to_selected_sessions=t-day_index[signal],
            eligibility_to_selected_sessions=t-day_index[first["first_eligible_session"]],
            selection_to_order_sessions=lag(order_day), selection_to_fill_sessions=lag(fill_day),
            signal_to_fill_sessions=day_index[fill_day]-day_index[signal] if fill_day else np.nan,
            order_to_fill_sessions=lag(fill_day)-lag(order_day),
            later_model_fill=bool(fill_day and fill_day > start),
            slot_ceiling=int(state.loc[start, "expected_slots"]), slots_occupied=int(state.loc[start, "preexisting_slots"]),
            confirmed_buying_power_preopen=float(state.loc[start, "confirmed_before"]),
            first_day_no_ticket_stage=(UNKNOWN if first["first_day_order_tickets"]
                                      else "AFTER_PLANNER_NO_TICKET" if first["planner_intent"]
                                      else "NO_PLANNER_INTENT_CAUSE_UNKNOWN"),
        )
        for h in HORIZONS:
            first[f"end_session_{h}"] = dates[t+h] if t+h < len(dates) else UNKNOWN
            for label, j in (("stock", c), ("benchmark", benchmark)):
                raw, net, status = window_return(
                    quotes[0][:, j], quotes[1][:, j], valid[:, j], normal_action[:, j], t, h, TAX[label],
                )
                first[f"{label}_raw_{h}"], first[f"{label}_net_{h}"], first[f"{label}_status_{h}"] = raw, net, status
            first[f"excess_net_{h}"] = first[f"stock_net_{h}"] - first[f"benchmark_net_{h}"]
        spells.append(first)
    result = pd.DataFrame(spells)
    prior_spells = read(PRIOR / "ENTRY_SPELLS.csv.gz")
    prior_spells = prior_spells.loc[prior_spells.candidate_account.eq("C_011")]
    prior_spells = prior_spells.sort_values(["code", "first_signal_date"]).set_index(["code", "first_signal_date"])
    reference = result.sort_values(["code", "first_signal_date"]).set_index(["code", "first_signal_date"])
    assert prior_spells.index.equals(reference.index)
    for old, new in (("first_selected", "first_selected_date"), ("first_order", "first_order_date"),
                     ("first_fill", "first_fill_date"), ("signals", "selected_sessions")):
        assert prior_spells[old].fillna(UNKNOWN).equals(reference[new].fillna(UNKNOWN))
    assert len(result) == 644
    reconciliation = {
        "selection_stock_days": len(events), "issued_stock_days": placed, "model_filled_stock_days": model_filled,
        "prior_rule_daily_low_no_touch_stock_days": prior_no_touch, "deduplicated_spells": len(result),
        "day_class_counts": dict(Counter(events.classification)), "first_day_class_counts": dict(Counter(result.classification)),
        "spells_later_filled": int(result.later_model_fill.sum()),
        "spells_any_fill": int(result.first_fill_date.notna().sum()),
        "source_prior_target_and_spell_tables_exact": True,
    }
    return result, reconciliation


def weighted_distribution(values, weights=None):
    values = np.asarray(values, dtype=float)
    keys = ("mean", "median", "p05", "win_rate")
    if not len(values):
        return dict.fromkeys(keys, np.nan)
    if weights is None:
        return dict(mean=float(values.mean()), median=float(np.median(values)),
                    p05=float(np.quantile(values, .05)), win_rate=float((values > 0).mean()))
    weights = np.asarray(weights, dtype=float)
    assert np.isfinite(values).all() and np.isfinite(weights).all() and (weights > 0).all()
    order = np.argsort(values, kind="stable")
    sorted_values, sorted_weights = values[order], weights[order]
    cumulative = sorted_weights.cumsum()
    quantile = lambda p: sorted_values[np.searchsorted(cumulative, p*cumulative[-1])]
    return dict(mean=float(np.average(values, weights=weights)), median=float(quantile(.50)),
                p05=float(quantile(.05)), win_rate=float(np.average(values > 0, weights=weights)))


def summarize_strata(spells):
    output = []
    for key, group in spells.groupby([*STRATA, "classification"], sort=True):
        base = dict(zip([*STRATA, "classification"], key))
        for h in HORIZONS:
            paired = group[group[f"excess_net_{h}"].notna()]
            row = dict(**base, horizon=h, n=len(group), matched_0050_known=len(paired),
                       matched_0050_missing=len(group)-len(paired),
                       later_model_fills=int(group.later_model_fill.sum()))
            for metric in ("stock_raw", "stock_net", "benchmark_raw", "benchmark_net", "excess_net"):
                v = group[f"{metric}_{h}"].dropna()
                row[f"{metric}_known"] = len(v)
                row.update({f"{metric}_{name}": value for name, value in weighted_distribution(v).items()})
            for label in ("stock", "benchmark"):
                statuses = group[f"{label}_status_{h}"]
                row.update({f"{label}_{reason.lower()}": int(statuses.eq(reason).sum()) for reason in MISSING})
            output.append(row)
    return pd.DataFrame(output)


def compare_strata(spells):
    rows = []
    periods = [("2017-2021", 2017, 2021), ("2022-2025", 2022, 2025), ("2017-2025", 2017, 2025)]
    periods += [(str(y), y, y) for y in range(2017, 2026)]
    for label, lo, hi in periods:
        period = spells[spells.year.between(lo, hi)]
        known_keys = period[STRATA].ne(UNKNOWN).all(axis=1)
        for h in HORIZONS:
            metric_columns = [f"{name}_{h}" for name in ("stock_raw", "stock_net", "benchmark_raw", "benchmark_net", "excess_net")]
            for group in GROUPS[1:]:
                reference = period[period.classification.eq("MODEL_FILL")]
                cohort = period[period.classification.eq(group)]
                r = reference[known_keys.loc[reference.index] & reference[metric_columns[-1]].notna()]
                c = cohort[known_keys.loc[cohort.index] & cohort[metric_columns[-1]].notna()]
                base = dict(period=label, horizon=h, cohort=group, reference="MODEL_FILL",
                            cohort_all_spells=len(cohort), reference_all_spells=len(reference),
                            cohort_missing_paired_prices=int(cohort[metric_columns[-1]].isna().sum()),
                            reference_missing_paired_prices=int(reference[metric_columns[-1]].isna().sum()),
                            cohort_unknown_stratum=int((~known_keys.loc[cohort.index]).sum()),
                            reference_unknown_stratum=int((~known_keys.loc[reference.index]).sum()),
                            cohort_eligible_known=len(c), reference_eligible_known=len(r))
                c_idx = {key: g for key, g in c.groupby(STRATA, sort=True)}
                chunks = []
                for key, ref in r.groupby(STRATA, sort=True):
                    if key in c_idx:
                        alternative = c_idx[key]
                        chunks.append((alternative, ref, min(len(alternative), len(ref))))
                row = dict(**base, common_strata=len(chunks), matched_weight=sum(w for _, _, w in chunks),
                           cohort_observations=sum(len(a) for a, _, _ in chunks),
                           reference_observations=sum(len(r) for _, r, _ in chunks))
                for metric, col in zip(("stock_raw", "stock_net", "benchmark_raw", "benchmark_net", "excess_net"), metric_columns):
                    a_values = [value for a, _, _ in chunks for value in a[col]]
                    r_values = [value for _, r, _ in chunks for value in r[col]]
                    a_weights = [w/len(a) for a, _, w in chunks for _ in range(len(a))]
                    r_weights = [w/len(r) for _, r, w in chunks for _ in range(len(r))]
                    alt, ref = weighted_distribution(a_values, a_weights), weighted_distribution(r_values, r_weights)
                    for stat in alt:
                        row[f"cohort_{metric}_{stat}"] = alt[stat]
                        row[f"reference_{metric}_{stat}"] = ref[stat]
                        row[f"cohort_minus_reference_{metric}_{stat}"] = alt[stat] - ref[stat]
                rows.append(row)
    return pd.DataFrame(rows)


def main():
    hashes = verify_sources()
    with np.load(PANEL, allow_pickle=False) as data:
        panel = {k: data[k] for k in ("dates", "codes", "open", "high", "low", "close", "volume", "actions")}
    tables = [read(WALLET / name) for name in ("stable_targets.csv", "stable_state.csv", "orders.csv.gz",
                                              "fills.csv.gz", "preopen_capacity.csv")]
    assert all(frame.date.between("2017-01-03", "2025-12-31").all() for frame in tables)
    assert read(WALLET / "daily_account.csv").date.tolist() == panel["dates"].astype(str).tolist()
    spells, counts = build_rows(*tables, panel)
    strata, comparison = summarize_strata(spells), compare_strata(spells)
    for h in HORIZONS:
        assert strata[strata.horizon.eq(h)].n.sum() == len(spells)
        assert int(spells[f"excess_net_{h}"].notna().sum()) == strata[strata.horizon.eq(h)].matched_0050_known.sum()
    outputs = {"OPPORTUNITIES.csv.gz": spells, "OPPORTUNITY_STRATA.csv": strata,
               "OPPORTUNITY_COMPARISON.csv": comparison}
    for name, frame in outputs.items():
        compression = {"method": "gzip", "mtime": 0} if name.endswith(".gz") else None
        with (OUT / name).open("wb") as handle:
            frame.to_csv(handle, compression=compression, index=False, lineterminator="\n", na_rep=UNKNOWN)

    audit = {
        "status": "PASS_SAVED_OPPORTUNITY_DIAGNOSTIC_NOT_ACCOUNT_REPLAY",
        "prior_C_011_result_sha256": ACCOUNT_RESULT,
        "source_sha256": hashes, "output_sha256": {name: digest(OUT/name) for name in outputs},
        "calendar": {"first": str(panel["dates"][0]), "last": str(panel["dates"][-1]), "sessions": len(panel["dates"])},
        "holdout_2026": "SEALED",
        "counts": counts,
        "missing_and_known": {
            str(h): {label: dict(Counter(spells[f"{label}_status_{h}"])) for label in TAX}
            for h in HORIZONS
        },
        "diagnostic_rules": {
            "opportunity": "Group saved zero-holding selections by code and first_signal_date. Count later fills only on linked selected dates in that original spell.",
            "timing": "All groups and 0050 start at the first selected session open. H is the Hth subsequent trading-session close. The modeled fill price does not set the anchor.",
            "eligibility": "Source C/011 first model eligibility and rank. Full-listing PIT admission and stale or missing stock-specific funding, slot and suspension reasons stay UNKNOWN.",
            "validity": "Require coherent positive OHLC and positive volume throughout the inclusive window. Any model action factor change or unknown factor disqualifies the inclusive window, including time T. Invalid windows and end truncation stay UNKNOWN.",
            "touch": "For each issued ticket compare whole-day raw daily low and raw low times 1.001 with the absolute limit. A missed lower bound rules out the given quote proxy. A touch cannot establish time-of-day access or queue execution. Native model fills are explicit records.",
            "capacity": "Preopen truncation uses saved per-code capacity status and quantities. Post-placement rejection and partial volume use native ticket states. UNKNOWN_PRIOR_VOLUME records missing evidence.",
            "liquidity": "Median prior 20 completed session raw close times share volume, excluding windows with any unusable price/volume or model rights change, consistent with predecessor C/L price-feature source.",
            "fees": "Both sides use proportional commission 0.1425 percent, with sales tax 0.30 percent stocks or 0.10 percent 0050. These are diagnostic returns without minimum ticket fees, slippage, capacity, or allocation.",
            "matching": "Common known year/market/rank/liquidity strata require both stock and simultaneous 0050 labels known for the given horizon. Each cohort receives equal total weight min(known cohort N, known model-filled N) within each stratum. Weighted median and 5 percent use inverse empirical CDF. Missingness is counted before exclusions. Comparisons including the UNKNOWN classification are descriptive.",
            "interpretation": "Selected stock price paths and retrospective fill classes are descriptive. Account NAV and causal strategy comparisons require the independent continuous accounts.",
        },
    }
    (OUT / "OPPORTUNITY_AUDIT.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2)+"\n", encoding="utf-8", newline="\n",
    )
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
