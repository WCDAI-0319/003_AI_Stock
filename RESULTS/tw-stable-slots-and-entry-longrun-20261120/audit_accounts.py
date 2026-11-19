"""Reconcile the fixed 2×2 accounts and report costed and exposure-matched effects."""
from bisect import bisect_right
import gzip
import json
import sys

import numpy as np
import pandas as pd

from replay_slots import (CALENDAR, CAL_SHA, LOCAL, OUT, PANEL, PANEL_SHA, PREVIOUS,
                          PRIOR_DATA, PROTOCOL_SHA, ROOT, bind_source)

ARMS = ("C", "S", "E", "ES")
YEARS = tuple(map(str, range(2017, 2026)))
WINDOWS = {"2017–25": ("2017", "2025"), "2017–21": ("2017", "2021"),
           "2022–25": ("2022", "2025"), "2022–23": ("2022", "2023"),
           "2024–25": ("2024", "2025"), **{y: (y, y) for y in YEARS}}


def snapshot(path):
    return pd.read_csv(path, dtype={"code": str})


def write_frame(frame, name):
    if name.endswith(".gz"):
        with (OUT/name).open("wb") as stream, gzip.GzipFile(fileobj=stream, mode="wb", filename="", mtime=0) as data:
            data.write(frame.to_csv(index=False, lineterminator="\n").encode())
    else:
        frame.to_csv(OUT/name, index=False, lineterminator="\n")


def metric(arm, window, daily, episodes):
    first, last = WINDOWS[window]
    years = daily.date.str[:4]
    before = daily[years.lt(first)]
    d = daily[years.between(first, last)]
    start = 1.e6 if before.empty else before.nav.iloc[-1]
    mark_start = d.date.iloc[0] if before.empty else before.date.iloc[-1]
    end = d.nav.iloc[-1]
    days = (pd.Timestamp(d.date.iloc[-1])-pd.Timestamp(mark_start)).days
    peaks = np.maximum.accumulate(np.r_[start, d.nav.to_numpy()])[1:]
    closed = episodes[episodes.status.eq("CLOSED") & episodes.end_date.str[:4].between(first, last)]
    r = closed.model_return
    return dict(arm=arm, window=window, start_nav=start, end_nav=end, multiple=end/start,
                total_return=end/start-1, cagr=(end/start)**(365.25/days)-1,
                max_drawdown=(d.nav.to_numpy()/peaks-1).min(), closed=len(r),
                win_rate=float(r.gt(0).mean()) if len(r) else np.nan,
                median_net_return=r.median(), p05_net_return=r.quantile(.05),
                p95_net_return=r.quantile(.95), median_net_pnl_twd=closed.profit_twd.median(),
                fees_twd=d.fees.sum(), exposure=d.exposure.mean(),
                avg_confirmed_cash_twd=d.confirmed_buying_power_preopen.mean(),
                avg_unreserved_cash_twd=d.unreserved_buying_power_preopen.mean(),
                avg_unreserved_cash_nav=(d.unreserved_buying_power_preopen/d.nav.shift().fillna(start)).mean(),
                modeled_fill_tickets=int(d.fill_count.sum()),
                open_at_full_end=int(episodes.status.eq("OPEN").sum()) if window=="2017–25" else None)


def verify_variant(source, wallet, arm, stage, base):
    info = json.loads((wallet/"VARIANT_RECEIPT.json").read_bytes())
    assert (info["arm"], info["stage"], info["base_result_sha256"]) == (arm, stage, base)
    assert info["protocol_sha256"] == PROTOCOL_SHA
    assert info["adapter_sha256"] == source.sha(OUT/"replay_slots.py")
    assert info["early_signal_sha256"] == (source.sha(OUT/"early_signal.py") if "E" in arm else None)
    assert info["stable_receipt_sha256"] == source.sha(wallet/"STABLE_RECEIPT.json")
    assert info["cleanup_intents_sha256"] == source.sha(wallet/"CLEANUP_INTENTS.csv")
    s = json.loads((wallet/"STABLE_RECEIPT.json").read_bytes())
    assert s["result_sha256"] == info["result_sha256"] == source.sha(wallet/"result.pkl")
    assert s["fingerprint"]["profile_parameters"] == dict(send=.05, fill=.05, odd=True, slip=.001)
    assert s["fingerprint"]["runner_sha256"] == source.sha(PREVIOUS/"run_stable.py")
    assert s["fingerprint"]["last_date"] == ("2021-12-30" if stage=="train" else "2025-12-31")
    for name, digest in s["files"].items():
        assert source.sha(wallet/name) == digest, (arm,stage,name)
    return info


