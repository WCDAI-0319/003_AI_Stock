"""Analyze the 2017–2025 modeled 193 entry funnel from one account's saved ledgers.

The recorded positive target while flat identifies an observed opportunity. All
inputs must be historical only. Supply daily_account.csv for a complete session
axis and an episodes file produced from the same run for closed-position metrics.
"""

from argparse import ArgumentParser
from collections import defaultdict
from datetime import date
from pathlib import Path
import json
import math

import pandas as pd


UNKNOWN = "UNKNOWN"
FIRST_DAY, LAST_DAY = "2017-01-01", "2025-12-31"
FLAT_TOLERANCE = 1e-10
FEATURES = ("price_known", "rally", "weak", "market_down")
CONSTRAINTS = ("funding_blocked", "slot_blocked", "ticket_blocked", "limit_not_touched")
SIGNAL_COLUMNS = ("date", "code", "prior_units", "target_weight", *FEATURES)
EVENT_COLUMNS = ("date", "code", "side", "ticket_id")
EPISODE_COLUMNS = ("code", "start_date", "status", "buy_cost", "sell_proceeds")
DETAIL_COLUMNS = (
    "opportunity_id", "code", "year", "first_target_date", "first_target_decision_date",
    "last_target_date", "target_sessions", "left_boundary", "end_reason", "right_censored",
    "first_raw_signal_date", "first_pit_eligible_date", "point_in_time_rank",
    "first_observed_positive_core_date", "first_observed_positive_core_session",
    "first_planner_eligible_date", "earliest_observed_planner_eligible_date", "planner_buy_rank",
    "first_order_date", "first_order_signal_date", "first_fill_date", "first_fill_order_date",
    "first_fill_ticket", "first_observed_buy_fill_date", "last_order_date", "first_target_to_order_sessions",
    "first_target_to_fill_sessions", "first_order_to_fill_sessions",
    "raw_signal_to_pit_eligible_calendar_days", "raw_signal_to_order_calendar_days",
    "raw_signal_to_fill_calendar_days", "pit_eligible_to_order_calendar_days",
    "pit_eligible_to_fill_calendar_days", "planner_eligible_to_order_sessions",
    "planner_eligible_to_fill_sessions", "delay", "outcome",
    "order_tickets", "unfilled_order_tickets", "partially_filled_order_tickets", "buy_fill_events",
    "buy_fill_events_from_earlier_orders",
    "first_order_native_statuses", "unfilled_native_statuses", "first_target_constraint_reason",
    "observed_constraint_reasons", *FEATURES, *(f"fill_{name}" for name in FEATURES),
    *(f"{name}_any" for name in CONSTRAINTS),
    "episode_match", "episode_id", "episode_status", "episode_net_profit", "episode_net_return",
)
SUMMARY_COLUMNS = (
    "opportunities", "right_censored", "ordered_opportunities", "filled_opportunities",
    "no_order", "ordered_unfilled", "entry_filled_from_earlier_order", "filled_without_recorded_order", "order_tickets",
    "unfilled_order_tickets", "partially_filled_order_tickets", "fill_rate",
    "raw_signal_date_known", "pit_eligible_date_known", "pit_rank_known",
    "planner_eligible_date_known", "funding_blocked_spells", "funding_unknown_spells",
    "paired_episodes", "closed_episodes", "open_episodes", "known_closed_episodes",
    "wins", "losses", "breakeven", "net_win_rate", "net_return_mean", "net_return_median",
    "net_return_p05", "net_return_p95", "net_profit_mean", "mean_win_return",
    "mean_loss_return", "return_payoff", "big_winners_ge100pct", "big_winner_net_profit",
    "big_winner_share_of_positive_pnl",
)


def value(row, field):
    raw = row.get(field, "")
    if pd.isna(raw) or str(raw).strip().upper() in {"", UNKNOWN, "NA", "N/A", "NAN", "<NA>"}:
        return UNKNOWN
    return str(raw).strip()


def number(row, field):
    raw = value(row, field)
    if raw == UNKNOWN:
        return None
    result = float(raw)
    if not math.isfinite(result):
        raise ValueError(f"Non-finite {field}: {raw}")
    return result


