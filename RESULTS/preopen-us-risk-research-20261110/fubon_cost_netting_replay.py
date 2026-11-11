"""Isolated 160x historical cost and strictly later-event funding sensitivity."""

import importlib.util
from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "CODE"))
import target_research_20261026 as target
from strong_recycle_20261026 import StrongRecycleController


def replace_once(source, before, after):
    assert source.count(before) == 1, before
    return source.replace(before, after, 1)


def research_engine(statutory_tax, topup=False):
    original = target.rt.simulate
    path = Path(original.__code__.co_filename)
    source = path.read_text(encoding="utf-8")
    source = replace_once(source, "quantity=float(o['quantity']);charge=quantity*price*fee",
                          """quantity=float(o['quantity'])
                charge=commission(o,quantity*price,fee) + quantity*price*tax(o['code'],o['side'])
                rate=charge/(quantity*price)""")
    assert source.count("requirement=float(o['quantity']*o['limit_price']*(1+fee))") == 1
    source = source.replace("requirement=float(o['quantity']*o['limit_price']*(1+fee))",
                            "requirement=reserve(o,fee)")
    source = replace_once(source, "requirement=quantity*o['limit_price']*(1+fee)", "requirement=reserve(o,fee)")
    source = replace_once(source, "settlement_date=due,fee_rate=fee)", "settlement_date=due,fee_rate=rate)")
    source = replace_once(source, "auction_budget=book.available(due,policy)",
                          """auction_budget=book.available(due,policy)
        event_budget=auction_budget""")
    source = replace_once(source, "if not book.can_buy(requirement,due,policy):",
                          """if (funding=='conditional' and requirement>event_budget+EPS) or not book.can_buy(requirement,due,policy):""")
    source = replace_once(source, "book.add(due,-quantity*price-charge)",
                          """book.add(due,-quantity*price-charge)
                    event_budget-=quantity*price+charge""")
    source = replace_once(source, "confirmed,day) if t else []",
                          "float('inf') if funding=='conditional' else max(0.,confirmed-reserve_buffer),day) if t else []")
    if topup:
        source = replace_once(source, "batch=map_tickets(intents,day,cap,integer,odd_lots)",
                              """batch=map_tickets(intents,day,cap,integer,odd_lots)
        batch=append_extras(batch,planner,day,cap,map_tickets,fee) if t else batch""")
        source = replace_once(source, "fills=[]\n    for time in sorted(times):",
                              "fills=[]\n    sale_room=0.\n    for time in sorted(times):\n        fill_start=len(fills)")
        source = replace_once(source, "if not _venue_active(venue,time):continue\n                requirement",
                              "if not _venue_active(venue,time) or (o.get('topup') and time in (0.,3.,4.)):continue\n                requirement")
        source = replace_once(source, "if auction and key not in eligible:continue",
                              """if auction and key not in eligible:continue
                    if o.get('topup'):
                        if auction:continue
                        reserved=sum(reserve(x,fee) for x in batch if x['side']=='BUY' and not x.get('topup')
                                     and x['status']!='FILLED' and x['ticket_id'] in points)
                        if requirement>sale_room+EPS or requirement>event_budget-reserved+EPS:continue""")
        source = replace_once(source, "event_budget-=quantity*price+charge",
                              "event_budget-=quantity*price+charge\n                    if o.get('topup'):sale_room-=quantity*price+charge")
        source = replace_once(source, "activation=0. if o.get('preopen_funded') else time",
                              "activation=time if o.get('topup') or not o.get('preopen_funded') else 0.")
        source = replace_once(source, "        # Failed preconfigured intents remain counted and unchanged.",
                              """        sale_room+=sum(x['notional']-x['fee'] for x in fills[fill_start:] if x['side']=='SELL')
        # Failed preconfigured intents remain counted and unchanged.""")

    def tax(code, side):
        assert not (statutory_tax and code.startswith("00") and code != "0050"), code
        return (0.001 if code == "0050" else 0.003) if statutory_tax and side == "SELL" else 0.

    def commission(order, notional, fee):
        minimum = (20. if order.get("venue", "BOARD") == "BOARD" else 1.) if statutory_tax else 0.
        return max(minimum, notional * fee)

    def reserve(order, fee):
        notional = order["quantity"] * order["limit_price"]
        return notional + commission(order, notional, fee)

    scope = dict(__file__=str(path), tax=tax, commission=commission, reserve=reserve, append_extras=append_extras,
                 reserve_buffer=300. if statutory_tax else 0.)
    exec(compile(source, str(path), "exec"), scope)
    return scope["simulate"], tax, commission, reserve


