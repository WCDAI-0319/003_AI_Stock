"""Audit the one-tick experiment and pair complete accounts and first entries."""
from bisect import bisect_right
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from replay_limit import OUT, ROOT, LOCAL, PREVIOUS, PRIOR_DATA, PROTOCOL_HASH, bind_source

sys.path.insert(0,str(PREVIOUS))
from audit_stable import CAL_SHA, CLOCKS, HIST_PANEL, PANEL_SHA, read_csv, verify_account

SPLITS = {
    "2017–25":("2017","2025"),
    "2017–21":("2017","2021"),
    "2022–25":("2022","2025"),
    "2022–23":("2022","2023"),
    "2024–25":("2024","2025"),
}


def verify_variant(original, variant, path, base_result):
    p = json.loads((path/"PRICE_RECEIPT.json").read_bytes())
    assert p["base_result_sha256"]==base_result
    assert p["variant"]==variant
    assert p["protocol_sha256"]==PROTOCOL_HASH
    assert p["adapter_sha256"] == original.sha(OUT/"replay_limit.py")
    assert p["stable_receipt_sha256"]==original.sha(path/"STABLE_RECEIPT.json")
    assert p["price_intents_sha256"]==original.sha(path/"PRICE_INTENTS.csv")
    s = json.loads((path/"STABLE_RECEIPT.json").read_bytes())
    assert s["result_sha256"]==p["result_sha256"]==original.sha(path/"result.pkl")
    assert s["fingerprint"]["profile_parameters"]==dict(send=.05,fill=.05,odd=True,slip=.001)
    for name,digest in s["files"].items():
        assert original.sha(path/name)==digest,name
    return p


def validate_prices(path, changes, dates, codes, panel, orders):
    sys.path.insert(0,str(ROOT/'CODE'))
    import repository_runtime  # locates the frozen engine
    from engine_activation import tick, round_price

    targets=read_csv(path/"stable_targets.csv")
    assert len(changes)>0
    assert not changes.duplicated(["date","code"]).any()
    idx = {d:i for i,d in enumerate(dates)}
    jdx = {c:i for i,c in enumerate(codes)}
    coords=(changes.date.map(idx)-1,changes.code.map(jdx))
    np.testing.assert_allclose(changes.preopen_mark,panel["close"][coords],rtol=1.e-12,atol=1.e-8)
    assert (changes.new_limit<=changes.legal_ceil+1.e-10).all()
    assert (changes.new_limit<=changes.preopen_mark+1.e-10).all()
    np.testing.assert_allclose(changes.delta, [tick(r.old_limit,r.code) for r in changes.itertuples()],
                               rtol=1.e-11,atol=1.e-10)
    for row in changes.itertuples(index=False):
        assert row.new_limit == round_price(row.new_limit, "BUY", row.code)
    buy = orders[orders.side.eq("BUY")][["date","code","limit_price","status","reserved_cash"]].copy()
    raised = buy.merge(changes,on=["date","code"],how="inner",validate="many_to_one")
    # The engine must emit the modified limit, rather than undoing it at lot splitting.
    np.testing.assert_allclose(raised.limit_price,raised.new_limit,rtol=1.e-12,atol=1.e-10)
    assert len(raised)>0
    assert len(changes.merge(targets,on=["date","code"],how="inner"))==len(changes)
    holdings=read_csv(path/"holdings.csv.gz")
    prior_session=changes.date.map(lambda d: str(dates[idx[d]-1]))
    before=holdings.set_index(["date","code"]).quantity
    q=before.reindex(pd.MultiIndex.from_arrays([prior_session,changes.code]),fill_value=0.)
    assert q.le(1.e-10).all()
    return raised