def boolean(row, field):
    raw = value(row, field).upper()
    if raw == UNKNOWN:
        return UNKNOWN
    if raw in {"1", "1.0", "TRUE"}:
        return "TRUE"
    if raw in {"0", "0.0", "FALSE"}:
        return "FALSE"
    raise ValueError(f"Invalid {field}: {raw}")


def observed_date(raw, field):
    if raw == UNKNOWN:
        return raw
    if date.fromisoformat(raw).isoformat() != raw or not FIRST_DAY <= raw <= LAST_DAY:
        raise ValueError(f"{field} outside the historical ISO-date range: {raw}")
    return raw


def prior_date(row, field, day):
    raw = observed_date(value(row, field), field)
    if raw != UNKNOWN and raw > day:
        raise ValueError(f"{field} {raw} follows execution session {day}")
    return raw


def records(frame, required, table):
    missing = set(required) - set(frame.columns)
    if missing:
        raise ValueError(f"{table} is missing columns: {', '.join(sorted(missing))}")
    return frame.to_dict("records")


def validate_session(day, axis):
    observed_date(day, "execution date")
    if day not in axis:
        raise ValueError(f"Execution date {day} is absent from the session axis")


def observed_or(values):
    if "TRUE" in values:
        return "TRUE"
    if values and all(item == "FALSE" for item in values):
        return "FALSE"
    return UNKNOWN


def signal_rows(signals, axis):
    rows = {}
    for row in records(signals, SIGNAL_COLUMNS, "signal_state"):
        day, code = value(row, "date"), value(row, "code")
        validate_session(day, axis)
        key = (day, code)
        if code == UNKNOWN or key in rows:
            raise ValueError(f"Missing or duplicated signal_state code on {day}: {code}")
        for name in (*FEATURES, *CONSTRAINTS, "execution_eligible"):
            row[name] = boolean(row, name)
        for name in ("decision_date", "first_raw_signal_date", "first_pit_eligible_date", "first_eligible_date"):
            row[name] = prior_date(row, name, day)
        for name in ("prior_units", "target_weight", "native_core_weight"):
            row[name] = number(row, name)
        rows[key] = row
    return rows


def buy_events(frame, axis, table):
    buckets = defaultdict(list)
    keys = set()
    for row in records(frame, EVENT_COLUMNS, table):
        day, code, side, ticket = (value(row, key) for key in EVENT_COLUMNS)
        validate_session(day, axis)
        if code == UNKNOWN or ticket == UNKNOWN or side not in {"BUY", "SELL"}:
            raise ValueError(f"Missing {table} event identity on {day}: {code}, {side}, {ticket}")
        if side != "BUY":
            continue
        key = (day, code, ticket)
        if table == "orders" and key in keys:
            raise ValueError(f"Duplicate BUY order ticket: {key}")
        keys.add(key)
        row["event_key"] = key
        row["code"], row["date"], row["ticket_id"] = code, day, ticket
        row["signal_date"] = prior_date(row, "signal_date", day)
        if table == "fills":
            order_day = prior_date(row, "order_date", day)
            row["order_key"] = (day if order_day == UNKNOWN else order_day, code, ticket)
            validate_session(row["order_key"][0], axis)
            row["native_event_time"] = number(row, "event_time")
        buckets[(day, code)].append(row)
    if table == "fills":
        for events in buckets.values():
            if all(event["native_event_time"] is not None for event in events):
                events.sort(key=lambda event: event["native_event_time"])
    return buckets, keys


def sessions_between(start, end, axis):
    if start in axis and end in axis:
        return axis[end] - axis[start]
    return None


def calendar_days_between(start, end):
    if start == UNKNOWN or end == UNKNOWN:
        return None
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def target_rows_are_eligible(row):
    units, target = row["prior_units"], row["target_weight"]
    return units is not None and abs(units) <= FLAT_TOLERANCE and target is not None and target > 0