class TopupPlanner:
    def __init__(self, original, shadow):
        self.original = original
        self.shadow = shadow
        self.policy = original.policy

    def plan(self, *args):
        self.extra = self.shadow.plan(*args[:-2], float("inf"), args[-1])
        return self.original.plan(*args)


def append_extras(batch, planner, day, cap, map_tickets, fee):
    if len(batch) == cap:
        return batch
    def key(order):
        return order["index"], order["venue"], order["limit_price"]
    primary = {key(o): o["quantity"] for o in batch if o["side"] == "BUY"}
    # Remap only the positive unsent difference and keep the original slot priority.
    intents = [dict(o, fee_rate=fee) for o in planner.extra if o["side"] == "BUY" and not o.get("parking_intent")]
    for order in map_tickets(intents, day, 30):
        amount = order["quantity"] - primary.get(key(order), 0)
        if amount <= 0:
            continue
        batch.append(dict(order, quantity=amount, qty=amount, topup=True, preopen_funded=True,
                          reserved_cash=0., ordinal=len(batch), ticket_id=len(batch)))
        if len(batch) == cap:
            break
    return batch


def main():
    version = "confirmed_regime_first_quality_strong_recycle"
    records = ROOT / "RESULTS/c1-target-research-20261026"
    exp = target.Experiment()
    panel, weights, calendar, offset, _, features, long, ids = target.context(exp, version, "historical")
    assert offset == 0
    state_file = ROOT / "RESULTS/c1-state-coverage-20261019/panel_data/eddca1298c0f2270997db292/classifications.npz"
    assert target.sha(state_file) == "89e50dfc5cff5cdb181bfc44a7a3f18e4d6f5820025ec8620c45fda13a6f11cd"
    with np.load(state_file, allow_pickle=False) as state:
        np.testing.assert_array_equal(state["dates"], panel["dates"])
        np.testing.assert_array_equal(state["codes"], panel["codes"])
        stock, allowed = state["stock_state"], state["market_allowed"]
    etf = list(panel["codes"]).index("0050")
    rules_spec = importlib.util.spec_from_file_location("fubon_replay_probe", ROOT / "CODE/c1_frcs_20261016/rules.py")
    rules = importlib.util.module_from_spec(rules_spec)
    rules_spec.loader.exec_module(rules)
    quality = target.frozen_quality(True)
    settings = exp.catalog["strategies"]["preopen"]["settings"]
    recipe = exp.baselines["preopen"]["recipe"]
    topup = "--topup" in sys.argv[1:]
    name_suffix = "_topup" if topup else ""
    dest = ROOT / ("DATA/local/preopen-us-risk-research-20261110/fubon_cost_netting" + name_suffix)
    assert not dest.exists() or not any(dest.iterdir())
    dest.mkdir(parents=True, exist_ok=True)
    summary = []
    for path in ("OHLC", "OLHC"):
        suffix = "" if path == "OHLC" else "_OLHC"
        record = target.read(records / f"HISTORICAL_RESULT_{version}{suffix}.json")
        assert ids == record["fingerprint"]["inputs"]
        assert settings == record["fingerprint"]["settings"] and recipe == record["fingerprint"]["recipe"]
        daily_file = ROOT / record["folder"] / "daily_account.csv"
        assert target.sha(daily_file) == record["files"]["daily_account.csv"]
        daily = pd.read_csv(daily_file, float_precision="round_trip")
        for name, bps, statutory in (("baseline35", 35., False), ("fubon_list", 14.25, True),
                                     ("fubon_60pct", 8.55, True)):
            if topup and not statutory:
                continue
            simulate, tax, commission, required = research_engine(statutory, topup)
            for funding in (("preopen",) if topup or not statutory else ("preopen", "conditional")):
                core = target.TargetController(features, panel["codes"], recipe, long["targets"], long["ready"])
                probe = rules.Controller(core, dict(kind="probe", destination="cash"))
                controller = StrongRecycleController(probe, stock, allowed, etf)
                original = target.IntegrationPlanner(panel["codes"], dict(settings["policy"], stable_gate=.05),
                                                     "ranked_cash", dict(kind="ticket_quota", sell_tickets=6))
                planner = quality(original, stock, panel["dates"], first_only=True)
                if topup:
                    shadow = target.IntegrationPlanner(panel["codes"], dict(settings["policy"], stable_gate=.05),
                                                       "ranked_cash", dict(kind="ticket_quota", sell_tickets=6))
                    planner = TopupPlanner(planner, quality(shadow, stock, panel["dates"], first_only=True))
                account = simulate(panel, weights, bps / 10000, settings["cfg"], calendar,
                                   path=path, funding=funding, planner=planner, controller=controller)
                assert len(account["nav"]) == 2194 and account["nav"][0] == 1e6
                assert account["minimum_projected_balance"].min() >= -1e-5 and account["order_count"].max() <= 15
                if not statutory:
                    np.testing.assert_allclose(account["nav"], daily.nav, rtol=1e-12, atol=1e-5)
                    np.testing.assert_allclose(account["fees"], daily.fees, rtol=1e-12, atol=1e-6)
                fills = pd.DataFrame(account["fills"])
                fees = [commission(f, f["notional"], bps / 10000) + f["notional"] * tax(f["code"], f["side"])
                        for f in account["fills"]]
                np.testing.assert_allclose(fills.fee, fees, rtol=1e-12, atol=1e-8)
                if funding == "conditional":
                    confirmed = dict(zip(panel["dates"].astype(str), account["confirmed_buying_power_preopen"]))
                    dependent = 0
                    for date, session in fills.groupby("date"):
                        spent = received = 0.
                        for _, event in session.groupby("event_time", sort=True):
                            for fill in event[event.side == "BUY"].itertuples():
                                reserve = required(fill._asdict(), bps / 10000)
                                assert reserve <= confirmed[date] + received - spent + 1e-5
                                dependent += reserve > confirmed[date] - spent + 1e-5
                                spent += fill.notional + fill.fee
                            sales = event[event.side == "SELL"]
                            received += (sales.notional - sales.fee).sum()
                else:
                    dependent = sum(bool(f.get("topup")) for f in account["fills"])
                    if topup:
                        for _, session in fills.groupby("date"):
                            room = 0.
                            for _, event in session.groupby("event_time", sort=True):
                                for fill in event.to_dict("records"):
                                    if fill.get("topup") is True:
                                        assert required(fill, bps / 10000) <= room + 1e-5
                                        room -= fill["notional"] + fill["fee"]
                                sales = event[event.side == "SELL"]
                                room += (sales.notional - sales.fee).sum()
                result = dict(path=path, costs=name, funding=funding + name_suffix, dependent_buy_fills=dependent,
                              metrics=target.rt.ledger_storage.metric(account),
                              annual=account["metrics"]["annual_returns"],
                              realized_cost_bps=float(10000 * fills.fee.sum() / fills.notional.sum()),
                              reference=record["id"], inputs=ids)
                summary.append(result)
                target.rt.write(dest / f"{path}_{name}_{funding}.json", result)
                print(path, name, funding, result["metrics"]["asset_multiple"],
                      result["metrics"]["cagr"], result["metrics"]["max_drawdown"],
                      result["realized_cost_bps"], dependent, flush=True)
    target.rt.write(dest / "summary.json", summary)


if __name__ == "__main__":
    main()
