"""Reconcile all four strategy accounts and the matched benchmark paths."""
import json

import numpy as np
import pandas as pd

from replay_refill import OUT,ROOT,LOCAL,PARAMETERS,archived,base,digest,save_csv,write_json
from summarize_b0 import WINDOWS,period,read_nav,table

CASES=("OHLC","OLHC")
KEYS=("ADD","REFILL","BENCH")
PATH_PANEL=ROOT/"DATA/local/c1-data-integrity-repair-20261021/panel.npz"


def wallet(name):
    folder=LOCAL/name
    proof=json.loads((folder/"VERIFIED.json").read_bytes())
    assert proof["sessions"]==2194
    assert proof["fingerprint"]["historical_holdout_2026"]=="SEALED"
    assert proof["fingerprint"]["execution"]==PARAMETERS
    assert proof["fingerprint"]["plan_sha"]==digest(OUT/"PROTOCOL.md")
    assert proof["fingerprint"]["adapter_sha"]==digest(OUT/"refill.py")
    for file,sha in proof["files"].items():
        assert digest(folder/file)==sha,file
    return folder,proof


def verify_refills(path,folder,daily,quotes):
    fills=base.read_csv(folder/"fills.csv.gz")
    orders=base.read_csv(folder/"orders.csv.gz")
    trace=base.read_csv(folder/"refill_trace.csv.gz")
    proposals=base.read_csv(folder/"frozen_shortfall.csv.gz")
    extra=orders[orders["refill"].eq(True)]
    actual=fills[fills["refill"].eq(True)]
    native=fills[fills.side.eq("SELL")]
    assert not native["refill"].eq(True).any()
    assert set(zip(extra.date,extra.ticket_id))==set(zip(trace.date,trace.ticket_id))
    assert set(zip(actual.date,actual.ticket_id))==set(zip(trace.loc[trace.filled_qty.gt(0),"date"],trace.loc[trace.filled_qty.gt(0),"ticket_id"]))
    assert trace.signal_date.lt(trace.date).all()
    assert actual.price_source.eq("SALE_FUNDED_DECLARED_PATH").all()
    std=actual.set_index(["date","ticket_id"])
    traces=trace[trace.filled_qty.gt(0)].set_index(["date","ticket_id"])
    for a,b in (("quantity","filled_qty"),("price","model_price"),("fee","fee"),("notional","notional"),("activation_time","event_time")):
        np.testing.assert_allclose(std[a].reindex(traces.index),traces[b],rtol=1e-10,atol=1e-8)
    assert (trace.filled_qty>=0).all() and trace.filled_qty.le(trace.sent_qty).all()
    assert trace.model_price.le(trace.limit+1e-8).all()
    assert trace.event_time.gt(trace.last_source_sell_time).all()
    assert trace.reserve_at_limit.le(trace.book_free_before_order+1e-5).all()
    assert trace.reserve_at_limit.le(trace.sale_credit_before_order+1e-5).all()
    assert trace.total_sent_for_code.le(trace.send_cap).all()
    assert trace.total_sent_for_code.le(trace.prior_intent_desired).all()
    assert trace.loc[trace.before_qty.lt(1.) & trace.combined_occupied_slots.ge(15.),"sent_qty"].empty or (
        trace.loc[trace.before_qty.lt(1.) & trace.combined_occupied_slots.ge(15.),"native_sent_for_code"]>0).all()
    assert trace.loc[trace.venue.eq("BOARD"),"event_time"].le(3.).all()
    assert trace.loc[trace.venue.eq("ODD_INTRADAY"),"date"].ge("2020-10-26").all()
    assert trace.loc[trace.venue.eq("ODD_INTRADAY"),"event_time"].between(3*10/270,3.).all()
    assert trace.loc[trace.venue.eq("ODD_AFTERHOURS"),"event_time"].eq(4.).all()
    assert trace.loc[trace.venue.eq("ODD_AFTERHOURS"),"date"].lt("2020-10-26").all()
    observed_orders=orders.assign(sent=orders.submitted_quantity.fillna(orders.quantity))
    sent_total=observed_orders.groupby(["date","code"]).sent.sum()
    observed=trace.sort_values(["date","ticket_id"]).drop_duplicates(["date","code"],keep="last")
    price_history={code:quotes.xs(code,level="code") for code in observed.code.unique()}
    for row in observed.itertuples(index=False):
        ix=(row.date,row.code)
        assert sent_total.loc[ix]==row.total_sent_for_code
        assert row.total_sent_for_code<=row.prior_intent_desired
        part=price_history[row.code].loc[:row.date].iloc[-21:-1]
        valid=part.close.gt(0.)&part.volume.gt(0.)&np.isfinite(part.close)&np.isfinite(part.volume)
        assert len(part)==20 and valid.iloc[-1] and valid.sum()>=15
        cap=int(np.floor(.05*part.volume[valid].mean()))
        assert row.send_cap==cap and row.total_sent_for_code<=cap
    by_code=trace.groupby(["date","code"]).sent_qty.sum()
    frozen=proposals.set_index(["date","code"])
    assert not frozen.index.duplicated().any()
    assert by_code.le(frozen.shortage_qty.reindex(by_code.index)).all()
    assert ((frozen.extra_sent_qty<=frozen.shortage_qty)&(frozen.extra_filled_qty<=frozen.extra_sent_qty)).all()
    assert ((frozen.extra_sent_qty.eq(0)) | (frozen.extra_sent_qty+frozen.native_sent_qty<=frozen.known_send_cap)).all()
    sales=native.set_index(["date","ticket_id"]).sort_index()
    assert not sales.index.duplicated().any()
    for d, rows in trace.groupby("date",sort=False):
        before_spend=0.
        for row in rows.itertuples(index=False):
            subset=sales.loc[[(d,int(x)) for x in str(row.prior_native_sell_ids).split("|")]]
            assert subset.settlement_date.eq(row.due).all()
            assert subset.event_time.lt(row.event_time).all()
            np.testing.assert_allclose(row.prior_sale_net,(subset.notional-subset.fee).sum(),rtol=1e-10,atol=1e-5)
            np.testing.assert_allclose(row.prior_refill_spent,before_spend,rtol=1e-10,atol=1e-5)
            before_spend+=row.notional+row.fee
        np.testing.assert_allclose(before_spend, rows.notional.sum()+rows.fee.sum(),rtol=1e-10,atol=1e-5)
    d=actual.join(quotes,on=["date","code"],validate="m:1")
    assert d["close"].notna().all()
    # This is the trade-day mark contribution only. Later balances and inherited
    # holdings stay in the residual difference, alongside changed native fills.
    signed=(d["close"]-d["price"])*d["quantity"]-d["fee"]
    direct=signed.groupby(d.date).sum().reindex(daily.index,fill_value=0.)
    for a in (trace,actual,frozen):
        assert len(a)>0
    trace.insert(0,"path",path)
    return trace,direct