def opportunity_detail(spell, orders_by_day, fills_by_day, order_keys, axis, following):
    code = spell[0]["code"]
    start, finish = spell[0]["date"], spell[-1]["date"]
    orders = [event for row in spell for event in orders_by_day[(row["date"], code)]]
    observed_fills = [event for row in spell for event in fills_by_day[(row["date"], code)]]
    earlier_fills = [event for event in observed_fills if event["order_key"][0] < start]
    entry_from_earlier_order = bool(observed_fills) and observed_fills[0]["order_key"][0] < start
    fills = [] if entry_from_earlier_order else [event for event in observed_fills if event["order_key"][0] >= start]
    first_order = orders[0] if orders else {}
    first_fill = fills[0] if fills else {}
    fill_state = spell[-1] if fills else {}
    order_day, fill_day = value(first_order, "date"), value(first_fill, "date")
    linked_order = first_fill.get("order_key")
    order_day_for_fill = linked_order[0] if linked_order in order_keys else UNKNOWN
    target_to_fill = sessions_between(start, fill_day, axis)

    amounts_by_order = defaultdict(list)
    for event in observed_fills:
        amounts_by_order[event["order_key"]].append(number(event, "quantity"))
    unfilled_orders = [event for event in orders if event["event_key"] not in amounts_by_order]
    partial_orders = 0
    for order in orders:
        requested = number(order, "quantity")
        amounts = amounts_by_order[order["event_key"]]
        observed_partial = value(order, "status").upper() in {"PARTIAL", "PARTIALLY_FILLED"}
        measured_partial = (
            bool(amounts) and requested is not None and None not in amounts
            and sum(amounts) < requested - FLAT_TOLERANCE
        )
        if amounts and (observed_partial or measured_partial):
            partial_orders += 1

    statuses = {value(event, "status").upper() for event in unfilled_orders}
    reasons = {value(row, "constraint_reason").upper() for row in spell}
    flags = {name: observed_or([row[name] for row in spell]) for name in CONSTRAINTS}
    for flag, reason in {
        "funding_blocked": "CONFIRMED_BUYING_POWER", "slot_blocked": "POSITION_SLOT_CAP",
        "ticket_blocked": "DAILY_TICKET_CAP", "limit_not_touched": "LIMIT_NOT_TOUCHED",
    }.items():
        if reason in reasons or (flag == "limit_not_touched" and reason in statuses):
            flags[flag] = "TRUE"

    first = spell[0]
    raw_signal, pit_eligible = first["first_raw_signal_date"], first["first_pit_eligible_date"]
    core = next((row for row in spell if row["native_core_weight"] is not None and row["native_core_weight"] > 0), {})
    earliest_planner = UNKNOWN
    planner_eligible = first["first_eligible_date"]
    eligibility_prior_known = True
    for row in spell:
        evidence = row["execution_eligible"]
        if evidence == "TRUE":
            earliest_planner = row["date"]
            if planner_eligible == UNKNOWN and eligibility_prior_known:
                planner_eligible = earliest_planner
            break
        if evidence == UNKNOWN:
            eligibility_prior_known = False

    if fills:
        outcome, end_reason = ("FILLED" if orders else "FILLED_NO_RECORDED_ORDER"), "BUY_FILL"
    elif orders:
        outcome, end_reason = "ORDERED_UNFILLED", following
    else:
        outcome, end_reason = "NO_ORDER", following
    if entry_from_earlier_order:
        outcome = end_reason = "ENTRY_FILLED_FROM_EARLIER_ORDER"

    return {
        "code": code, "year": int(start[:4]), "first_target_date": start,
        "first_target_decision_date": first["decision_date"], "last_target_date": finish,
        "target_sessions": len(spell), "left_boundary": axis[start] == 0,
        "end_reason": end_reason, "right_censored": end_reason == "SAMPLE_END",
        "first_raw_signal_date": raw_signal, "first_pit_eligible_date": pit_eligible,
        "point_in_time_rank": value(first, "point_in_time_rank"),
        "first_observed_positive_core_date": value(core, "decision_date"),
        "first_observed_positive_core_session": value(core, "date"),
        "first_planner_eligible_date": planner_eligible,
        "earliest_observed_planner_eligible_date": earliest_planner,
        "planner_buy_rank": value(first, "planner_buy_rank"),
        "first_order_date": order_day, "first_order_signal_date": value(first_order, "signal_date"),
        "first_fill_date": fill_day, "first_fill_order_date": order_day_for_fill,
        "first_fill_ticket": value(first_fill, "ticket_id"),
        "first_observed_buy_fill_date": value(observed_fills[0], "date") if observed_fills else UNKNOWN,
        "last_order_date": value(orders[-1], "date") if orders else UNKNOWN,
        "first_target_to_order_sessions": sessions_between(start, order_day, axis),
        "first_target_to_fill_sessions": target_to_fill,
        "first_order_to_fill_sessions": sessions_between(order_day, fill_day, axis),
        "raw_signal_to_pit_eligible_calendar_days": calendar_days_between(raw_signal, pit_eligible),
        "raw_signal_to_order_calendar_days": calendar_days_between(raw_signal, order_day),
        "raw_signal_to_fill_calendar_days": calendar_days_between(raw_signal, fill_day),
        "pit_eligible_to_order_calendar_days": calendar_days_between(pit_eligible, order_day),
        "pit_eligible_to_fill_calendar_days": calendar_days_between(pit_eligible, fill_day),
        "planner_eligible_to_order_sessions": sessions_between(planner_eligible, order_day, axis),
        "planner_eligible_to_fill_sessions": sessions_between(planner_eligible, fill_day, axis),
        "delay": UNKNOWN if target_to_fill is None else "0" if target_to_fill == 0 else "1–2" if target_to_fill <= 2 else "3+",
        "outcome": outcome, "order_tickets": len(orders),
        "unfilled_order_tickets": len(unfilled_orders), "partially_filled_order_tickets": partial_orders,
        "buy_fill_events": len(fills),
        "buy_fill_events_from_earlier_orders": len(earlier_fills),
        "first_order_native_statuses": "|".join(sorted({value(event, "status") for event in orders if event["date"] == order_day})) or UNKNOWN,
        "unfilled_native_statuses": "|".join(sorted(statuses)) or UNKNOWN,
        "first_target_constraint_reason": value(first, "constraint_reason"),
        "observed_constraint_reasons": "|".join(sorted(reasons)) or UNKNOWN,
        **{name: first[name] for name in FEATURES},
        **{f"fill_{name}": value(fill_state, name) for name in FEATURES},
        **{f"{name}_any": flag for name, flag in flags.items()},
        "episode_match": UNKNOWN, "episode_id": UNKNOWN, "episode_status": UNKNOWN,
        "episode_net_profit": None, "episode_net_return": None,
    }


