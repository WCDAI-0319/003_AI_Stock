"""Reconcile the fixed late-entry accounts and export comparable research tables."""
from bisect import bisect_right
from pathlib import Path
import argparse
import gzip
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
LOCAL = ROOT / "DATA/local" / OUT.name
PRIOR = ROOT / "DATA/local/tw-193-validation-and-trade-quality-20261112"
PANEL = ROOT / "DATA/local/c1-data-integrity-repair-20261021/panel.npz"
PANEL_SHA = "81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08"
EPISODES = ROOT / "RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py"
SPANS = {"2017–2025": ("2017", "2025"), "2017–2021": ("2017", "2021"), "2022–2025": ("2022", "2025")}
PRESSURES = ("listed", "capacity5")
ARMS = ("base", "delay", "half", "0050")
CALENDAR = ROOT / "DATA/calendars/historical.json"
CALENDAR_SHA = "5cd197edaeaaa230af356a2cd93a5ba1f561cbcec90bfbc23dba83286e9ecb9f"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv(path, rows):
    frame = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    frame.to_csv(path, index=False, lineterminator="\n")


def zipped(path, frame):
    with path.open("wb") as stream:
        with gzip.GzipFile(fileobj=stream, filename="", mode="wb", mtime=0) as zip_stream:
            zip_stream.write(frame.to_csv(index=False, lineterminator="\n").encode("utf-8"))


def ledger(arm, pressure):
    suffix = "_cap5" if pressure == "capacity5" else ""
    key = ("benchmark" if arm == "0050" else "base") + "_OHLC_fractional" + suffix
    if arm == "0050" and pressure == "listed":
        return PRIOR / key
    return LOCAL / (arm + "_" + key)


def load_csv(path):
    return pd.read_csv(path, dtype={"code": str}, low_memory=False)


def close_metrics(episodes):
    active = episodes[episodes.status.eq("OPEN")]
    closed = episodes[episodes.status.eq("CLOSED")]
    ret = closed.model_return
    winners, losers = ret[ret > 0], ret[ret < 0]
    return dict(
        closed=len(closed), open=len(active),
        net_win_rate=float((ret > 0).mean()),
        median_net_return=ret.median(), mean_net_return=ret.mean(),
        mean_net_profit_twd=closed.marked_pnl.mean(),
        gain_loss_ratio=winners.mean() / -losers.mean() if len(winners) and len(losers) else np.nan,
        p05_net_return=ret.quantile(.05), p95_net_return=ret.quantile(.95),
        wins_ge20=int((ret >= .2).sum()), wins_ge100=int((ret >= 1).sum()),
        top5_marked_pnl_twd=episodes.marked_pnl.nlargest(5).sum(),
    )


def window(daily, factor, start, end):
    prior = daily[daily.date.str[:4].lt(start)]
    points = daily[daily.date.str[:4].between(start, end)]
    opening = float(prior.nav.iloc[-1]) if len(prior) else 1.e6
    nav = points.nav.to_numpy()
    peak = np.maximum.accumulate(np.r_[opening, nav])[1:]
    first = factor.day0 if not len(prior) else pd.Timestamp(prior.date.iloc[-1])
    years = (pd.Timestamp(points.date.iloc[-1]) - first).days / 365.25
    multiplier = nav[-1] / opening
    return dict(
        first_day=points.date.iloc[0], last_day=points.date.iloc[-1],
        opening_nav=opening, closing_nav=nav[-1], multiple=multiplier, cagr=multiplier**(1 / years)-1,
        max_drawdown=float(np.min(nav/peak-1)), mean_economic_cash=float((points.cash/points.nav).mean()),
        mean_unreserved_preopen_cash=float((points.unreserved_buying_power_preopen / points.nav).mean()),
        cost_twd=points.fees.sum(), tickets=int(points.order_count.sum()), fills=int(points.fill_count.sum()),
        max_daily_tickets=int(points.order_count.max()), worst_day=points.daily_return.min(),
        stale_mark_max_nav_share=float((points.stale_mark_value/points.nav).max()),
    )


