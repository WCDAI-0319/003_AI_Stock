"""Independently reconcile stable sleeve accounts and compare the fixed controls."""
from bisect import bisect_right
import gzip
import json
from pathlib import Path
import pickle

import numpy as np
import pandas as pd

from run_stable import ARMS, PROFILES, LOCAL, OUT, RESULTS, ROOT, load, sha, write_json

PREV = RESULTS/"tw-entry-selection-market-longrun-20261117"
NOVELTY = RESULTS/"tw-native-routing62-exposure-matched-research-20261119"
HIGH = RESULTS/"tw-high-winrate-architecture-parameter-study-20261117"
SPLITS = {"2017–21": ("2017","2021"), "2022–23": ("2022","2023"), "2024–25": ("2024","2025")}
HIST_PANEL = ROOT/"DATA/local/c1-data-integrity-repair-20261021/panel.npz"
CLOCKS = ROOT/"DATA/calendars/historical.json"
PANEL_SHA = "81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08"
CAL_SHA = "5cd197edaeaaa230af356a2cd93a5ba1f561cbcec90bfbc23dba83286e9ecb9f"


def read_csv(path):
    return pd.read_csv(path, dtype={"code": str, "profile": str})


def table(name, rows):
    frame = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    frame.to_csv(OUT/name,index=False,lineterminator="\n")


def zipped(name, frame):
    with (OUT/name).open("wb") as stream, gzip.GzipFile(fileobj=stream, mode="wb", filename="", mtime=0) as zip_stream:
        zip_stream.write(frame.to_csv(index=False, lineterminator="\n",float_format="%.12g").encode())


def fingerprint_controls():
    ids = json.loads((PREV/"account_identities.json").read_bytes())
    high = json.loads((HIGH/"account_identities.json").read_bytes())
    comparison = read_csv(NOVELTY/"COMPARISON.csv").set_index(["mechanism","profile"])
    portable = ROOT/"CODE/portable193"
    deployed = json.loads((portable/"DEPLOYED_SOURCE.json").read_bytes())
    for name, digest in deployed["program_files"].items():
        assert sha(portable/name) == digest
    assert "outer_ticket_cap=15" in (portable/"planner193.py").read_text(encoding="utf-8")
    identity = {}
    for key in (f"{arm}_{p}" for arm in ("B0","0050") for p in PROFILES):
        arm,p = key.split("_")
        record = ids[key]
        assert record["path"] == high[key]["path"]
        assert record["result_sha256"] == high[key]["result_sha256"] == comparison.loc[(arm,p),"result_sha256"]
        folder = ROOT/record["path"]
        assert sha(folder/"result.pkl") == record["result_sha256"]
        for item in ("daily_account.csv","holdings.csv.gz","orders.csv.gz","fills.csv.gz"):
            assert sha(folder/item)==record["files"][item]
        identity[key]=dict(path=record["path"],result_sha256=record["result_sha256"],
                           ledger_sha256=record["files"]["daily_account.csv"],
                           regime_source="same historical 003 panel",
                           same_in_three_historical_reports=True)
    return identity, deployed


def metrics(episodes):
    r = episodes.model_return
    p = episodes.profit
    wins, losses = r[r>0], r[r<0]
    return dict(closed=len(r), win_rate=(r>0).mean() if len(r) else np.nan,
                gap_to_plan_A=.75-(r>0).mean() if len(r) else np.nan,
                median_net_profit_twd=p.median(), median_net_return=r.median(), mean_net_return=r.mean(),
                payoff=wins.mean()/-losses.mean() if len(wins) and len(losses) else np.nan,
                p05_return=r.quantile(.05), winners_ge20=int((r>=.20).sum()))