def build_spells(rows, orders, fills, order_keys, axis):
    by_code = defaultdict(list)
    for (day, code), row in sorted(rows.items()):
        row["date"], row["code"] = day, code
        by_code[code].append(row)
    opportunities = []
    covered = set()
    for code, history in by_code.items():
        spell = []
        for row in history:
            day = row["date"]
            if spell and axis[day] - axis[spell[-1]["date"]] != 1:
                opportunities.append(opportunity_detail(spell, orders, fills, order_keys, axis, "STATE_GAP"))
                spell = []
            if target_rows_are_eligible(row):
                spell.append(row)
                covered.add((day, code))
                if fills[(day, code)]:
                    opportunities.append(opportunity_detail(spell, orders, fills, order_keys, axis, "BUY_FILL"))
                    spell = []
            elif spell:
                unknown = row["prior_units"] is None or row["target_weight"] is None
                reason = "UNKNOWN_STATE" if unknown else "TARGET_ENDED_OR_HELD"
                opportunities.append(opportunity_detail(spell, orders, fills, order_keys, axis, reason))
                spell = []
        if spell:
            reason = "SAMPLE_END" if axis[spell[-1]["date"]] == len(axis) - 1 else "STATE_GAP"
            opportunities.append(opportunity_detail(spell, orders, fills, order_keys, axis, reason))
    opportunities.sort(key=lambda row: (row["first_target_date"], row["code"]))
    for i, row in enumerate(opportunities, start=1):
        row["opportunity_id"] = i
    return opportunities, covered