def metric_row(label, span, data, episodes):
    if data.empty:
        raise ValueError("empty window")
    first,last=SPLITS.get(span,(span,span))
    d=data[data.date.str[:4].between(first,last)]
    prior=data[data.date.str[:4].lt(first)]
    opening=1.e6 if prior.empty else prior.nav.iloc[-1]
    close=d.nav.iloc[-1]
    mark_start=pd.Timestamp(d.date.iloc[0] if prior.empty else prior.date.iloc[-1])
    elapsed=(pd.Timestamp(d.date.iloc[-1])-mark_start).days
    mult=close/opening
    peak=np.maximum.accumulate(np.r_[opening,d.nav.to_numpy()])[1:]
    e=episodes[(episodes.status=="CLOSED") & episodes.end_date.str[:4].between(first,last)]
    gain=e.model_return[e.model_return>0]
    loss=e.model_return[e.model_return<0]
    return dict(arm=label,window=span,first=d.date.iloc[0],last=d.date.iloc[-1],
                start_nav=opening,end_nav=close,multiple=mult,cagr=mult**(365.25/elapsed)-1,
                total_return=mult-1,max_drawdown=(d.nav.to_numpy()/peak-1).min(),
                closed=len(e),win_rate=(e.model_return>0).mean() if len(e) else np.nan,
                median_return=e.model_return.median(),p05_return=e.model_return.quantile(.05),
                payoff=gain.mean()/-loss.mean() if len(gain) and len(loss) else np.nan,
                fees_twd=d.fees.sum(),exposure=d.exposure.mean(),turnover=d.turnover.sum(),
                trade_tickets=int(d.fill_count.sum()),order_tickets=int(d.order_count.sum()),
                open_at_full_end=int(episodes.status.eq("OPEN").sum()) if span=="2017–25" else None)


def entrants(wallet, fills, episodes):
    targets=read_csv(wallet/"stable_targets.csv").sort_values(["date","code"])
    assert not targets.duplicated(["date","code"]).any()
    first_fill=(fills[fills.side.eq("BUY")].sort_values(["date","code","event_time","ticket_id"])
                .drop_duplicates(["date","code"]))
    first_fill=first_fill[["date","code","ticket_id","price","event_time"]]
    spells=targets[["date","code","first_signal_date"]].drop_duplicates(["code","first_signal_date"]).rename(columns={"date":"first_target"})
    filled=(targets.merge(first_fill,on=["date","code"],how="inner",validate="one_to_one")
            .drop_duplicates(["code","first_signal_date"]).rename(columns={"date":"first_filled"}))
    episode=episodes[["code","start_date","end_date","status","model_return","profit_twd"]]
    assert not episode.duplicated(["code","start_date"]).any()
    filled=filled.merge(episode,left_on=["code","first_filled"], right_on=["code","start_date"],validate="one_to_one")
    assert len(filled)==len(episodes)==len(first_fill.merge(targets,on=["date","code"],how="inner"))
    paired=spells.merge(filled[["code","first_signal_date","first_filled","ticket_id","price","end_date","status","model_return","profit_twd"]],
                       on=["code","first_signal_date"],how="left",validate="one_to_one")
    return paired


def paired_outcomes(orig, picked, dates):
    key=["code","first_signal_date"]
    paired=orig.merge(picked,on=key,how="outer",suffixes=("_original","_tick"),validate="one_to_one")
    o=paired.first_filled_original.notna()
    p=paired.first_filled_tick.notna()
    paired["match_type"]=np.select(
        [o&p,o,p],
        ["both_fill","original_only_fill","tick_only_fill"],default="neither_fill")
    ordinal={d:i for i,d in enumerate(dates)}
    paired["tick_fill_date_shift_sessions"]=paired.first_filled_tick.map(ordinal)-paired.first_filled_original.map(ordinal)
    paired["first_target_any"]=paired[["first_target_original","first_target_tick"]].fillna("9999-12-31").min(axis=1)
    summary=[]
    for label, (start,end) in {"2017–25":("2017","2025"),"2017–21":("2017","2021"),"2022–25":("2022","2025")}.items():
        selected=paired[paired.first_target_any.str[:4].between(start,end)]
        for match,sub in selected.groupby("match_type"):
            for version in ("original","tick"):
                completed=sub[sub[f"status_{version}"].eq("CLOSED")]
                returns=completed[f"model_return_{version}"]
                summary.append(dict(window=label,match_type=match,arm=version,n_spells=len(sub),
                                    n_fill=int(sub[f"first_filled_{version}"].notna().sum()),
                                    n_completed=len(completed),net_win_rate=(returns>0).mean() if len(returns) else np.nan,
                                    median_complete_net_return=returns.median(),
                                    mean_complete_profit_twd=completed[f"profit_twd_{version}"].mean()))
    return paired,summary