def verify_account(arm, profile, folder, panel, dates, codes, calendar, new):
    result=pickle.loads((folder/"result.pkl").read_bytes())
    daily=read_csv(folder/"daily_account.csv")
    orders, fills, holdings = (read_csv(folder/name) for name in ("orders.csv.gz","fills.csv.gz","holdings.csv.gz"))
    assert daily.date.to_list() == list(dates)
    assert (orders.signal_date < orders.date).all() and (fills.signal_date < fills.date).all()
    assert not orders.duplicated(["date","ticket_id"]).any()
    assert set(zip(fills.date,fills.ticket_id)) <= set(zip(orders.date,orders.ticket_id))
    assert (orders.settlement_date == orders.date.map(calendar)).all() and (fills.settlement_date == fills.date.map(calendar)).all()
    assert (fills.quantity > 0).all() and (fills.quantity == np.floor(fills.quantity)).all()
    nav_holdings=holdings.groupby("date").value.sum().reindex(daily.date,fill_value=0).to_numpy()
    np.testing.assert_allclose(daily.nav, daily.bank_cash + daily.receivables - daily.payables + nav_holdings, rtol=1.e-10,atol=1.e-4)
    taxes = np.where(fills.side.eq("SELL"),np.where(fills.code.eq("0050"),.001,.003)*fills.notional,0.)
    fees = np.maximum(fills.notional*.001425,np.where(fills.venue.eq("BOARD"),20,1))+taxes
    np.testing.assert_allclose(fees,fills.fee,rtol=1.e-10,atol=1.e-5)
    cash_delta=np.where(fills.side.eq("BUY"),-fills.notional-fills.fee,fills.notional-fills.fee)
    expected=np.cumsum(pd.Series(cash_delta,index=fills.date).groupby(level=0).sum().reindex(daily.date,fill_value=0))+1.e6
    np.testing.assert_allclose(daily.cash,expected,rtol=1.e-10,atol=1.e-4)
    assert daily.minimum_projected_balance.min()>=-1.e-5
    assert (daily.planned_buy_commitment<=daily.confirmed_buying_power_preopen+1.e-5).all()
    is_buy=fills.side.eq("BUY")
    assert (fills.price[is_buy]<=fills.limit_price[is_buy]+1.e-6).all()
    assert (fills.price[~is_buy]>=fills.limit_price[~is_buy]-1.e-6).all()
    di={d:i for i,d in enumerate(dates)}
    ci={c:i for i,c in enumerate(codes)}
    coords=fills.date.map(di), fills.code.map(ci)
    assert (fills.price <= panel["high"][coords]+1.e-6).all() and (fills.price >= panel["low"][coords]-1.e-6).all()
    if profile=="011":
        by=fills.groupby(["date","code"]).quantity.sum()
        for (d,c),q in by.items():
            assert q<=np.floor(panel["volume"][di[d],ci[c]]*.05)+1.e-6
    risk_audit={}
    if new:
        stable=read_csv(folder/"stable_state.csv")
        targets=read_csv(folder/"stable_targets.csv")
        assert (stable.signal_date < stable.date).all()
        assert (targets.first_signal_date <= targets.signal_date).all()
        assert (targets.signal_date < targets.date).all()
        assert (stable.new_targets <= (stable.expected_slots-stable.preexisting_slots).clip(lower=0)).all()
        assert not targets.code.str.startswith("0").any()
        assert stable.target_weight.max() <= 1+1.e-10
        cap=stable.pressure_cap_active
        if arm in ("P","LP"):
            assert cap.any()
            assert (stable.loc[cap,"target_weight"] <= .60+1.e-10).all()
            expected=np.minimum(stable.confirmed_before, np.maximum(0.,.60*stable.nav_preopen-stable.holdings_preopen))
            np.testing.assert_allclose(stable.loc[cap,"confirmed_after"],expected[cap],rtol=1.e-10,atol=1.e-5)
            reserved=daily.set_index("date").planned_buy_commitment.reindex(stable.date)
            assert (reserved.to_numpy()[cap] <= stable.confirmed_after.to_numpy()[cap]+1.e-5).all()
        else:
            assert not cap.any()
        if profile=="011":
            volume_plan=read_csv(folder/"preopen_capacity.csv")
            sent=volume_plan.groupby(["date","code"]).preopen_submitted.sum()
            caps=volume_plan.groupby(["date","code"]).preopen_limit.first().fillna(0.)
            assert (sent<=caps+1.e-6).all()
        # Confirm no extra new holdings admitted on the expectation of a same-day sale.
        holds_by_day={day: block.set_index("code").quantity for day,block in holdings.groupby("date")}
        buys=orders[orders.side.eq("BUY")].groupby("date")
        state=stable.set_index("date")
        for day, group in buys:
            previous=dates[di[day]-1]
            amounts=holds_by_day.get(previous,pd.Series(dtype=float))
            occupied=int(amounts.ge(1).sum())
            requested=group.groupby("code").quantity.sum()
            # submitted_quantity is present only on partly filled rows. For other rows the recorded quantity is the order size.
            if "submitted_quantity" in group:
                requested=group.submitted_quantity.fillna(group.quantity).groupby(group.code).sum()
            before=amounts.reindex(requested.index,fill_value=0.)
            n=int((before.lt(1) & (before+requested).ge(1)).sum())
            assert n<=max(0,int(state.loc[day,"expected_slots"])-occupied)
        risk_audit={"target_days":int(stable.new_targets.sum()),"pressure_days":int(cap.sum()),
                    "risk_budget_binds":int((cap & (stable.confirmed_after<stable.confirmed_before-1.e-5)).sum())}

    return result,daily,orders,fills,holdings,risk_audit