def reconcile_cleanup(path, orders, fills, holds, panel, dates, codes):
    sys.path.insert(0,str(ROOT/"CODE"))
    import repository_runtime  # initializes the archived engine path
    from engine_activation import round_price
    trace = snapshot(path/"CLEANUP_INTENTS.csv")
    assert not trace.duplicated(["date","code"]).any()
    if trace.empty:
        return trace.assign(status=pd.Series(dtype=str), quantity_filled=pd.Series(dtype=float),
                            action_event=pd.Series(dtype=bool), close_units=pd.Series(dtype=float),
                            slot_released=pd.Series(dtype=bool), first_preopen_reusable=pd.Series(dtype=str))
    assert trace.age.ge(3).all() and trace.quantity.between(1,99).all()
    assert trace.nav_share.le(.0025).all()
    di = {d:i for i,d in enumerate(dates)}
    ci = {c:i for i,c in enumerate(codes)}
    coord = trace.date.map(di).astype(int)-1, trace.code.map(ci).astype(int)
    np.testing.assert_allclose(trace.mark, panel["close"][coord], rtol=0, atol=1.e-8)
    np.testing.assert_allclose(trace.prior_volume, panel["volume"][coord], rtol=0, atol=1.e-6)
    trace["limit_price"] = [round_price(row.raw_limit, "SELL", row.code) for row in trace.itertuples()]
    placed = orders[orders.side.eq("SELL")][["date","code","ticket_id","status","limit_price"]]
    placed = placed.merge(trace[["date","code"]],on=["date","code"],how="inner")
    merged = trace.merge(placed,on=["date","code"],how="left",validate="one_to_one",suffixes=("_expected",""))
    sent = merged.ticket_id.notna()
    np.testing.assert_allclose(merged.loc[sent,"limit_price"], merged.loc[sent,"limit_price_expected"], atol=1.e-8)
    actual = fills[fills.side.eq("SELL")][["date","code","ticket_id","quantity","notional","fee"]]
    merged = merged.merge(actual,on=["date","code","ticket_id"],how="left",suffixes=("_intended","_filled"),validate="one_to_one")
    merged["status"] = merged.status.fillna("NO_SUBMITTED_TICKET")
    merged["quantity_filled"] = merged.quantity_filled.fillna(0.)
    acts = panel["actions"][trace.date.map(di).astype(int),trace.code.map(ci).astype(int)]
    merged["action_event"] = ~np.isclose(acts,1.,rtol=0,atol=1.e-12)
    assert merged.loc[merged.action_event,"quantity_filled"].eq(0).all()
    positions = holds.set_index(["date","code"]).quantity
    for row in trace.itertuples():
        ordinal = di[row.date]-1
        code_index = ci[row.code]
        while ordinal>=0 and positions.get((dates[ordinal],row.code),0.)>1.e-10:
            assert np.isclose(panel["actions"][ordinal,code_index],1.,rtol=0,atol=1.e-12)
            ordinal -= 1
    end = positions.reindex(pd.MultiIndex.from_frame(trace[["date","code"]]),fill_value=0.).to_numpy()
    merged["close_units"] = end
    merged["slot_released"] = merged.quantity_filled.gt(0) & merged.close_units.lt(1.)
    merged["first_preopen_reusable"] = merged.date.map({x:y for x,y in zip(dates,dates[1:])}).where(merged.slot_released)
    return merged