def verify_account(path, pressure, panel, axes):
    complete = json.loads((path / "COMPLETE.json").read_bytes())
    for name, expected in complete["files"].items():
        if sha(path / name) != expected:
            raise ValueError(f"Ledger bytes changed: {path.name}/{name}")
    daily = load_csv(path / "daily_account.csv")
    orders = load_csv(path / "orders.csv.gz")
    fills = load_csv(path / "fills.csv.gz")
    holds = load_csv(path / "holdings.csv.gz")
    assert daily.date.to_list() == list(axes.dates)
    assert daily.order_count.max() <= 15
    assert daily.minimum_projected_balance.min() >= -1.e-5
    assert (daily.planned_buy_commitment <= daily.confirmed_buying_power_preopen + 1.e-5).all()
    assert (orders.signal_date < orders.date).all() and (fills.signal_date < fills.date).all()
    assert (orders.settlement_date == orders.date.map(axes.due)).all()
    assert (fills.settlement_date == fills.date.map(axes.due)).all()
    assert (fills.quantity == np.floor(fills.quantity)).all()
    assert (fills.price > 0).all()
    assert not orders.duplicated(["date", "ticket_id"]).any()
    assert set(zip(fills.date, fills.ticket_id)) <= set(zip(orders.date, orders.ticket_id))
    assert (fills.loc[fills.side.eq("BUY"), "price"] <= fills.loc[fills.side.eq("BUY"), "limit_price"] + 1.e-7).all()
    assert (fills.loc[fills.side.eq("SELL"), "price"] >= fills.loc[fills.side.eq("SELL"), "limit_price"] - 1.e-7).all()
    positions = holds.groupby("date").value.sum().reindex(daily.date, fill_value=0).to_numpy()
    np.testing.assert_allclose(daily.nav, daily.bank_cash + daily.receivables - daily.payables + positions, rtol=1.e-10, atol=.0001)
    min_fee = np.where(fills.venue.eq("BOARD"), 20., 1.)
    commission = np.maximum(min_fee, fills.notional * .001425)
    tax = np.where(fills.side.eq("SELL"), np.where(fills.code.eq("0050"), .001, .003), 0.) * fills.notional
    np.testing.assert_allclose(fills.fee, commission + tax, rtol=1.e-10, atol=1.e-7)
    np.testing.assert_allclose(daily.fees, fills.groupby("date").fee.sum().reindex(daily.date, fill_value=0), rtol=1.e-10, atol=1.e-7)
    if pressure == "capacity5":
        by_day_code = fills.groupby(["date", "code"]).quantity.sum()
        for (day, code), qty in by_day_code.items():
            assert qty <= .05*panel["volume"][axes.day[day], axes.code[code]] + 1.e-7
    return daily, orders, fills


class Axes:
    def __init__(self, panel):
        self.dates = panel["dates"].astype(str)
        self.day = {v: i for i, v in enumerate(self.dates)}
        self.code = {str(v): i for i, v in enumerate(panel["codes"])}
        self.day0 = pd.Timestamp(str(self.dates[0]))
        if sha(CALENDAR) != CALENDAR_SHA:
            raise ValueError("historical calendar identity")
        days = sorted(set(json.loads(CALENDAR.read_bytes())["dates"]))
        self.due = {day: days[bisect_right(days, day)+1] for day in self.dates}


def enrich_funnel_input(orders, panel, axes, directory):
    source = load_csv(directory / "signal_state.csv.gz")
    selected = orders[orders.side.eq("BUY")]
    flags = {}
    for (day, code), batch in selected.groupby(["date", "code"]):
        if batch.status.eq("FILLED").any():
            flags[day, code] = False
            continue
        low = panel["low"][axes.day[day], axes.code[code]]
        if batch.status.eq("UNFILLED").all() and np.isfinite(low) and low > 0:
            if (low > batch.limit_price + 1.e-9).all():
                flags[day, code] = True
    source["limit_not_touched"] = [flags.get((date, code)) for date, code in zip(source.date, source.code)]
    source["funding_blocked"] = source.funding_blocked.where(source.pre_funding_qty_floor.ge(1))
    source["ticket_blocked"] = source.ticket_blocked.where(source.post_funding_qty_floor.ge(1))
    destination = LOCAL / "funnel_input"
    destination.mkdir(exist_ok=True)
    zipped(destination / "signal_state.csv.gz", source)
    for name in ("daily_account.csv", "orders.csv.gz", "fills.csv.gz"):
        shutil.copy2(directory / name, destination / name)
    constraints = source[(source.prior_units <= 1.e-10) & (source.target_weight > 1.e-12)].copy()
    constraints["observed_stage"] = np.where(constraints.limit_not_touched.eq(True), "LIMIT_NOT_TOUCHED", constraints.constraint_reason)
    submitted = selected.groupby(["date", "code"]).status.agg(lambda x: "|".join(sorted(set(x)))).rename("order_status")
    constraints = constraints.join(submitted, on=["date", "code"])
    constraints["order_status"] = constraints.order_status.fillna("NO_ORDER")
    constraints["year"] = constraints.date.str[:4]
    csv(OUT / "entry_day_reasons.csv", constraints.groupby(["year", "observed_stage", "order_status"]).size().rename("stock_days").reset_index())
    return destination