def opportunities(account, path, orders, fills, day_index, code_index, low):
    target=read_csv(path/"stable_targets.csv")
    state=read_csv(path/"stable_state.csv")
    submitted=orders[orders.side.eq("BUY")].groupby(["date","code"])
    planned=submitted.status.agg(lambda s:"|".join(sorted(set(s))))
    ceiling=submitted.limit_price.max()
    buys=fills[fills.side.eq("BUY")].groupby(["date","code"]).size()
    target=target.join(planned.rename("ticket_status"),on=["date","code"])
    target=target.join(buys.rename("fill_tickets"),on=["date","code"]).join(ceiling.rename("max_buy_limit"),on=["date","code"])
    target["placed"]=target.ticket_status.notna()
    target["filled"]=target.fill_tickets.fillna(0).gt(0)
    low_quote=low[target.date.map(day_index), target.code.map(code_index)]
    target["execution_evidence"]=np.select(
        [target.filled, target.placed & np.isfinite(low_quote) & (low_quote>target.max_buy_limit+1.e-7),
         target.placed, target.intended_at_planner],
        ["MODEL_FILL","NO_DAILY_LIMIT_TOUCH","MODEL_UNFILLED_OTHER","AFTER_PLANNER_NO_TICKET"],
        default="NO_MODEL_INTENT_PREOPEN_REASON_UNKNOWN")
    target["first_to_target_sessions"]=target.date.map(day_index)-target.first_eligible_session.map(day_index)
    target["year"]=target.date.str[:4]
    spells=target.groupby(["code","first_signal_date"],sort=False).agg(signals=("date","size"),
        first_selected=("date","min"),first_order=("date",lambda x:x[target.loc[x.index,"placed"]].min() if target.loc[x.index,"placed"].any() else None),
        first_fill=("date",lambda x:x[target.loc[x.index,"filled"]].min() if target.loc[x.index,"filled"].any() else None))
    spells=spells.reset_index()
    j=day_index
    spells["signal_to_fill_sessions"]=spells.first_fill.map(j)-spells.first_signal_date.map(j)
    spells["order_to_fill_sessions"]=spells.first_fill.map(j)-spells.first_order.map(j)
    spells["candidate_account"]=account
    target["candidate_account"]=account
    s=state.assign(year=state.date.str[:4]).groupby("year")[["eligible","pre_filter","gate_unknown","liquidity_pass","contraction_pass","filtered_pass","ranked_candidates","new_targets","planner_new_intents"]].sum()
    m=target.groupby("year")[["placed","filled"]].sum()
    return spells,target,s.join(m).reset_index().assign(account=account)