def funding_bridge(paths, accounts):
    rows=[]
    for span,(first,last) in SPLITS.items():
        keys={}
        for arm in ("original","one_tick"):
            daily,orders,fills,_=accounts[arm]
            state=read_csv(paths[arm]/"stable_state.csv")
            d=daily[daily.date.str[:4].between(first,last)].set_index("date")
            s=state[state.date.str[:4].between(first,last)].set_index("date")
            o=orders[orders.date.isin(d.index) & orders.side.eq("BUY")]
            f=fills[fills.date.isin(d.index) & fills.side.eq("BUY")]
            keys[arm]=set(zip(o.date,o.code))
            rows.append(dict(window=span,arm=arm,mean_confirmed_cash_twd=s.confirmed_before.mean(),
                             mean_buy_reservation_twd=d.planned_buy_commitment.mean(),
                             fraction_confirmed_reserved=d.planned_buy_commitment.sum()/d.confirmed_buying_power_preopen.sum(),
                             mean_unused_buying_power_twd=d.unreserved_buying_power_preopen.mean(),
                             mean_start_positions_at_least_one_share=s.preexisting_slots.mean(),
                             sessions_all_slots_occupied=int(s.preexisting_slots.ge(s.expected_slots).sum()),
                             zero_inventory_target_days=int(s.new_targets.sum()),
                             buy_ticket_count=len(o), buy_fill_count=len(f),
                             turnover=d.turnover.sum(),mean_exposure=d.exposure.mean()))
        common=len(keys["original"] & keys["one_tick"])
        rows[-2].update(buy_stock_days_in_common=common,buy_stock_days_only_in_arm=len(keys["original"])-common)
        rows[-1].update(buy_stock_days_in_common=common,buy_stock_days_only_in_arm=len(keys["one_tick"])-common)
    return pd.DataFrame(rows)


def save_zip(path,df):
    with path.open("wb") as stream, gzip.GzipFile(fileobj=stream,mode="wb",filename="",mtime=0) as compressed:
        compressed.write(df.to_csv(index=False,lineterminator="\n").encode("utf-8"))