def summarize_path(fills, funnel, panel, axes):
    # Pair only uniquely identified closed/open episodes in the baseline funnel.
    first = funnel[funnel.first_fill_date.ne("UNKNOWN") & funnel.episode_match.eq("MATCHED")].copy()
    px = fills.set_index(["date", "code", "ticket_id"]).price
    rows = []
    for r in first.itertuples(index=False):
        key = (r.first_fill_date, r.code, int(r.first_fill_ticket))
        quantity_price = px.loc[key]
        if not np.isscalar(quantity_price) or quantity_price <= 0:
            raise ValueError(f"Ambiguous opening price {key}")
        t, i = axes.day[r.first_fill_date], axes.code[r.code]
        for horizon in (5, 10, 20):
            close = panel["close"][t:t+horizon+1, i]
            actions = panel["actions"][t:t+horizon+1, i]
            ok = len(close) == horizon+1 and np.all(np.isfinite(close) & (close > 0)) and np.all(np.isclose(actions, 1., rtol=0, atol=1.e-12))
            rows.append(dict(
                year=r.first_fill_date[:4], rally=r.fill_rally, weak=r.fill_weak, market_down=r.fill_market_down,
                horizon=horizon, code=r.code, fill_date=r.first_fill_date,
                valid_path=ok, terminal_return=close[-1]/quantity_price-1 if ok else np.nan,
                upside=max(0., close.max()/quantity_price-1) if ok else np.nan,
                giveback=close[-1]/max(quantity_price, close.max())-1 if ok else np.nan,
            ))
    paths = pd.DataFrame(rows)
    zipped(LOCAL/"episode_post_entry_paths.csv.gz", paths)
    choices = ["year", "rally", "weak", "market_down", "horizon"]
    summary = paths.groupby(choices).agg(
        samples=("valid_path", "size"), known=("valid_path", "sum"),
        mean_end_return=("terminal_return", "mean"), median_end_return=("terminal_return", "median"),
        p05_end_return=("terminal_return", lambda x:x.quantile(.05)),
        median_upside=("upside", "median"), median_ending_giveback=("giveback", "median"),
    ).reset_index()
    total = paths.assign(year="ALL",market_down="ALL").groupby(choices).agg(
        samples=("valid_path", "size"), known=("valid_path", "sum"),
        mean_end_return=("terminal_return", "mean"), median_end_return=("terminal_return", "median"),
        p05_end_return=("terminal_return", lambda x:x.quantile(.05)),
        median_upside=("upside", "median"), median_ending_giveback=("giveback", "median"),
    ).reset_index()
    csv(OUT/"post_entry_paths.csv", pd.concat([total,summary],ignore_index=True))


def training_counts():
    baseline = ledger("base", "listed")
    trace = load_csv(baseline / "signal_state.csv.gz")
    wanted = (trace.prior_units <= 1.e-10) & (trace.target_weight > 1.e-12) & (trace.date < "2022")
    counts = trace.loc[wanted].copy()
    keys = ["date", "code"]
    for filename, mark in (("orders.csv.gz", "submitted"), ("fills.csv.gz", "filled")):
        d = load_csv(baseline / filename)
        events = d.loc[d.side.eq("BUY"), keys].drop_duplicates().assign(**{mark: True})
        counts = counts.merge(events, how="left", on=keys, validate="one_to_one")
        counts[mark] = counts[mark].eq(True)
    columns = ["rally", "weak", "market_down"]
    for name in columns:
        counts[name] = counts[name].map({True: "YES", False: "NO"}).fillna("UNKNOWN")
    groups = counts.groupby(columns).agg(
        model_positive_no_position_days=("date", "size"),
        model_submitted_days=("submitted", "sum"),
        model_filled_days=("filled", "sum"),
    ).reset_index()
    csv(OUT / "TRAIN_TRIGGER_COUNTS.csv", groups)