def final():
    assert digest(PATH_PANEL)==base.PANEL_SHA
    with np.load(PATH_PANEL,allow_pickle=False) as z:
        idx=pd.MultiIndex.from_product([z["dates"].astype(str),z["codes"].astype(str)],names=["date","code"])
        quotes=pd.DataFrame({"close":z["close"].flatten(),"volume":z["volume"].flatten()},index=idx)
    epi=base.load("refill_episodes",ROOT/"RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py")
    days=[]; debt=[]; output=[]; history=[]; trace=[]; accounts={}; attributions=[]; stock_deltas=[]; comparison=[]
    for path in CASES:
        folders={}
        series={}
        for arm in KEYS:
            f,proof=wallet(f"{arm}_{path}")
            folders[arm]=f
            series[arm]=read_nav(f)
            accounts[f"{arm}_{path}"]=dict(receipt=digest(f/"VERIFIED.json"),
                daily=digest(f/"daily_account.csv"),fills=digest(f/"fills.csv.gz"),orders=digest(f/"orders.csv.gz"),
                archive_parity=proof["archive_parity"])
            if path=="OHLC" and arm in ("ADD","BENCH"):
                assert proof["archive_parity"] and digest(archived(arm)/"daily_account.csv")==digest(f/"daily_account.csv")
                folders[arm]=archived(arm)
        bench=read_nav(folders["BENCH"])
        reference=read_nav(folders["ADD"])
        horizon_year={}
        per_arms={}
        for arm in KEYS:
            nav=read_nav(folders[arm])
            assert nav.index.equals(reference.index) and nav.index.equals(bench.index)
            p=LOCAL/"episodes"/f"{arm}_{path}"
            p.mkdir(parents=True,exist_ok=True)
            epi.L,epi.O=folders[arm],p
            epi.main()
            eps=base.read_csv(p/"position_episodes.csv.gz")
            metr=list(table(nav,eps,bench,arm,path))
            for row in metr:
                y0,y1=WINDOWS[row["window"]]
                yr=nav.index.str[:4]
                keep=(yr>=y0)&(yr<=y1)
                row["mean_idle_fraction"]=(nav.unreserved_buying_power_preopen/nav.nav.shift().fillna(1e6))[keep].mean()
                row["mean_daily_turnover"]=nav.turnover[keep].mean()
                row["path"]=path
                row.pop("profile")
            horizon_year[arm]=sum(x["relative_0050"]>0 for x in metr if x["window"].isdigit())
            output.extend(metr)
            per_arms[arm]={x["window"]:x for x in metr}
            frame=nav.reset_index()[["date","nav","cash","exposure","drawdown","turnover","fees","fill_count",
                 "unreserved_buying_power_preopen","confirmed_buying_power_preopen","planned_buy_commitment"]]
            history.append(frame.assign(arm=arm,path=path))
            if arm=="BENCH":
                continue
            replay=LOCAL/f"{arm}_{path}"
            day=base.read_csv(replay/"funnel.csv").assign(arm=arm,path=path)
            if arm=="ADD" and path=="OHLC":
                assert (day.funding_shortfall & day.early_sale_net.gt(0)).sum()==836
            days.append(day)
            s=base.read_csv(replay/"frozen_shortfall.csv.gz").assign(arm=arm,path=path)
            debt.append(s)
            stock_series=base.read_csv(folders[arm]/"stock_attribution.csv").set_index("code").net_pnl
            if arm=="ADD":
                orig_stock=stock_series
            else:
                change=stock_series.subtract(orig_stock,fill_value=0.).sort_values()
                stock_deltas.extend(dict(path=path,code=code,refill_minus_base_twd=pnl,
                                         base_twd=float(orig_stock.get(code,0.)),refill_twd=float(stock_series.get(code,0.)))
                                    for code,pnl in change.items())
        t,direct=verify_refills(path,folders["REFILL"],series["REFILL"],quotes)
        trace.append(t)
        first=t[t.filled_qty.gt(0)].date.min()
        actual=series["REFILL"]
        prior_diff=actual.nav-reference.nav
        np.testing.assert_allclose(prior_diff[prior_diff.index<first],0.,rtol=0.,atol=1e-6)
        changed=prior_diff.diff().fillna(0.)
        for year in (*map(str,range(2017,2026)),"all"):
            mask=np.ones(len(changed),bool) if year=="all" else changed.index.str.startswith(year)
            total=changed[mask].sum()
            trade=direct[mask].sum()
            attributions.append(dict(path=path,period=year,direct_on_refill_trade_day_twd=trade,
                subsequent_and_native_path_twd=total-trade,change_in_refill_minus_base_nav_twd=total,
                first_refill=first))
        c0=per_arms["ADD"]["2017-2025"]
        r0=per_arms["REFILL"]["2017-2025"]
        comparison.append(dict(path=path,base_cagr=c0["cagr"],refill_cagr=r0["cagr"],delta_cagr=r0["cagr"]-c0["cagr"],
            base_multiple=c0["multiple"],refill_multiple=r0["multiple"],
            base_annual_wins=horizon_year["ADD"],refill_annual_wins=horizon_year["REFILL"],
            base_mdd=c0["mdd"],refill_mdd=r0["mdd"],benchmark_multiple=per_arms["BENCH"]["2017-2025"]["multiple"]))
    daily=pd.concat(days,ignore_index=True)
    frozen=pd.concat(debt,ignore_index=True)
    events=pd.concat(trace,ignore_index=True)
    funnels=[]
    for (path,arm), group in daily.groupby(["path","arm"]):
        fg=frozen[frozen.path.eq(path)&frozen.arm.eq(arm)]
        eg=events[events.path.eq(path)] if arm=="REFILL" else events.iloc[:0]
        for part,sub in (("full",group),("2017-2021",group[group.date.lt("2022")]),
                         ("2022-2025",group[group.date.ge("2022")])):
            f=fg[fg.date.isin(sub.date)]
            t=eg[eg.date.isin(sub.date)]
            active=t[t.filled_qty.gt(0)]
            funnels.append(dict(path=path,arm=arm,window=part,sessions=len(sub),funding=int(sub.funding_shortfall.sum()),
                shortage_intents=len(f),early_sales_and_shortage=int((sub.funding_shortfall&sub.early_sale_net.gt(0)).sum()),
                own_sells_early_net=sub.loc[sub.funding_shortfall,"early_sale_net"].sum(),
                later_cash_candidate_days=int(sub.combined_free_peak.gt(0.).sum()),
                candidate_sent_days=int(sub.refill_sent.gt(0).sum()),candidate_filled_days=int(sub.refill_fills.gt(0).sum()),
                sent_tickets=len(t),filled_tickets=len(active),filled_shares=int(active.filled_qty.sum()),
                notional=active.notional.sum(),fees=active.fee.sum(),
                support_after_sale_count=int(f.furthest_gate.ge(1).sum()),
                limit_available_count=int(f.furthest_gate.ge(3).sum()),
                slot_available_count=int(f.furthest_gate.ge(4).sum()),
                send_capacity_available_count=int(f.furthest_gate.ge(5).sum()),
                under_0001_path_gap_tickets=int((active.event_time-active.last_source_sell_time<=.0001).sum())))
    causes=(frozen.groupby(["path","arm","reason"],as_index=False).size())
    paths={
      "DECISION.csv":pd.DataFrame(comparison),"PERIODS.csv":pd.DataFrame(output),
      "FUNNEL.csv":pd.DataFrame(funnels),"FUNNEL_REASONS.csv":causes,
      "DAILY_FUNNEL.csv.gz":daily,"FROZEN_INTENTS.csv.gz":frozen,"REFILL_ORDERS.csv.gz":events,
      "DAILY_ACCOUNTS.csv.gz":pd.concat(history,ignore_index=True),
      "ATTRIBUTION.csv":pd.DataFrame(attributions),"STOCK_DELTAS.csv":pd.DataFrame(stock_deltas),
    }
    outputs={}
    for filename,data in paths.items():
        save_csv(OUT/filename,data)
        outputs[filename]=digest(OUT/filename)
    verdict=all(r["delta_cagr"]>0 for r in comparison)
    write_json(OUT/"AUDIT.json",dict(status="PASS",holdout_2026="SEALED",accounts=accounts,
                comparison=comparison,files=outputs,refill_improved_both_paths=verdict,
                archive_screen_836_reproduced=True,causal_strict_later_T2_and_limit_audited=True))
    print(pd.DataFrame(comparison).to_string(index=False))


if __name__=="__main__":
    final()