def first_entrants(arm, wallet, fills, panel, dates, codes, original_targets):
    target = snapshot(wallet/"stable_targets.csv").sort_values(["date","code"])
    fills = fills[fills.side.eq("BUY")].groupby(["date","code"]).size()
    target["model_filled"] = fills.reindex(pd.MultiIndex.from_frame(target[["date","code"]]),fill_value=0).to_numpy()>0
    filled = target[target.model_filled].groupby(["code","first_signal_date"]).date.min()
    first = target.drop_duplicates(["code","first_signal_date"]).copy()
    first["first_modeled_fill"] = filled.reindex(pd.MultiIndex.from_frame(first[["code","first_signal_date"]])).to_numpy()
    di = {d:i for i,d in enumerate(dates)}
    ci = {c:i for i,c in enumerate(codes)}
    benchmark = ci["0050"]
    for record in first.itertuples():
        t, i = di[record.date], ci[record.code]
        c_dates = original_targets.get(record.code, np.array([], dtype=int))
        current = c_dates.searchsorted(t)
        lag = c_dates[current]-t if current<len(c_dates) else -1
        result = dict(arm=arm, date=record.date, code=record.code, signal_date=record.signal_date,
                      eligibility_start=record.first_signal_date, modeled_fill_date=record.first_modeled_fill,
                      next_C_target_lag_0_20=lag if 0<=lag<=20 else np.nan,
                      prior_C_target_within_20=bool(current>0 and t-c_dates[current-1]<=20))
        if t >= 11:
            trailing = panel["close"][t-11:t,i]
            volume = panel["volume"][t-11:t,i]
            action = panel["actions"][t-10:t,i]
            if ((np.isfinite(trailing)&(trailing>0)&np.isfinite(volume)&(volume>0)).all()
                    and np.isclose(action,1.,rtol=0,atol=1.e-12).all()):
                result["prior_signal_10d_return"] = trailing[-1]/trailing[0]-1
        for h in (5,10,20):
            # 100-share diagnostic fixes the minimum odd commission scale.
            if t+h >= len(dates):
                status = "OUTSIDE_HISTORICAL_WINDOW"
            else:
                rows = slice(t,t+h+1)
                close = panel["close"][rows][:,[i,benchmark]]
                volume = panel["volume"][rows][:,[i,benchmark]]
                opening = panel["open"][t,[i,benchmark]]
                action = panel["actions"][rows][:,[i,benchmark]]
                if not (np.isfinite(close).all() and np.isfinite(volume).all() and np.isfinite(opening).all()
                        and (close>0).all() and (volume>0).all() and (opening>0).all()):
                    status = "UNKNOWN_PRICE_OR_VOLUME"
                elif not np.isclose(action,1.,rtol=0,atol=1.e-12).all():
                    status = "UNKNOWN_ACTION_ENTITLEMENT"
                else:
                    start, end = 100*opening, 100*close[-1]
                    buy_fee = np.maximum(start*.001425, 1.)
                    sell_fee = np.maximum(end*.001425, 1.)+end*np.array([.003,.001])
                    stock, etf = (end-sell_fee)/(start+buy_fee)-1
                    result.update({f"stock_net_{h}":stock, f"etf_net_{h}":etf, f"excess_{h}":stock-etf})
                    status = "KNOWN_PRICE_PROXY"
            result[f"status_{h}"] = status
        yield result


def compare_effects(a):
    out = []
    props = ["cagr","total_return","max_drawdown","win_rate","exposure","fees_twd","avg_unreserved_cash_twd"]
    for window in WINDOWS:
        x = a[a.window.eq(window)].set_index("arm")[props]
        effects = {"S−C":x.loc["S"]-x.loc["C"], "E−C":x.loc["E"]-x.loc["C"],
                   "ES−E":x.loc["ES"]-x.loc["E"], "ES−S":x.loc["ES"]-x.loc["S"],
                   "交互":x.loc["ES"]-x.loc["E"]-x.loc["S"]+x.loc["C"]}
        out.extend(dict(window=window, effect=label, **delta.to_dict()) for label,delta in effects.items())
    return pd.DataFrame(out)