def main():
    assert sha(HIST_PANEL)==PANEL_SHA and sha(CLOCKS)==CAL_SHA
    with np.load(HIST_PANEL,allow_pickle=False) as file:
        panel={name:file[name] for name in ("dates","codes","high","low","volume")}
    dates,codes=(panel[k].astype(str) for k in ("dates","codes"))
    assert len(dates)==2194 and dates[-1]=="2025-12-31"
    day_index={d:i for i,d in enumerate(dates)}
    code_index={c:i for i,c in enumerate(codes)}
    clock=sorted(set(json.loads(CLOCKS.read_bytes())["dates"]))
    calendar={d:clock[bisect_right(clock,d)+1] for d in dates}
    positions=load("stable_episode_reconciliation",RESULTS/"tw-193-winner-loser-entry-features-20261112/position_episodes.py")
    old,deployed=fingerprint_controls()
    audited={};summary=[];annual=[];segments=[];ecos=[];big=[];navs=[];all_spells=[];all_targets=[];funnel=[]
    winners={}
    for profile in PROFILES:
        common_state=read_csv(LOCAL/f"C_{profile}_v2"/"stable_state.csv").set_index("date").market
        for arm in ("B0","0050",*ARMS):
            key=f"{arm}_{profile}"
            new=arm in ARMS
            wallet=LOCAL/f"{key}_v2" if new else ROOT/old[key]["path"]
            identity=old.get(key)
            if new:
                identity=json.loads((wallet/"STABLE_RECEIPT.json").read_bytes())
                assert sha(wallet/"result.pkl")==identity["result_sha256"]
                for fname,digest in identity["files"].items():
                    assert sha(wallet/fname)==digest,(key,fname)
                fp=identity["fingerprint"]
                assert fp["runner_sha256"]==sha(OUT/"run_stable.py") and fp["protocol_sha256"]==sha(OUT/"PROTOCOL.md")
            result,daily,orders,fills,holds,risk_audit=verify_account(arm,profile,wallet,panel,dates,codes,calendar,new)
            if new and profile=="011":
                training=read_csv(LOCAL/f"{key}_train_v2"/"daily_account.csv")
                tr_receipt=json.loads((LOCAL/f"{key}_train_v2"/"STABLE_RECEIPT.json").read_bytes())
                assert tr_receipt["fingerprint"]["runner_sha256"]==fp["runner_sha256"]
                assert tr_receipt["fingerprint"]["last_date"]<"2022-01-01"
                assert sha(LOCAL/f"{key}_train_v2"/"daily_account.csv")==tr_receipt["files"]["daily_account.csv"]
                pd.testing.assert_frame_equal(daily.iloc[:len(training)].reset_index(drop=True),training,check_exact=True)
                risk_audit["training_prefix_rows_equal"]=len(training)
            ep_dir=LOCAL/"episode_audit"/key
            if new:
                ep_dir.mkdir(parents=True,exist_ok=True)
                positions.L,positions.O=wallet,ep_dir
                positions.main()
            else:
                ep_dir=ROOT/"DATA/local"/PREV.name/"independent_episodes"/key
            episode=read_csv(ep_dir/"position_episodes.csv.gz")
            episode["end_date"]=episode.end_date.fillna("").astype(str)
            episode["profit"]=episode.sell_proceeds + episode.end_mark_value - episode.buy_cost
            closed=episode[episode.status.eq("CLOSED")]
            opened=episode[episode.status.eq("OPEN")]
            np.testing.assert_allclose(episode.profit.sum(),daily.nav.iloc[-1]-1.e6,rtol=1.e-10,atol=1.e-3)
            model=result["metrics"]
            labels=dict(arm=arm,profile=profile)
            summary.append(dict(**labels,multiple=model["asset_multiple"],cagr=model["cagr"],mdd=model["max_drawdown"],
                      open=len(opened),open_value_nav_share=opened.end_mark_value.sum()/daily.nav.iloc[-1],
                      exposure=daily.exposure.mean(),turnover=daily.turnover.sum(),fees=daily.fees.sum(),
                      order_tickets=len(orders),fill_tickets=len(fills),**metrics(closed)))
            for year,d in daily.groupby(daily.date.str[:4]):
                annual.append(dict(**labels,year=year,net_return=model["annual_returns"][year],
                                   exposure=d.exposure.mean(),turnover=d.turnover.sum(),
                                   **metrics(closed[closed.end_date.str[:4].eq(year)])))
            for window,(start,finish) in SPLITS.items():
                current=daily[daily.date.str[:4].between(start,finish)]
                before=daily[daily.date.str[:4].lt(start)]
                pre_nav=before.nav.iloc[-1] if len(before) else 1.e6
                values=current.nav.to_numpy()
                prior_peak=np.maximum.accumulate(np.r_[pre_nav,values])[1:]
                segments.append(dict(**labels,window=window,multiple=values[-1]/pre_nav,mdd=min(values/prior_peak-1),
                                      exposure=current.exposure.mean(),
                                      **metrics(closed[closed.end_date.str[:4].between(start,finish)])))
            if arm=="B0":
                winners[profile]=closed[closed.model_return.ge(.20)]
            if new:
                admitted=holds[holds.quantity.ge(1.)].groupby("code").date.apply(list).to_dict()
                matched=sum(any(row.start_date<=day<=row.end_date for day in admitted.get(row.code,())) for row in winners[profile].itertuples())
                risk_audit["B0_ge20_winners_with_one_share_day"]=matched
                risk_audit["B0_ge20_winners_eligible_to_match"]=len(winners[profile])
                state=read_csv(wallet/"stable_state.csv").set_index("date")
                pd.testing.assert_series_equal(state.market,common_state,check_exact=True)
                si,ta,fu=opportunities(key,wallet,orders,fills,day_index,code_index,panel["low"])
                all_spells.append(si);all_targets.append(ta);funnel.append(fu)
            for label,g in daily.assign(regime=daily.date.map(common_state).fillna(-1)).groupby("regime"):
                joined=closed[closed.start_date.isin(g.date)]
                ecos.append(dict(**labels,regime=int(label),days=len(g),median_day_return=g.daily_return.median(),
                                  exposure=g.exposure.mean(),**metrics(joined)))
            for rank,row in enumerate(episode.nlargest(8,"profit").itertuples(index=False),1):
                big.append(dict(**labels,rank=rank,code=row.code,entry=row.start_date,exit=row.end_date,
                                status=row.status,profit_twd=row.profit,net_return=row.model_return))
            navs.append(daily[["date","nav","cash","exposure","turnover","fees","drawdown"]].assign(**labels))
            audited[key]=dict(result_sha256=identity["result_sha256"],daily_sha256=sha(wallet/"daily_account.csv"),
                              episode_sha256=sha(ep_dir/"position_episodes.csv.gz"),
                              accounts_rows=len(daily),saved_control_reused=not new,**risk_audit)
            print(key,"independent audit passed",flush=True)
    k=pd.DataFrame(summary)
    k["frontier"]=False
    for profile,g in k[k.arm.isin(ARMS)].groupby("profile"):
        for i,row in g.iterrows():
            signs=g[["win_rate","cagr","mdd"]].subtract(row[["win_rate","cagr","mdd"]].astype(float)).astype(float)
            k.loc[i,"frontier"] = not ((signs.ge(0).all(axis=1)) & signs.gt(0).any(axis=1)).any()
    table("KPI.csv",k)
    y=pd.DataFrame(annual)
    b=y[y.arm.eq("0050")][["profile","year","net_return"]].rename(columns={"net_return":"net_return_0050"})
    y=y.merge(b,on=["profile","year"],validate="many_to_one")
    y["excess_arithmetic"]=y.net_return-y.net_return_0050
    table("ANNUAL_0050.csv",y)
    table("SEGMENTS.csv",segments)
    table("MARKET_STATE.csv",ecos)
    table("TOP_WINNERS.csv",big)
    delta=[]
    for profile,g in k[k.arm.isin(ARMS)].groupby("profile"):
        g=g.set_index("arm")
        for column in ("win_rate","cagr","mdd","exposure","turnover"):
            v=g[column]
            delta.append(dict(profile=profile,metric=column,liquidity_delta=v["L"]-v["C"],
                              pressure_delta=v["P"]-v["C"],liquidity_with_pressure=v["LP"]-v["P"],
                              pressure_with_liquidity=v["LP"]-v["L"],interaction=v["LP"]-v["P"]-v["L"]+v["C"]))
    table("FACTORIAL.csv",delta)
    table("ENTRY_FUNNEL.csv",pd.concat(funnel,ignore_index=True))
    zipped("ENTRY_SPELLS.csv.gz",pd.concat(all_spells,ignore_index=True))
    zipped("ENTRY_TARGETS.csv.gz",pd.concat(all_targets,ignore_index=True))
    zipped("DAILY_NAV.csv.gz",pd.concat(navs,ignore_index=True))
    write_json(OUT/"AUDIT.json",dict(holdout_2026="SEALED",panel_sha256=PANEL_SHA,calendar_sha256=CAL_SHA,
                    protocol_sha256=sha(OUT/"PROTOCOL.md"),historical_controls=old,
                    deployed_paper_identity=deployed,accounts=audited))
    print(k[["profile","arm","multiple","cagr","mdd","win_rate","closed","exposure","frontier"]].to_string(index=False))


if __name__=="__main__":
    main()