def deployed_identity():
    portable = ROOT / "CODE/portable193"
    manifest = json.loads((portable/"DEPLOYED_SOURCE.json").read_bytes())
    assert manifest["strategy"] == "original_A_strong_recycle"
    assert all(sha(portable/name) == digest for name,digest in manifest["program_files"].items())
    fixed = ROOT/"RESULTS/c1-target-research-20261026"
    original = json.loads((fixed/"HISTORICAL_RESULT_original_A_strong_recycle.json").read_bytes())["fingerprint"]
    config = json.loads((ROOT/"CODE/portable160/settings.json").read_bytes())
    assert original["recipe"] == config["recipe"]
    assert original["settings"]["cfg"] == config["cfg"]
    assert original["applied_policy"] == config["policy"]
    controller = original["producer_sources"]["CODE/strong_recycle_20261026.py"]
    archive = fixed/"PRODUCER_SOURCE"/f"strong_recycle_20261026_{controller[:12]}.py"
    research = ROOT/"CODE/strong_recycle_20261026.py"
    assert sha(archive) == controller
    current_source = research.read_text(encoding="utf-8")
    old_source = archive.read_text(encoding="utf-8")
    restored_default = current_source.replace(",recipient_mode='strong'", "")
    restored_default = restored_default.replace("        if recipient_mode not in ['strong','qualified']:raise ValueError('declared recipient modes only')\n", "")
    restored_default = restored_default.replace("        self.recipient_mode=recipient_mode\n", "")
    restored_default = restored_default.replace(
        "        recipients=self.stock[t]==1 if self.recipient_mode=='strong' else self.stock[t]!=2\n",
        "",
    ).replace("out=recycle(w,source,recipients,", "out=recycle(w,source,self.stock[t]==1,")
    assert restored_default == old_source
    return {
        "strategy":manifest["strategy"],
        "deployed_runtime_zip_sha256":manifest["runtime_zip_sha256"],
        "all_deployed_source_files_match":True,
        "frozen_recipe_cfg_policy_equal_to_deployed_saved_settings":True,
        "deployed_strong_recycle_source_sha256":sha(archive),
        "historical_research_default_strong_source_sha256":sha(research),
        "strong_default_source_equivalence":"PASS after removing unused alternate recipient mode",
        "deployment_vs_historical_account_equivalence":"Not established; different cash reserve adapters, source/corporate-action state and funded account",
    }


