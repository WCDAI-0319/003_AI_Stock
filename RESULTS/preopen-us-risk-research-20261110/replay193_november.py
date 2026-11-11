"""Reprice the November paper ledger with the selected 193x strategy."""
from datetime import date
import hashlib
import inspect
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "CODE/portable160"), str(ROOT / "CODE")]
import daily_paper_cli as cli
import daily_settlement
from official_inputs import action_factors, calendar_axes, quotes, roc_date
from strategy160 import runtime
import target_research_20261026 as frozen
from continuation193 import load_module
from fubon_cost_netting_replay import research_engine, replace_once


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    local = ROOT / "DATA/local"
    prior = local / "paper-daily-auto-refresh-20261109"
    ready = local / "portable160/current_official_20261105/fullmarket_ready"
    seed = prior / "cli_seed_20261106"
    nine = prior / "cli_verify/2026-11-09"
    official = prior / "capture_cli_20261110/sources.json"
    out = local / "strategy193_workbook/replay_20261110"
    assert not out.exists()
    first = read(ready / "OUTPUT_MANIFEST.json")["files"]
    for name in ("market.npz", "account.json"):
        assert sha(ready / name) == first[name]
    for checkpoint in (seed, nine):
        cli.checked_checkpoint(checkpoint)
    panels = [runtime.read_market(p) for p in (ready / "market.npz", seed / "market.npz", nine / "market.npz")]
    assert [str(p["dates"][-1]) for p in panels] == ["2026-11-05", "2026-11-06", "2026-11-09"]
    for before, after in zip(panels, panels[1:]):
        assert runtime.panel_hash(before) == runtime.panel_hash(after, len(before["dates"]))
    manifest, sources, provenance = cli.source_files(official, "2026-11-10")
    assert sources["revenue_current"] == sources["revenue_previous"], "revenue changed; review point-in-time eligibility"
    company = sources["companies_current"]
    keys = list(company[0])
    def eligible(rows):
        return {r[keys[1]] for r in rows if r[keys[4]].strip() in ("－", "-")}
    assert eligible(company) == eligible(sources["companies_previous"])
    names = {r[keys[1]]: r["公司簡稱"] for r in company}
    names["0050"] = "元大台灣50"
    panel = {k: v.copy() for k, v in panels[-1].items()}
    codes = panel["codes"].astype(str).tolist()
    quote_rows = quotes(sources["quotes"], "2026-11-10")
    for key in ("open", "high", "low", "close", "volume"):
        row = np.array([quote_rows.get(c, {}).get(key, np.nan) for c in codes])
        panel[key] = np.concatenate((panel[key], row[None]), axis=0)
    factor = action_factors(sources["actions"], manifest["actions_start"], manifest["actions_end"],
                            ["2026-11-10"], codes)
    panel["actions"] = np.concatenate((panel["actions"], factor), axis=0)
    for key in ("eligible", "revenue_yoy_pct", "prior_revenue_yoy_pct", "revenue_available_at"):
        panel[key] = np.concatenate((panel[key], panel[key][-1:]), axis=0)
    panel["revenue_age_days"] = np.concatenate((panel["revenue_age_days"], panel["revenue_age_days"][-1:] + 1), axis=0)
    panel["dates"] = np.append(panel["dates"], "2026-11-10")
    old_actions = prior / "actions_20261106_09.body"
    assert sha(old_actions) == read(old_actions.with_suffix(".receipt.json"))["sha256"]
    actions = {d: {r[1] for r in payload["data"] if roc_date(r[0]) == d} & set(codes) for d, payload in (
        ("2026-11-06", read(old_actions)), ("2026-11-09", read(old_actions)), ("2026-11-10", sources["actions"]))}
    actions["2026-11-11"] = {r["Code"] for r in sources["upcoming"] if roc_date(r["Date"]) == "2026-11-11"} & set(codes)
    trading, settlement = calendar_axes(sources["calendar"], "2026-11-05", "2026-11-30", {})
    assert trading[:5] == ["2026-11-05", "2026-11-06", "2026-11-09", "2026-11-10", "2026-11-11"]
    account = read(ready / "account.json")
    assert not account["positions"] and not account["trade_obligations"] and account["bank_cash"] == "1000000"
    account["calendar"] = settlement
    account["trading_calendar"] = [d for d in account["trading_calendar"] if d < trading[0]] + trading

    config = read(ROOT / "CODE/portable160/settings.json")
    receipt = read(frozen.D / "HISTORICAL_RESULT_original_A_strong_recycle.json")
    assert receipt["fingerprint"]["recipe"] == config["recipe"]
    assert receipt["fingerprint"]["settings"]["cfg"] == config["cfg"]
    assert receipt["fingerprint"]["applied_policy"] == config["policy"]
    calc, f, raw, long, ready_long, etf = runtime.prepare(panel, config)
    native = calc.signal.targets(panel, calc.signal.features(panel), config["cfg"])
    raw = calc.anchor.anchor_targets(native, f["index"], drift=True)
    f.update(calc.anchor.core_shadow(f["index"], raw))
    n = len(panel["dates"])
    market = np.array([calc.state.market_allowed(f, i - 1, etf) for i in range(n + 1)], bool)
    stock = np.zeros((n + 1, len(codes)), np.uint8)
    for i in range(n + 1):
        _, labels = calc.state.classify(f, i - 1, etf)
        stock[i] = np.select([labels == "STRONG", labels == "WEAK", labels == "MIXED"], [1, 2, 3], 0)
    old_hash = receipt["fingerprint"]["producer_sources"]["CODE/strong_recycle_20261026.py"]
    old_recycle = frozen.D / "PRODUCER_SOURCE" / f"strong_recycle_20261026_{old_hash[:12]}.py"
    assert sha(old_recycle) == old_hash
    base = calc.p3.Controller(f, codes, config["recipe"], long, ready_long)
    probe = calc.probe.Controller(base, dict(kind="probe", destination="cash"))
    controller = load_module(old_recycle, "november193_recycle").StrongRecycleController(probe, stock, market, etf)
    planner = calc.planner.IntegrationPlanner(codes, config["policy"], "ranked_cash", dict(kind="ticket_quota", sell_tickets=6))
    quality = frozen.frozen_quality()(planner, stock, list(panel["dates"]) + ["2026-11-11"])
    start = list(panel["dates"]).index("2026-11-05") + 1
    for t in range(start):
        controller.decide(t, raw[t-1] if t else np.zeros(len(codes)), 1e6, config["cfg"])

    simulate, tax, commission, reserve = research_engine(True)
    fee = .001425
    settle_source = inspect.getsource(daily_settlement.settle_session)
    settle_source = replace_once(settle_source, "float(o['quantity']) * float(o['limit_price']) * 1.0035", "reserve(o, fee)")
    settle_source = replace_once(settle_source, "trade_date, .0035, 'OHLC'", "trade_date, fee, 'OHLC'")
    bindings = dict(daily_settlement.__dict__, execute_batch=simulate.__globals__["execute_batch"], reserve=reserve, fee=fee)
    exec(settle_source, bindings)
    settle = bindings["settle_session"]
    days, plans = [], []
    for t in range(start, n + 1):
        signal = str(panel["dates"][t-1])
        day = trading[trading.index(signal) + 1]
        account.update(signal_date=signal, order_date=day, actions_today=sorted(actions[day]))
        prefix = {k: v if k == "codes" else v[:t] for k, v in panel.items()}
        view = runtime.account_view(account, prefix, calc.kernel)
        weights, cfg, risk = controller.decide(t, raw[t-1], view["nav"], config["cfg"].copy())
        core = dict(cfg, max_orders=cfg.get("action_budget", 15), outer_ticket_cap=15)
        start_ages = planner.ages.copy()
        def plan(buying_power):
            intents = quality.plan(view["qty"], view["marks"], view["planning_cash"], weights, fee, core,
                                   core["max_orders"], buying_power, day)
            tickets = calc.kernel.map_tickets(intents, day, 15)
            for item in tickets:
                item["reserved_cash"] = reserve(item, fee) if item["side"] == "BUY" else 0.
                item["name"] = names.get(item["code"], item["code"])
            return tickets
        tickets = plan(view["confirmed"])
        if sum(o["reserved_cash"] for o in tickets) > view["confirmed"] + 1e-7:
            planner.ages = start_ages
            tickets = plan(max(0., view["confirmed"] - 300))
        assert sum(o["reserved_cash"] for o in tickets) <= view["confirmed"] + 1e-7
        for o in tickets:
            o["status"] = "PLANNED"
            assert o["code"] not in actions[day] and view["seen"][o["index"]] == signal, (day, o["code"])
        plans.append(dict(signal=signal, date=day, due=view["due"], buying_power=view["confirmed"], tickets=tickets))
        if t == n:
            break
        required = set(account["positions"]) | {o["code"] for o in tickets}
        bars = {}
        for code in required:
            j = codes.index(code)
            bars[code] = {k: float(panel[k][t,j]) for k in ("open", "high", "low", "close", "volume")}
            bars[code]["reference"] = float(panel["close"][t-1,j])
        result = settle(account, tickets, bars, day, settlement, actions[day])
        for fill in result["fills"]:
            notional = fill["notional"]
            assert np.isclose(fill["fee"], commission(fill, notional, fee) + notional * tax(fill["code"], fill["side"]))
        result["marks"] = {c: bars[c]["close"] for c in result["positions"]}
        result["buying_power"] = view["confirmed"]
        days.append(result)
        account.update(positions=result["positions"], bank_cash=result["bank_cash"], trade_obligations=result["trade_obligations"])
    output = dict(strategy="original_A_strong_recycle", signal_anchor="2026-11-05",
                  source_hashes=provenance, days=days, plans=plans, next_account=account,
                  controller=dict(p3_current=base.current, p3_good=base.good, codes=codes,
                                  restore=probe.restore.tolist(), confirm=probe.confirm.tolist(),
                                  blocked=probe.blocked.tolist(), planner_ages=planner.ages.tolist()))
    out.mkdir(parents=True)
    (out / "replay.json").write_text(json.dumps(output, default=lambda x: x.item(), ensure_ascii=False, allow_nan=False, indent=2), encoding="utf-8")
    print([(d["date"], d["nav"], len(d["fills"])) for d in days])
    print([(o["side"], o["code"], o["quantity"], o["limit_price"]) for o in plans[-1]["tickets"]])


if __name__ == "__main__":
    main()