def match_episodes(opportunities, episodes, axis):
    grouped = defaultdict(list)
    for row in records(episodes, EPISODE_COLUMNS, "position episodes"):
        day, code = value(row, "start_date"), value(row, "code")
        validate_session(day, axis)
        status = value(row, "status").upper()
        if code == UNKNOWN or status not in {"OPEN", "CLOSED"}:
            raise ValueError(f"Missing or invalid position episode: {code}, {day}, {status}")
        end = observed_date(value(row, "end_date"), "episode end")
        if end != UNKNOWN and end < day:
            raise ValueError(f"Episode ends before it starts: {code}, {day}, {end}")
        row["match_status"] = "NO_PAIRED_BUY_FILL"
        grouped[(day, code)].append(row)

    for row in opportunities:
        if row["first_fill_date"] == UNKNOWN:
            continue
        group = grouped.get((row["first_fill_date"], row["code"]), [])
        ticket_matches = [
            item for item in group
            if value(item, "entry_ticket") == row["first_fill_ticket"]
            and item["match_status"] != "MATCHED"
        ]
        if len(ticket_matches) == 1:
            matched = ticket_matches[0]
        elif len(group) == 1 and value(group[0], "entry_ticket") == UNKNOWN and group[0]["match_status"] != "MATCHED":
            matched = group[0]
        else:
            if len(group) > 1:
                for item in group:
                    if item["match_status"] == "NO_PAIRED_BUY_FILL":
                        item["match_status"] = "AMBIGUOUS"
            row["episode_match"] = "AMBIGUOUS" if len(group) > 1 else "NO_MATCH"
            continue
        matched["match_status"] = "MATCHED"
        status = value(matched, "status").upper()
        row.update(episode_match="MATCHED", episode_id=value(matched, "episode_id"), episode_status=status)
        if status == "CLOSED":
            cost, proceeds = number(matched, "buy_cost"), number(matched, "sell_proceeds")
            if cost is not None and cost > 0 and proceeds is not None:
                row["episode_net_profit"] = proceeds - cost
                row["episode_net_return"] = row["episode_net_profit"] / cost

    unmatched = [item for group in grouped.values() for item in group if item["match_status"] != "MATCHED"]
    return pd.DataFrame(unmatched, columns=[*episodes.columns, "match_status"])


def summarize(detail, dimensions):
    rows = []
    for group_key, group in detail.groupby(list(dimensions), sort=True, dropna=False):
        keys = group_key if isinstance(group_key, tuple) else (group_key,)
        returns = pd.to_numeric(group["episode_net_return"]).dropna()
        profits = pd.to_numeric(group.loc[returns.index, "episode_net_profit"])
        wins, losses = returns[returns > 0], returns[returns < 0]
        winners = returns[returns >= 1]
        positive_profit = profits[profits > 0].sum()
        big_profit = profits.loc[winners.index].sum()
        filled = int(group["first_fill_date"].ne(UNKNOWN).sum())
        rows.append({
            **dict(zip(dimensions, keys)), "opportunities": len(group),
            "right_censored": int(group["right_censored"].sum()),
            "ordered_opportunities": int(group["first_order_date"].ne(UNKNOWN).sum()),
            "filled_opportunities": filled, "no_order": int(group["outcome"].eq("NO_ORDER").sum()),
            "ordered_unfilled": int(group["outcome"].eq("ORDERED_UNFILLED").sum()),
            "entry_filled_from_earlier_order": int(group["outcome"].eq("ENTRY_FILLED_FROM_EARLIER_ORDER").sum()),
            "filled_without_recorded_order": int(group["outcome"].eq("FILLED_NO_RECORDED_ORDER").sum()),
            **{name: int(group[name].sum()) for name in (
                "order_tickets", "unfilled_order_tickets", "partially_filled_order_tickets",
            )},
            "fill_rate": filled / len(group),
            "raw_signal_date_known": int(group["first_raw_signal_date"].ne(UNKNOWN).sum()),
            "pit_eligible_date_known": int(group["first_pit_eligible_date"].ne(UNKNOWN).sum()),
            "pit_rank_known": int(group["point_in_time_rank"].ne(UNKNOWN).sum()),
            "planner_eligible_date_known": int(group["first_planner_eligible_date"].ne(UNKNOWN).sum()),
            "funding_blocked_spells": int(group["funding_blocked_any"].eq("TRUE").sum()),
            "funding_unknown_spells": int(group["funding_blocked_any"].eq(UNKNOWN).sum()),
            "paired_episodes": int(group["episode_match"].eq("MATCHED").sum()),
            "closed_episodes": int(group["episode_status"].eq("CLOSED").sum()),
            "open_episodes": int(group["episode_status"].eq("OPEN").sum()),
            "known_closed_episodes": len(returns), "wins": len(wins), "losses": len(losses),
            "breakeven": int(returns.eq(0).sum()), "net_win_rate": len(wins) / len(returns) if len(returns) else None,
            "net_return_mean": returns.mean(), "net_return_median": returns.median(),
            "net_return_p05": returns.quantile(.05), "net_return_p95": returns.quantile(.95),
            "net_profit_mean": profits.mean(), "mean_win_return": wins.mean(), "mean_loss_return": losses.mean(),
            "return_payoff": wins.mean() / abs(losses.mean()) if len(wins) and len(losses) else None,
            "big_winners_ge100pct": len(winners), "big_winner_net_profit": big_profit if len(returns) else None,
            "big_winner_share_of_positive_pnl": big_profit / positive_profit if positive_profit > 0 else None,
        })
    return pd.DataFrame(rows, columns=[*dimensions, *SUMMARY_COLUMNS])