def main():
    if sha(PANEL)!=PANEL_SHA:
        raise ValueError("panel identity")
    with np.load(PANEL, allow_pickle=False) as z:
        panel = {name:z[name] for name in ("dates", "codes", "close", "low", "volume", "actions")}
    axes = Axes(panel)
    assert axes.dates[0].startswith("2017") and axes.dates[-1] == "2025-12-31" and len(axes.dates) == 2194
    spec = importlib.util.spec_from_file_location("locked_position_episode_check", EPISODES)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rates, annual, spans, winners, verification = [], [], [], [], {}
    accounts = {}
    for pressure in PRESSURES:
        for arm in ARMS:
            here = ledger(arm, pressure)
            daily, orders, fills = verify_account(here, pressure, panel, axes)
            ep_dir = LOCAL / "episodes" / here.name
            ep_dir.mkdir(parents=True, exist_ok=True)
            module.L = here
            module.O = ep_dir
            module.main()
            ep = load_csv(ep_dir/"position_episodes.csv.gz")
            ep["marked_pnl"] = ep.sell_proceeds + ep.end_mark_value - ep.buy_cost
            np.testing.assert_allclose(ep.marked_pnl.sum(), daily.nav.iloc[-1]-1.e6, rtol=1.e-10, atol=.01)
            accounts[pressure,arm] = (daily, orders, fills, ep)
            record = dict(pressure=pressure,arm=arm)
            rates.append({**record,**window(daily,axes,"2017","2025"),**close_metrics(ep)})
            for span, (start, end) in SPANS.items():
                g = ep[ep.start_date.str[:4].between(start,end)]
                spans.append({**record,"period":span,**window(daily,axes,start,end),**close_metrics(g)})
            for yr in sorted(set(daily.date.str[:4])):
                annual.append({**record,"year":yr,**window(daily,axes,yr,yr),**close_metrics(ep[ep.start_date.str[:4].eq(yr)])})
            audit = json.loads((ep_dir/"episode_reconciliation.json").read_bytes())
            verification[f"{pressure}_{arm}"] = dict(
                result_sha256=sha(here/"result.pkl"),
                ledger_complete_sha256=sha(here/"COMPLETE.json"),
                execution_sha256=sha(here/"EXECUTION.json"),
                episode_audit_sha256=sha(ep_dir/"episode_reconciliation.json"),
                n_days=len(daily), company_actions_certified=False,
                nav_fee_ticket_volume_and_signal_time="PASS",**audit,
            )
    for pressure in PRESSURES:
        current = accounts[pressure,"base"][0]
        old = PRIOR/("base_OHLC_fractional" + ("_cap5" if pressure=="capacity5" else ""))
        pd.testing.assert_frame_equal(current, load_csv(old/"daily_account.csv"), check_exact=True)
        for path, i in (("orders.csv.gz", 1), ("fills.csv.gz", 2)):
            pd.testing.assert_frame_equal(accounts[pressure,"base"][i], load_csv(old/path), check_exact=True)
        current_result = sha(ledger("base",pressure)/"result.pkl")
        prior_result = sha(old/"result.pkl")
        verification[f"{pressure}_base"].update(
            same_as_prior_saved_account=True,
            prior_result_sha256=prior_result, exact_prior_pickle_bytes=current_result==prior_result,
        )
        baseline = accounts[pressure,"base"][-1]
        for r in baseline[(baseline.status.eq("CLOSED")) & (baseline.model_return >= .2)].itertuples(index=False):
            for arm in ("delay","half"):
                cand = accounts[pressure,arm][-1]
                m = cand[(cand.code == r.code) & cand.start_date.between(r.start_date,r.end_date)]
                same_day = len(m[m.start_date == r.start_date])
                winners.append(dict(pressure=pressure,arm=arm,code=r.code,base_episode=r.episode_id,
                                    base_entry=r.start_date,base_exit=r.end_date,base_return=r.model_return,
                                    base_net_profit_twd=r.marked_pnl,same_day=cand.loc[m.index[m.start_date==r.start_date],"episode_id"].iloc[0] if same_day==1 else "",
                                    candidate_entries_in_window=len(m),
                                    first_candidate_entry=m.start_date.min() if len(m) else "",
                                    candidate_window_start_cohort_marked_pnl_twd=m.marked_pnl.sum() if len(m) else np.nan))
    for name, data, keys in (("account_metrics.csv",rates,["pressure"]),("annual_metrics.csv",annual,["pressure","year"]),("period_metrics.csv",spans,["pressure","period"])):
        frame = pd.DataFrame(data)
        b = frame[frame.arm.eq("0050")][keys+["multiple"]].rename(columns={"multiple":"0050_multiple"})
        frame = frame.merge(b,on=keys,how="left",validate="many_to_one")
        frame["relative_multiple_vs_0050"] = frame.multiple/frame["0050_multiple"]
        csv(OUT/name,frame)
    csv(OUT/"winner_matching.csv",winners)
    source_path = ledger("base","listed")
    _, orders, fills, _ = accounts["listed","base"]
    prepared = enrich_funnel_input(orders,panel,axes,source_path)
    funnel_result = LOCAL/"funnel_results"
    subprocess.run([sys.executable,str(OUT/"entry_funnel.py"),"--ledger",str(prepared),"--output",str(funnel_result),"--episodes",str(LOCAL/"episodes"/source_path.name/"position_episodes.csv.gz")],check=True)
    for name in ("entry_funnel.csv.gz","entry_funnel_by_year.csv","entry_funnel_by_market.csv","entry_funnel_by_delay.csv",
                 "entry_funnel_fill_groups.csv","entry_funnel_unmatched_episodes.csv.gz","entry_funnel_evidence.json"):
        shutil.copyfile(funnel_result/name,OUT/name)
    funnel = load_csv(OUT/"entry_funnel.csv.gz")
    summarize_path(fills,funnel,panel,axes)
    events = []
    for pressure in PRESSURES:
        for arm in ("delay","half"):
            d = load_csv(ledger(arm,pressure)/"overlay_events.csv.gz")
            d["year"] = d.date.str[:4]
            d["share_reduction"] = d.original_qty - d.applied_qty
            block = d.groupby(["year","action"]).agg(events=("date","size"),affected_stock_count=("code","nunique"),share_reduction=("share_reduction","sum")).reset_index()
            events.append(block.assign(pressure=pressure,arm=arm))
    csv(OUT/"candidate_actions.csv",pd.concat(events,ignore_index=True))
    verification["deployment_identity"] = deployed_identity()
    verification["historical_calendar_sha256"] = CALENDAR_SHA
    verification["panel_sha256"] = PANEL_SHA
    verification["locked_training_summary_sha256"] = sha(OUT/"TRAIN_TRIGGER_COUNTS.csv")
    verification["protocol_sha256"] = sha(OUT/"PROTOCOL.md")
    verification["reproduction_source_sha256"] = {
        name:sha((OUT/name)) for name in ("run_late_entry.py","analyze_late_entry.py","entry_funnel.py")
    }
    verification["2026"] = "SEALED"
    (OUT/"VERIFICATION.json").write_text(json.dumps(verification,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(pd.DataFrame(rates)[["pressure","arm","multiple","cagr","max_drawdown","closed","open","net_win_rate","median_net_return","mean_economic_cash"]].to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-only", action="store_true")
    if parser.parse_args().train_only:
        training_counts()
    else:
        main()
