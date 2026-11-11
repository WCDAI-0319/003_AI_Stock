"""Continue the saved 193x historical research account on original 2026 inputs."""
import importlib.util
import inspect
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "CODE"), str(ROOT / "tools")]
import target_research_20261026 as t
from baseline160_saved_audit_20261027 import load_saved
from continuation_engine_20261027 import continue_account
from continuation_state_20261027 import p3_endpoint, probe_state

PARENT = "c7c57a57e07f1034009d8d13"
VERSION = "original_A_strong_recycle"


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    out = ROOT / "DATA/local/preopen-us-risk-research-20261110/continuation193"
    assert not out.exists()
    # The saved-account audit normally expects the later 160x recycle module.
    # Permit the older source only if the audit verifies its archived SHA.
    audit = inspect.getsource(load_saved)
    check = "name=='CODE/target_research_20261026.py'"
    assert audit.count(check) == 1
    namespace = dict(load_saved.__globals__)
    exec(audit.replace(check, "name in ('CODE/target_research_20261026.py','CODE/strong_recycle_20261026.py')"), namespace)
    row, prefix, provenance = namespace["load_saved"](PARENT)
    assert row["case"]["version"] == VERSION and row["case"]["bps"] == 35
    config = row["fingerprint"]
    recycle_digest = config["producer_sources"]["CODE/strong_recycle_20261026.py"]
    recycle_source = t.D / "PRODUCER_SOURCE" / f"strong_recycle_20261026_{recycle_digest[:12]}.py"
    assert t.sha(recycle_source) == recycle_digest
    recycle = load_module(recycle_source, "recycle193")

    exp = t.Experiment()
    history, history_targets, _, zero, _, history_features, history_long, history_ids = t.context(exp, VERSION, "historical")
    _, tail_targets, calendar, offset, panel, features, long, ids = t.context(exp, VERSION, "2026")
    n = len(prefix["dates"])
    assert history_ids == config["inputs"] and zero == 0 and offset == n - 1 and n == 2194
    assert str(panel["dates"][-1]) == "2026-10-12" and len(panel["dates"]) - n == 186
    np.testing.assert_array_equal(prefix["dates"], panel["dates"][:n])
    for key, values in history.items():
        np.testing.assert_array_equal(values, panel[key] if key == "codes" else panel[key][:n])
    for key, values in history_features.items():
        np.testing.assert_array_equal(values, features[key][:n])
    for key, values in history_long.items():
        if key == "dates":
            np.testing.assert_array_equal(values, panel["dates"][:n])
        elif key == "codes":
            np.testing.assert_array_equal(values, panel["codes"])
        elif isinstance(values, np.ndarray):
            np.testing.assert_array_equal(values, long[key][:n])
    np.testing.assert_array_equal(history_targets[-1], tail_targets[0])
    targets = np.concatenate([history_targets[:-1], tail_targets])
    etf = list(panel["codes"]).index("0050")
    fractions = np.asarray([r["long_fraction"] for r in prefix["risk"]])
    p3 = p3_endpoint(features, long["ready"], fractions, etf, config["recipe"])
    probe = probe_state(features, etf, n)
    assert p3["last_consumed_signal_index"] == probe["last_consumed_signal_index"] == n - 2
    base = t.TargetController(features, panel["codes"], config["recipe"], long["targets"], long["ready"])
    base.current, base.good = p3["current"], p3["good"]
    rules = load_module(ROOT / "CODE/c1_frcs_20261016/rules.py", "continuation193_probe")
    wrapped = rules.Controller(base, dict(kind="probe", destination="cash"))
    for key in ("restore", "confirm", "blocked"):
        setattr(wrapped, key, probe[key].copy())
    wrapped.nav = list(np.r_[prefix["initial_nav"], prefix["nav"][:-1]])
    stock = np.zeros(panel["close"].shape, np.uint8)
    market = np.zeros(len(stock), bool)
    for day in range(len(stock)):
        _, labels = t.classify(features, day - 1, etf)
        stock[day] = np.select([labels == "STRONG", labels == "WEAK", labels == "MIXED"], [1, 2, 3], 0)
        market[day] = t.market_allowed(features, day - 1, etf)
    controller = recycle.StrongRecycleController(wrapped, stock, market, etf)
    planner = t.IntegrationPlanner(panel["codes"], config["applied_policy"], "ranked_cash",
                                   dict(kind="ticket_quota", sell_tickets=6))
    assert planner.modes == {"ranked_cash"}
    planner = t.frozen_quality()(planner, stock, panel["dates"])

    comparison = {}
    for label in ("STRATEGY", "BENCHMARK"):
        matched = t.read(t.D / f"CONTINUATION_RESULT_{label}.json")
        daily_path = ROOT / matched["folder"] / "daily_account.csv"
        assert t.sha(daily_path) == matched["files"]["daily_account.csv"]
        daily = pd.read_csv(daily_path, float_precision="round_trip")
        np.testing.assert_array_equal(daily.date, panel["dates"])
        if label == "STRATEGY":
            assert {k: v for k, v in matched["fingerprint"]["inputs"].items() if k != "working_shrink_context"} == ids
        comparison[label] = dict(id=matched["id"], cumulative_multiple=matched["metrics"]["asset_multiple"],
                                 year_return=matched["metrics_continuous2026"]["total_return"])

    result = continue_account(panel, targets, .0035, config["settings"]["cfg"], calendar, prefix,
                              controller=controller, planner=planner)
    assert len(controller.daily) == 186
    assert result["minimum_projected_balance"][n:].min() >= -1e-5 and result["order_count"][n:].max() <= 15
    assert all(result["metrics"]["annual_returns"][y] == v for y, v in row["annual"].items())
    fills = [f for f in result["fills"] if f["date"] > "2025-12-31"]
    assert all(np.isclose(f["fee"], f["notional"] * .0035, rtol=1e-13, atol=1e-6) for f in fills)
    nav = result["nav"]
    year = t.rt.performance(result["dates"][n:], nav[n:], float(nav[n-1]), initial_date=str(result["dates"][n-1]))
    report = dict(version=VERSION, parent=PARENT, provenance=provenance, input_bindings=ids,
                  continuation=result["continuation_execution"], comparison=comparison,
                  begin=str(result["dates"][n]), end=str(result["dates"][-1]),
                  history_multiple=float(nav[n-1]/prefix["initial_nav"]),
                  cumulative_multiple=float(nav[-1]/prefix["initial_nav"]),
                  year_return=year["total_return"], year_max_drawdown=year["max_drawdown"],
                  cumulative_max_drawdown=result["metrics"]["max_drawdown"], year_trades=len(fills))
    out.mkdir(parents=True, exist_ok=False)
    pd.DataFrame({k: result[k][n:] for k in ("dates", "nav", "cash", "bank_cash", "receivables",
                 "payables", "order_count", "fill_count", "fees", "minimum_projected_balance")}).to_csv(
                     out / "daily_2026.csv", index=False)
    report["daily_sha256"] = t.sha(out / "daily_2026.csv")
    t.rt.write(out / "summary.json", report)
    print({k: v for k, v in report.items() if k not in ("provenance", "input_bindings", "continuation")})


if __name__ == "__main__":
    main()