def analyze(signals, orders, fills, sessions, episodes=None, *, calendar_source="SUPPLIED"):
    """Pair opportunities to first qualifying BUY fill and same-account episodes."""
    supplied = list(sessions)
    if len(set(supplied)) != len(supplied) or UNKNOWN in supplied:
        raise ValueError("The session axis contains duplicate or missing dates")
    axis = {observed_date(day, "session date"): i for i, day in enumerate(sorted(supplied))}
    rows = signal_rows(signals, axis)
    buy_orders, order_keys = buy_events(orders, axis, "orders")
    buy_fills, _ = buy_events(fills, axis, "fills")
    all_buy_orders = [event for group in buy_orders.values() for event in group]
    all_buy_fills = [event for group in buy_fills.values() for event in group]
    opportunities, covered = build_spells(rows, buy_orders, buy_fills, order_keys, axis)
    unmatched = pd.DataFrame(columns=[*EPISODE_COLUMNS, "match_status"])
    if episodes is not None:
        unmatched = match_episodes(opportunities, episodes, axis)
    detail = pd.DataFrame(opportunities, columns=DETAIL_COLUMNS)
    filled = detail.loc[detail["first_fill_date"].ne(UNKNOWN)].copy()
    filled["year"] = filled["first_fill_date"].str[:4].astype(int)
    fill_groups = summarize(filled, ("year", "fill_rally", "fill_weak", "fill_market_down"))
    evidence = {
        "first_allowed_date": FIRST_DAY, "last_allowed_date": LAST_DAY,
        "calendar_source": calendar_source, "sessions": len(axis), "signal_state_rows": len(rows),
        "opportunities": len(detail), "filled_opportunities": len(filled),
        "no_order_opportunities": int(detail["outcome"].eq("NO_ORDER").sum()),
        "ordered_unfilled_opportunities": int(detail["outcome"].eq("ORDERED_UNFILLED").sum()),
        "opportunities_ended_by_entry_from_earlier_order": int(detail["outcome"].eq("ENTRY_FILLED_FROM_EARLIER_ORDER").sum()),
        "right_censored_opportunities": int(detail["right_censored"].sum()),
        "buy_orders": len(all_buy_orders), "buy_fill_events": len(all_buy_fills),
        "unpaired_buy_orders": sum((event["date"], event["code"]) not in covered for event in all_buy_orders),
        "unpaired_buy_fills": len(all_buy_fills) - int(detail["buy_fill_events"].sum()),
        "buy_fills_from_orders_before_current_spell": int(detail["buy_fill_events_from_earlier_orders"].sum()),
        "buy_fills_without_matching_ticket": sum(event["order_key"] not in order_keys for event in all_buy_fills),
        "episode_source": "CALLER_SUPPLIED_SAME_ACCOUNT" if episodes is not None else UNKNOWN,
        "matched_episodes": int(detail["episode_match"].eq("MATCHED").sum()) if episodes is not None else UNKNOWN,
        "unmatched_episodes": len(unmatched) if episodes is not None else UNKNOWN,
        "definitions": {
            "opportunity": "Consecutive execution sessions with a recorded positive target and flat preopen units. The spell terminates on first BUY fill or loss of continuity.",
            "window": "State gaps break the spell. An outstanding spell at the final session is right censored. Rows starting on the first session are marked left boundary.",
            "target": "The recorded post-controller target is an opportunity proxy. First observed positive native core is measured within the spell. First raw signal and point-in-time rank require their own evidence.",
            "eligibility": "PIT eligibility and planner eligibility are distinct. A daily execution-eligible flag establishes the first planner session only when prior spell observations are known or an explicit first date is supplied.",
            "order": "Order date and order decision signal date retain native meanings. With no explicit fill order_date, ticket matching uses fill date, code and ticket ID. A fill from an order predating the current spell is reported separately.",
            "unfilled": "No matching recorded fill during the spell. Native statuses are preserved. Generic UNFILLED alone gives UNKNOWN for limit touch.",
            "strata": "Opportunity-year and features use first target session. Fill groups use first fill session and its preopen feature flags.",
            "episode": "Realized metrics use uniquely attributable closed episodes from the supplied same-account file. Multiple same-day episodes require a unique entry ticket or remain ambiguous.",
            "return": "Fee-net fully closed episode proceeds less accumulated buy costs, divided by buy costs. Payoff is mean winning return divided by absolute mean losing return. Big winners have at least 100% net return.",
            "post_entry_path": UNKNOWN,
        },
    }
    return {
        "opportunities": detail, "year": summarize(detail, ("year",)),
        "market": summarize(detail, ("year", "rally", "weak", "market_down")),
        "delay": summarize(detail, ("year", "rally", "weak", "delay")),
        "fill_groups": fill_groups, "unmatched_episodes": unmatched, "evidence": evidence,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--episodes", type=Path)
    args = parser.parse_args()

    def read(path):
        return pd.read_csv(path, dtype=str, keep_default_na=False)

    signals = read(args.ledger / "signal_state.csv.gz")
    orders = read(args.ledger / "orders.csv.gz")
    fills = read(args.ledger / "fills.csv.gz")
    daily_path = args.ledger / "daily_account.csv"
    if daily_path.is_file():
        sessions = read(daily_path)["date"].tolist()
        calendar_source = "DAILY_ACCOUNT"
    else:
        sessions = sorted(set(signals["date"]) | set(orders["date"]) | set(fills["date"]))
        calendar_source = "OBSERVED_LEDGER_DATES_INCOMPLETE_COVERAGE_POSSIBLE"
    episodes = read(args.episodes) if args.episodes else None
    out = analyze(signals, orders, fills, sessions, episodes, calendar_source=calendar_source)
    args.output.mkdir(parents=True, exist_ok=True)
    filenames = {
        "opportunities": "entry_funnel.csv.gz",
        "year": "entry_funnel_by_year.csv",
        "market": "entry_funnel_by_market.csv",
        "delay": "entry_funnel_by_delay.csv",
        "fill_groups": "entry_funnel_fill_groups.csv",
        "unmatched_episodes": "entry_funnel_unmatched_episodes.csv.gz",
    }
    for key, name in filenames.items():
        compression = {"method": "gzip", "mtime": 0} if name.endswith(".gz") else None
        with (args.output / name).open("wb") as handle:
            out[key].to_csv(handle, index=False, lineterminator="\n", na_rep=UNKNOWN, compression=compression)
    (args.output / "entry_funnel_evidence.json").write_text(
        json.dumps(out["evidence"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n",
    )


if __name__ == "__main__":
    main()