def main():
    source,saved=bind_source()
    digest=saved["result_sha256"]
    assert source.sha(HIST_PANEL)==PANEL_SHA and source.sha(CLOCKS)==CAL_SHA
    with np.load(HIST_PANEL,allow_pickle=False) as z:
        panel={name:z[name] for name in ("dates","codes","close","low","high","volume")}
    dates,codes=(panel[k].astype(str) for k in ("dates","codes"))
    assert len(dates)==2194 and dates[-1]=="2025-12-31"
    calendar=sorted(set(json.loads(CLOCKS.read_bytes())["dates"]))
    due={day:calendar[bisect_right(calendar,day)+1] for day in dates}
    identities=json.loads((PREVIOUS/"AUDIT.json").read_bytes())["historical_controls"]
    original=LOCAL/"original"/"C_011_v2"
    picked=LOCAL/"one_tick"/"C_011_v2"
    train=LOCAL/"one_tick"/"C_011_train_v2"
    identity={label:verify_variant(source,label,p,digest) for label,p in (("original",original),("one_tick",picked))}
    verify_variant(source,"one_tick",train,digest)
    assert identity["original"]["result_sha256"]==digest
    assert identity["original"]["populated_price_intents"]==0
    paths={"original":original,"one_tick":picked,**{arm:ROOT/identities[f"{arm}_011"]["path"] for arm in ("B0","0050")}}
    prior_audit_base=ROOT/"DATA/local/tw-entry-selection-market-longrun-20261117/independent_episodes"
    independently=source.load("limit_independent_episodes",ROOT/"RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py")
    group,rows,dailies={},[],[]
    for name,wallet in paths.items():
        if name in ("B0","0050"):
            assert source.sha(wallet/"result.pkl")==identities[f"{name}_011"]["result_sha256"]
            assert source.sha(wallet/"daily_account.csv")==identities[f"{name}_011"]["ledger_sha256"]
        research=name in ("original","one_tick")
        _,d,o,f,h,stats=verify_account("C" if research else name,"011",wallet,panel,dates,codes,due,research)
        if name=="original":
            path=PRIOR_DATA/"episode_audit"/"C_011"
        elif name=="one_tick":
            path=LOCAL/"episode_audit"/name
            path.mkdir(parents=True,exist_ok=True)
            independently.L,independently.O=wallet,path
            independently.main()
        else:
            path=prior_audit_base/f"{name}_011"
        closed=read_csv(path/"position_episodes.csv.gz")
        closed["end_date"]=closed.end_date.fillna("").astype(str)
        closed["profit_twd"]=closed.sell_proceeds+closed.end_mark_value-closed.buy_cost
        np.testing.assert_allclose(closed.profit_twd.sum(),d.nav.iloc[-1]-1.e6,rtol=1.e-10,atol=1.e-3)
        rows.extend(metric_row(name,window,d,closed) for window in [*SPLITS,*map(str,range(2017,2026))])
        group[name]=(d,o,f,closed)
        dailies.append(d[["date","nav","cash","exposure","turnover","fees","drawdown"]].assign(arm=name))
        print(name,"account verified",flush=True)
    new,orders,_,_=group["one_tick"]
    target_compare=pd.read_csv(train/"daily_account.csv")
    pd.testing.assert_frame_equal(new.iloc[:len(target_compare)].reset_index(drop=True),target_compare,check_exact=True)
    changes=read_csv(picked/"PRICE_INTENTS.csv")
    assert len(changes)==identity["one_tick"]["populated_price_intents"]
    raised_orders=validate_prices(picked,changes,dates,codes,panel,orders)
    filled_status=raised_orders.status.isin(["FILLED","PARTIAL"])
    a=pd.DataFrame(rows)
    etf=a[a.arm.eq("0050")][["window","total_return"]].rename(columns={"total_return":"return_0050"})
    a=a.merge(etf,on="window",validate="many_to_one")
    a["excess_vs_0050"]=a.total_return-a.return_0050
    a.to_csv(OUT/"ACCOUNT_COMPARISON.csv",index=False,lineterminator="\n")
    save_zip(OUT/"DAILY_ACCOUNT.csv.gz",pd.concat(dailies,ignore_index=True))
    entries={arm:entrants(paths[arm],group[arm][2],group[arm][3]) for arm in ("original","one_tick")}
    paired,result=paired_outcomes(entries["original"],entries["one_tick"],dates)
    save_zip(OUT/"MATCHED_ENTRY_CHANGES.csv.gz",paired.sort_values(["first_target_any","code","first_signal_date"]))
    pd.DataFrame(result).to_csv(OUT/"ENTRY_OUTCOMES.csv",index=False,lineterminator="\n")
    raised_orders.to_csv(OUT/"RAISED_ORDER_AUDIT.csv",index=False,lineterminator="\n")
    funding_bridge(paths,group).to_csv(OUT/"FUNDING_AND_ORDER_BRIDGE.csv",index=False,lineterminator="\n")
    source.write_json(OUT/"EXECUTION_AUDIT.json",dict(
        baseline_exact_source_reused=digest,both_variant_identity=identity,holdout_2026="SEALED",
        matched_unchanged_controls=identities,protocol_sha256=PROTOCOL_HASH,
        panel_sha256=PANEL_SHA,historical_calendar_sha256=CAL_SHA,training_prefix_rows=len(target_compare),
        any_hist_price_after_2025=False,validated_flat_price_revisions=len(changes),
        actual_raised_model_tickets=len(raised_orders),raised_tickets_filled_or_partial=int(filled_status.sum()),
        closure_uses_assumptions="corrected frozen 011; actual order book UNKNOWN"))
    print(a[a.window.isin(["2017–25","2022–25","2024–25"])][["arm","window","multiple","cagr","max_drawdown","win_rate","exposure","trade_tickets"]].to_string(index=False))


if __name__=="__main__":
    main()