def main():
    source, c = bind_source()
    stable = source.load("prior_slots_audit", PREVIOUS/"audit_stable.py")
    controls = stable.fingerprint_controls()[0]
    saved = json.loads((PREVIOUS/"AUDIT.json").read_bytes())
    episodes_tool = source.load("slots_independent_episodes",
                                ROOT/"RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py")
    with np.load(PANEL,allow_pickle=False) as data:
        panel = {name:data[name] for name in ("dates","codes","open","high","low","close","volume","actions")}
    dates, codes = (panel[k].astype(str) for k in ("dates","codes"))
    assert len(dates)==2194 and dates[-1]=="2025-12-31"
    clocks = sorted(set(json.loads(CALENDAR.read_bytes())["dates"]))
    settlement = {d:clocks[bisect_right(clocks,d)+1] for d in dates}
    paths = {"C":PRIOR_DATA/"C_011_v2", **{a:LOCAL/f"{a}_011_v2" for a in ARMS[1:]},
             **{a:ROOT/controls[f"{a}_011"]["path"] for a in ("B0","0050")}}
    identity, accounts, stats, episodes, fills, summary, cleanup = {}, {}, {}, {}, {}, [], []
    for arm,path in paths.items():
        if arm in ARMS[1:]:
            manifest = verify_variant(source,path,arm,"full",c["result_sha256"])
            training = LOCAL/f"{arm}_011_train_v2"
            tr = verify_variant(source,training,arm,"train",c["result_sha256"])
            training_daily = snapshot(training/"daily_account.csv")
            stats[arm] = dict(full=manifest, training=tr, training_prefix_rows=len(training_daily))
        else:
            manifest = (c if arm=="C" else controls[f"{arm}_011"])
        identity[arm] = dict(result_sha256=manifest["result_sha256"], daily_sha256=source.sha(path/"daily_account.csv"))
        if arm=="C":
            assert identity[arm]["daily_sha256"] == saved["accounts"]["C_011"]["daily_sha256"]
            for name,digest in c["files"].items():
                assert source.sha(path/name)==digest, name
        _, daily, orders, fill, holds, state = stable.verify_account(arm,"011",path,panel,dates,codes,settlement,arm in ARMS)
        accounts[arm], fills[arm] = daily, fill
        if arm in ARMS[1:]:
            pd.testing.assert_frame_equal(daily.iloc[:len(training_daily)].reset_index(drop=True),training_daily,check_exact=True)
            for key in ("stable_state.csv","stable_targets.csv","CLEANUP_INTENTS.csv"):
                train_rows, full_rows = snapshot(training/key), snapshot(path/key)
                pd.testing.assert_frame_equal(full_rows[full_rows.date.le("2021-12-31")].reset_index(drop=True),
                                              train_rows,check_exact=False,rtol=1.e-11,atol=1.e-10,check_dtype=False)
            ep_path = LOCAL/"episode_audit"/arm
            ep_path.mkdir(parents=True,exist_ok=True)
            episodes_tool.L, episodes_tool.O = path, ep_path
            episodes_tool.main()
            if "S" in arm:
                trace = reconcile_cleanup(path,orders,fill,holds,panel,dates,codes)
                assert len(trace)==manifest["cleanup_intents"]
                cleanup.append(trace.assign(arm=arm))
            stats[arm].update(state)
        elif arm=="C":
            ep_path = PRIOR_DATA/"episode_audit"/"C_011"
            assert source.sha(ep_path/"position_episodes.csv.gz") == saved["accounts"]["C_011"]["episode_sha256"]
        else:
            ep_path = ROOT/"DATA/local/tw-entry-selection-market-longrun-20261117/independent_episodes"/f"{arm}_011"
        ep = snapshot(ep_path/"position_episodes.csv.gz")
        identity[arm]["episode_sha256"] = source.sha(ep_path/"position_episodes.csv.gz")
        ep["end_date"] = ep.end_date.fillna("").astype(str)
        ep["profit_twd"] = ep.sell_proceeds+ep.end_mark_value-ep.buy_cost
        np.testing.assert_allclose(ep.profit_twd.sum(),daily.nav.iloc[-1]-1.e6,rtol=1.e-10,atol=1.e-3)
        episodes[arm] = ep
        summary.extend(metric(arm,w,daily,ep) for w in WINDOWS)
    a = pd.DataFrame(summary)
    for ref in ("B0","0050"):
        by_window = a[a.arm.eq(ref)].set_index("window")
        a[f"return_gap_{ref}"] = a.total_return-a.window.map(by_window.total_return)
        a[f"cagr_gap_{ref}"] = a.cagr-a.window.map(by_window.cagr)
    write_frame(a,"ACCOUNT_COMPARISON.csv")
    write_frame(compare_effects(a),"FACTORIAL_EFFECTS.csv")
    reference = accounts["0050"].nav.pct_change().fillna(0.)
    empty = episodes["0050"].iloc[:0]
    curves, matched, sensitivity = [], [], []
    for arm, daily in accounts.items():
        curve = daily[["date","nav","exposure","fees","drawdown","unreserved_buying_power_preopen"]].copy()
        curve["same_exposure_etf_nav"] = (1.+daily.exposure.shift().fillna(0.)*reference).cumprod()*1.e6
        curve["cash_comparator_nav"] = 1.e6
        curves.append(curve.assign(arm=arm))
        repl = daily.assign(nav=curve.same_exposure_etf_nav,fees=0.,fill_count=0)
        for window in WINDOWS:
            ratio = metric(arm,window,repl,empty)
            actual = a[a.arm.eq(arm)&a.window.eq(window)].iloc[0]
            matched.append(dict(arm=arm,window=window,account_return=actual.total_return,
                                same_exposure_etf_return=ratio["total_return"],same_exposure_etf_cagr=ratio["cagr"],
                                same_exposure_etf_mdd=ratio["max_drawdown"],cash_return=0.,
                                account_minus_same_exposure=actual.total_return-ratio["total_return"]))
        for span in ("2017–25","2022–25"):
            first,last = WINDOWS[span]
            yr = a[a.arm.eq(arm)&a.window.isin(YEARS)&a.window.between(first,last)].set_index("window")
            strongest = yr.total_return.idxmax()
            keep = yr.index[yr.index!=strongest]
            result = dict(arm=arm,window=span,removed_year=strongest,removed_return=yr.loc[strongest,"total_return"],
                          years_beating_0050=int(yr.return_gap_0050.gt(0).sum()),years=len(yr))
            result["own_multiple"] = yr.loc[keep,"multiple"].prod()
            for x in ("B0","0050"):
                result[f"{x}_same_years_multiple"] = a[a.arm.eq(x)&a.window.isin(keep)].multiple.prod()
            sensitivity.append(result)
    write_frame(pd.concat(curves,ignore_index=True),"DAILY_CURVES.csv.gz")
    write_frame(pd.DataFrame(matched),"EXPOSURE_MATCH.csv")
    write_frame(pd.DataFrame(sensitivity),"EXCLUDE_BEST_YEAR.csv")
    write_frame(pd.concat(cleanup,ignore_index=True),"CLEANUP_EXECUTION.csv")
    date_axis = {d:t for t,d in enumerate(dates)}
    original = snapshot(paths["C"]/"stable_targets.csv")
    c_targets = {code:np.sort(group.date.map(date_axis).to_numpy()) for code,group in original.groupby("code")}
    entry = pd.DataFrame(row for arm in ARMS for row in first_entrants(arm,paths[arm],fills[arm],panel,dates,codes,c_targets))
    write_frame(entry,"FIRST_TARGET_DIAGNOSTICS.csv.gz")
    e_table = []
    for arm,group in entry.groupby("arm"):
        for window in ("2017–25","2017–21","2022–25"):
            start, end = WINDOWS[window]
            block = group[group.date.str[:4].between(start,end)]
            before_c = block.next_C_target_lag_0_20.between(1,20)&~block.prior_C_target_within_20
            for h in (5,10,20):
                valid = block[f"status_{h}"].eq("KNOWN_PRICE_PROXY")
                e = block.loc[valid,f"stock_net_{h}"]
                x = block.loc[valid,f"excess_{h}"]
                e_table.append(dict(arm=arm,window=window,horizon=h,targets=len(block),known=int(valid.sum()),
                                    unknown_entitlements=int(block[f"status_{h}"].eq("UNKNOWN_ACTION_ENTITLEMENT").sum()),
                                    unknown_price_or_volume=int(block[f"status_{h}"].eq("UNKNOWN_PRICE_OR_VOLUME").sum()),
                                    end_truncated=int(block[f"status_{h}"].eq("OUTSIDE_HISTORICAL_WINDOW").sum()),
                                    modeled_filled=int(block.modeled_fill_date.notna().sum()),
                                    earlier_than_C_subset=int(before_c.sum()),
                                    earlier_than_C_median_lead=block.loc[before_c,"next_C_target_lag_0_20"].median(),
                                    median_net_return=e.median(),positive_rate=e.gt(0).mean() if len(e) else np.nan,
                                    median_excess_vs_0050=x.median(),down_and_under_0050=int((e.lt(0)&x.lt(0)).sum()),
                                    p05_net_return=e.quantile(.05),p95_net_return=e.quantile(.95)))
    write_frame(pd.DataFrame(e_table),"FIRST_TARGET_SUMMARY.csv")
    lead = entry.copy()
    lead["prior_gain_group"] = pd.cut(
        lead.prior_signal_10d_return.round(10), [-np.inf,0,.05,.1,np.inf],
        labels=["<=0%","0–5%","5–10%",">10%"]).astype(object).fillna("UNKNOWN")
    chase = []
    for arm, full in lead.groupby("arm"):
        for window in ("2017–25","2022–25"):
            start, end = WINDOWS[window]
            sample = full[full.date.str[:4].between(start,end)]
            for band,g in sample.groupby("prior_gain_group",sort=True):
                r, excess = g.stock_net_5, g.excess_5
                chase.append(dict(arm=arm,window=window,prior_10d_gain_group=band,candidates=len(g),
                                  known5=int(r.notna().sum()), loss5=int(r.lt(0).sum()),
                                  down_and_under_0050_5=int((r.lt(0)&excess.lt(0)).sum()),
                                  median_net5=r.median(), p05_net5=r.quantile(.05)))
    write_frame(pd.DataFrame(chase),"PRE_ENTRY_RUNUP.csv")
    outputs = ["ACCOUNT_COMPARISON.csv","FACTORIAL_EFFECTS.csv","DAILY_CURVES.csv.gz","EXPOSURE_MATCH.csv",
               "EXCLUDE_BEST_YEAR.csv","CLEANUP_EXECUTION.csv","FIRST_TARGET_DIAGNOSTICS.csv.gz","FIRST_TARGET_SUMMARY.csv",
               "PRE_ENTRY_RUNUP.csv"]
    source.write_json(OUT/"ACCOUNT_AUDIT.json",dict(
        holdout_2026="SEALED", first_date=str(dates[0]), last_date=str(dates[-1]),
        panel_sha256=PANEL_SHA, calendar_sha256=CAL_SHA, protocol_sha256=PROTOCOL_SHA,
        independent_checker_sha256=source.sha(PREVIOUS/"audit_stable.py"),
        inputs=identity, variant_receipts=stats, outputs={name:source.sha(OUT/name) for name in outputs}))
    print(a[a.window.isin(["2017–25","2022–25"])][["arm","window","multiple","cagr","max_drawdown","closed","win_rate","exposure"]].to_string(index=False))


if __name__ == "__main__":
    main()
