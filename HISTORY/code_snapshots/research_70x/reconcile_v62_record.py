"""Read existing V62 ledgers only; record comparability evidence, no replay."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parent
OLD = Path(r"C:\Users\User\Desktop\OPEN_AI\TW_Stock")
SOURCE = OLD / "DATA/derived/job45_execution_efficiency_20261005/r5_held_routine_normal10"
paths = {name: SOURCE / name for name in ("summary.csv", "daily.csv.gz", "actions.csv.gz")}
summary = pd.read_csv(paths["summary.csv"]).iloc[0]
daily = pd.read_csv(paths["daily.csv.gz"])
actions = pd.read_csv(paths["actions.csv.gz"], dtype={"code": str})
assert len(daily) == 2194
assert daily.date.iloc[0] == "2017-01-03" and daily.date.iloc[-1] == "2025-12-31"
assert abs(float(daily.nav.iloc[-1]) - float(summary.terminal_wealth)) < .01
missing_side = actions.direction.isna()
assert actions.loc[missing_side, "reason"].eq("EXIT").all()
assert (actions.loc[missing_side, "quantity"] > 0).all()
actions.loc[missing_side, "direction"] = "SELL"
assert actions.direction.isin(["BUY", "SELL"]).all()
assert (actions.notional > 0).all()
grouped = actions[["execution_date", "code", "direction"]].drop_duplicates().groupby("execution_date").size()
distinct = actions.groupby("execution_date").code.nunique()
max_day = str(grouped.idxmax())
example = actions.loc[actions.execution_date.eq(max_day)]
evidence = {
    "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    "scope": "Read existing source ledger; did not run or modify old programs, data, Git, or any frozen strategy",
    "source_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths.values()},
    "reported_asset_multiple": float(summary.terminal_wealth) / 1000000,
    "daily_asset_multiple": float(daily.nav.iloc[-1]) / float(daily.nav.iloc[0]),
    "cash_injections_sum": float(daily.cash_injections.sum()),
    "summary_terminal_matches_daily": True,
    "sessions": len(daily),
    "formal_actions_reported": int(summary.actions),
    "action_source_rows_including_native_exit_lots": len(actions),
    "native_exit_lot_rows_mapped_to_sell": int(missing_side.sum()),
    "max_daily_code_direction_groups": int(grouped.max()),
    "days_code_direction_groups_exceed15": int((grouped > 15).sum()),
    "max_daily_distinct_codes": int(distinct.max()),
    "days_distinct_codes_exceed15": int((distinct > 15).sum()),
    "max_day_example": {
        "execution_date": max_day,
        "rows": len(example),
        "distinct_codes": int(example.code.nunique()),
        "buys": int(example.direction.eq("BUY").sum()),
        "sells": int(example.direction.eq("SELL").sum()),
        "codes": sorted(example.code.tolist()),
    },
    "single_holding_stock_fraction_over99pct_days": int(((daily.holdings == 1) & (daily.stock_fraction > .99)).sum()),
    "last_day_holding_count": int(daily.holdings.iloc[-1]),
    "last_day_stock_fraction": float(daily.stock_fraction.iloc[-1]),
    "old_execution_semantics": "Read inherited execution code uses execution-day opening valuation for NAV, sizing and held-routine gate; exact historical program publication identity remains unverified",
    "diagnostic_30_38_is_not_same_method_replay": True,
    "new_candidate_32_98_is_not_same_method_replay": True,
    "new_numerical_concentration_gates_were_researcher_defined_not_user_exact_thresholds": True,
    "cannot_assign_the_74_to_30_gap_to_one_cause_without_controlled_replays": True,
    "does_not_establish_fabrication_or_arithmetic_error": True,
    "conclusion": "74.44x exists and its recorded NAV arithmetic agrees, but its observed transaction sequence cannot be directly claimed to satisfy a 15-total-daily-order protocol; these findings do not quantify a corrected V62 return",
}
(OUT / "V62_COMPARISON_CLARIFICATION.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: evidence[key] for key in ("daily_asset_multiple", "cash_injections_sum", "max_daily_code_direction_groups", "days_code_direction_groups_exceed15", "max_day_example", "single_holding_stock_fraction_over99pct_days")}, ensure_ascii=False))
