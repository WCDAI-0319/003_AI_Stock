"""Select development arms and evaluate carried capital in matched profiles."""
import argparse
import json

import numpy as np
import pandas as pd

from replay import ARCHIVE, CASES, EXPECTED, LOCAL, OUT, ROOT, base, digest, write_json
from summarize_b0 import WINDOWS, period, read_nav, saved_path, table

PRIMARY=("ADD","PROP","SW_ADD","SW_PROP")
EXTRA=(("allocation","PROP",("EQUAL","WEIGHT")),
       ("sell_ranking","SW_ADD",("LOSS","GAIN","MEAN")),
       ("pit","ADD",("PIT_ADD","PIT_PROP","PIT_LOSS","PIT_GAIN","PIT_MEAN")))
OLD_IDENTITIES=json.loads(base.INPUTS.read_bytes())
OLD_ADD=json.loads(EXPECTED.read_bytes())


def account(arm,profile,phase):
    archive=arm in ("B0","0050")
    if archive:
        return saved_path(OLD_IDENTITIES,arm+"_"+profile),None
    if arm=="ADD" and phase=="full" and profile!="111":
        folder=ARCHIVE/f"ADD_{profile}_full"
        anchor=OLD_ADD["accounts"]["ADD_"+profile]["receipt_sha256"]
        assert digest(folder/"VERIFIED.json")==anchor
    else:
        folder=LOCAL/f"{arm}_{profile}_{phase}"
    r=json.loads((folder/"VERIFIED.json").read_bytes())
    for name,h in r["files"].items():
        assert digest(folder/name)==h,name
    return folder,r


def annual_win(nav,benchmark,start,end):
    return sum(period(nav,str(y),str(y))[0]>period(benchmark,str(y),str(y))[0]
               for y in range(int(start),int(end)+1))


def fills_key(p):
    df=base.read_csv(p/"fills.csv.gz")
    return pd.util.hash_pandas_object(df[["date","code","side","quantity","price","fee"]], index=False).to_numpy().tobytes()


def freeze_development():
    paths, rows, keys = {}, [], {}
    benchmark=read_nav(account("0050","011","full")[0]).nav
    for arm in CASES:
        p,r=account(arm,"011","train")
        assert r["sessions"]==1224
        nav=read_nav(p).nav
        assert nav.index[-1]=="2021-12-30"
        multiple,cagr,mdd=period(nav,"2017","2021")
        keys[arm]=fills_key(p)
        paths[arm]=digest(p/"VERIFIED.json")
        pair_path=p/"pair_comparisons.csv.gz"
        pairs=base.read_csv(pair_path) if pair_path.exists() and pair_path.stat().st_size>65 else pd.DataFrame()
        rows.append(dict(arm=arm,multiple=multiple,cagr=cagr,mdd=mdd,
                         wins=annual_win(nav,benchmark,"2017","2021"),switches=r["switches"],model_fills=r["model_fills"],
                         distinct_fills_vs_add=bool(keys[arm]!=keys["ADD"]),
                         allocation_changed_days=r["changed_alloc_days"],
                         compared_pairs=len(pairs),max_net_edge=float(pairs.net_edge.max()) if len(pairs) else None))
    wide={x["arm"]:x for x in rows}
    full=list(PRIMARY)
    extra=[]
    for family,control,choices in EXTRA:
        rc=wide[control]
        qualified=[wide[a] for a in choices if keys[a]!=keys[control] and (wide[a]["wins"]>rc["wins"]
                   or (wide[a]["wins"]==rc["wins"] and wide[a]["cagr"]>=rc["cagr"]+.01))]
        # An alternative seller with the same fills as its own default tests no decision change.
        if family=="pit":
            qualified=[x for x in qualified if x["arm"] in ("PIT_ADD","PIT_PROP")
                       or keys[x["arm"]]!=keys["PIT_ADD"]]
        best=sorted(qualified,key=lambda x:(-x["wins"],-x["cagr"],x["arm"]))
        picked=best[0]["arm"] if best else "PIT_ADD" if family=="pit" else None
        if picked:
            full.append(picked)
        extra.extend(dict(family=family,arm=a,reference=control,distinct_fills=bool(keys[a]!=keys[control]),
                          same_fills_as_pit_signal=bool(keys[a]==keys["PIT_ADD"]) if family=="pit" else None,
                          wins=wide[a]["wins"],cagr=wide[a]["cagr"],selected=a==picked) for a in choices)
    ref=dict(full_arms=full,development=rows,extra=extra,train_receipts=paths,
             fixed_files={n:digest(OUT/n) for n in ("PROTOCOL.md","ESTIMATOR_ADDENDUM.md","allocation.py",
                "replacement.py","pit_estimator.py","replay.py")})
    target=LOCAL/"DEVELOPMENT.json"
    if target.exists():
        assert json.loads(target.read_bytes())==ref
    else:
        write_json(target,ref)
    print(pd.DataFrame(rows).to_string(index=False))
    print("full:",", ".join(full))


def gate():
    dev=json.loads((LOCAL/"DEVELOPMENT.json").read_bytes())
    decisions=[]
    returns={}
    for profile in ("001","011"):
        reference_p, _=account("0050",profile,"full")
        bench=read_nav(reference_p).nav
        control_p,_=account("ADD",profile,"full")
        ctl=read_nav(control_p)
        for a in dev["full_arms"]:
            full, v=account(a,profile,"full")
            nav=read_nav(full)
            if profile=="011":
                train,_=account(a,profile,"train")
                assert digest(train/"VERIFIED.json")==dev["train_receipts"][a]
                dev_nav=read_nav(train)
                pd.testing.assert_frame_equal(nav.loc[dev_nav.index],dev_nav,check_exact=True)
            mult,cagr,dd=period(nav.nav,"2017","2025")
            _,f_base,base_dd=period(ctl.nav,"2017","2025")
            _,late,late_dd=period(nav.nav,"2022","2025")
            _,l_base,l_base_dd=period(ctl.nav,"2022","2025")
            wins=annual_win(nav.nav,bench,"2017","2025")
            returns[a,profile]=dict(arm=a,profile=profile,full_multiple=mult,annual_wins=wins,
                full_cagr=cagr,full_cagr_delta=cagr-f_base,full_mdd_delta=dd-base_dd,
                late_cagr=late,late_cagr_delta=late-l_base,late_mdd_delta=late_dd-l_base_dd,
                parity_with_add=bool(nav.nav.equals(ctl.nav)))
    for a in dev["full_arms"][1:]:
        p=[returns[a,i] for i in ("001","011")]
        wins=min(x["annual_wins"] for x in p)
        delta=min(x["full_cagr_delta"] for x in p)
        late=min(x["late_cagr_delta"] for x in p)
        dd=min(x[k] for x in p for k in ("full_mdd_delta","late_mdd_delta"))
        pass_=wins==9 and delta>=.01 and late>=0. and dd>=-.03
        decisions.append(dict(arm=a,min_wins=wins,min_full_cagr_delta=delta,min_late_cagr_delta=late,
                              worst_mdd_delta=dd,pars_equal_add=all(x["parity_with_add"] for x in p),passes=pass_))
    priority=sorted(decisions,key=lambda z:(not z["passes"],-z["min_wins"],-z["min_full_cagr_delta"],-z["min_late_cagr_delta"],z["arm"]))
    best=priority[0]
    distinguishable=[x for x in priority if not x["pars_equal_add"]]
    stress=best["arm"] if best["passes"] else distinguishable[0]["arm"]
    result=dict(winner=best["arm"] if best["passes"] else "ADD",stress_arm=stress,
                gate=priority, matched=list(returns.values()),full_arms=dev["full_arms"])
    dest=LOCAL/"SELECTION.json"
    if dest.exists():
        assert json.loads(dest.read_bytes())==result
    else:
        write_json(dest,result)
    print(pd.DataFrame(list(returns.values())).to_string(index=False))
    print("Decision:",result["winner"],"stress case:",stress)
    return result


def audit_switch(folder,arm,profile):
    p=folder/"pair_events.csv.gz"
    if not p.exists():
        return [],[],[]
    a=pd.read_csv(p,dtype={"old_code":str,"new_code":str,"latest_default_code":str},float_precision="round_trip")
    b=base.read_csv(folder/"pair_comparisons.csv.gz") if (folder/"pair_comparisons.csv.gz").stat().st_size>65 else pd.DataFrame()
    a.insert(0,"arm",arm);a.insert(1,"profile",profile)
    a["year"]=a.date.str[:4]
    c=[]
    for year, z in a.groupby("year"):
        n=b[b.date.str.startswith(year)] if len(b) else b
        opened=z[z.event.eq("OPEN_PAIR")]
        c.append(dict(arm=arm,profile=profile,year=year,opportunity_dates=z.date.nunique(),compared=len(n),
                      max_net_edge=n.net_edge.max() if len(n) else None,
                      median_net_edge=n.net_edge.median() if len(n) else None,
                      best_seller_diff_from_signal=int((opened.old_code!=opened.latest_default_code).sum()) if len(opened) else 0,
                      **{f"{k.lower()}":int(v) for k,v in z.event.value_counts().items()}))
    return c,a.to_dict(orient="records"),([dict(arm=arm,profile=profile,**x) for x in b.to_dict(orient="records")])


def donors(events):
    """Describe original ADD position cycles that would have been retained."""
    e=pd.DataFrame(events)
    for profile, g in e[e.arm.eq("PIT_ADD")].groupby("profile"):
        old,_=account("ADD",profile,"full")
        historic=ARCHIVE/f"ADD_{profile}_full"
        state=base.read_csv(historic/"preopen_state.csv.gz").set_index(["date","code"])
        original_fills=base.read_csv(old/"fills.csv.gz")
        original_sells=original_fills[original_fills.side.eq("SELL")].groupby(["date","code"]).quantity.sum()
        pos=base.read_csv(LOCAL/"episodes"/f"ADD_{profile}"/"position_episodes.csv.gz")
        for item in g[g.event.eq("OPEN_PAIR")].itertuples(index=False):
            key=item.date,item.old_code
            original=pos[pos.code.eq(item.old_code)&pos.start_date.lt(item.date)
                         &(pos.end_date.isna()|pos.end_date.ge(item.date))]
            assert len(original)<=1
            live=state.loc[key] if key in state.index else None
            terminal=original.iloc[0] if len(original) else None
            pair=g[g.pair_id.eq(item.pair_id)]
            sales=pair[pair.event.eq("SELL_FILL")]
            buys=pair[pair.event.eq("BUY_AFTER_CONFIRMED_SELL")]
            yield dict(profile=profile,pair_id=int(item.pair_id),date=item.date,new_code=item.new_code,
                       donor_code=item.old_code,edge=item.net_edge,
                       donor_held_in_original=bool(live is not None and live.prior_units>=1.),
                       original_zero_target=bool(live is not None and live.prior_units>=1. and live.target_weight<=1e-12),
                       original_same_day_sold_units=float(original_sells.get(key,0.)),
                       original_episode_status=terminal.status if terminal is not None else None,
                       original_episode_close=terminal.end_date if terminal is not None else None,
                       original_completed_net=terminal.model_return if terminal is not None and terminal.status=="CLOSED" else None,
                       alternate_actual_sale_units=sales.filled_qty.sum(),alternate_actual_sale_twd=sales.pnl_cash_twd.sum(),
                       alternate_bought_after_prior_sale_units=buys.filled_qty.sum(),
                       pair_complete=bool(pair.event.eq("COMPLETED_PAIR").any()))


def output(name,rows,files,compressed=False):
    d=pd.DataFrame(rows)
    encoding=dict(compression={"method":"gzip","mtime":0}) if compressed else {}
    d.to_csv(OUT/name,index=False,lineterminator="\n",float_format="%.12g",**encoding)
    files[name]=digest(OUT/name)


def final():
    selected=gate()
    dev=json.loads((LOCAL/"DEVELOPMENT.json").read_bytes())
    windows, comparisons, switches, events, pair_grid, funding, proofs = [], [], [], [], [], [], {}
    ep_tool=base.load("replace_position_episodes",ROOT/"RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py")
    for profile in ("001","011","111"):
        arms=["B0","0050","ADD",selected["stress_arm"]] if profile=="111" else ["B0","0050",*selected["full_arms"]]
        bench=read_nav(account("0050",profile,"full")[0])
        for a in arms:
            p,receipt=account(a,profile,"full")
            d=read_nav(p)
            assert d.index.equals(bench.index)
            tag=f"{a}_{profile}"
            ep=LOCAL/"episodes"/tag
            ep.mkdir(parents=True,exist_ok=True)
            ep_tool.L,ep_tool.O=p,ep
            ep_tool.main()
            episodes=base.read_csv(ep/"position_episodes.csv.gz")
            open_count=int(episodes.status.eq("OPEN").sum())
            for x in table(d,episodes,bench,a,profile):
                year_from,year_to=WINDOWS[x["window"]]
                select=d.index.str[:4]
                z=d[(select>=year_from)&(select<=year_to)]
                x["turnover_average"]=z.turnover.mean()
                x["average_idle_nav_fraction"]=(z.unreserved_buying_power_preopen/d.nav.shift().fillna(1e6).loc[z.index]).mean()
                windows.append(x)
            m,c,e=audit_switch(p,a,profile)
            switches.extend(m);events.extend(c);pair_grid.extend(e)
            path=p/"allocation.csv.gz"
            if path.exists():
                rows=base.read_csv(path)
                active=rows.get("allocation_active",pd.Series(False,index=rows.index)).eq(True)
                for year,g in rows.groupby(rows.date.str[:4]):
                    funding.append(dict(arm=a,profile=profile,year=year,
                        conflict_days=int(g.funding_needed.eq(True).sum()),allocation_active=int(active.loc[g.index].sum()),
                        changed_active_days=int((active.loc[g.index]&g.changed_names.gt(0)).sum()),
                        confirmed_buying_power_twd=g.confirmed_twd.sum(),desire_twd=g.desired_twd.sum()))
            proofs[tag]=dict(daily_sha256=digest(p/"daily_account.csv"),position_reconciliation_sha256=digest(ep/"episode_reconciliation.json"),
                   open_positions=open_count,receipt_sha256=digest(p/"VERIFIED.json") if receipt is not None
                   else OLD_IDENTITIES[tag]["result_sha256"])
    perf=pd.DataFrame(windows)
    for (a,profile),g in perf.groupby(["arm","profile"]):
        for span in ("2017-2025","2017-2021","2022-2025"):
            lo,hi=WINDOWS[span]
            annual=g[g.window.str.fullmatch(r"\d{4}") & g.window.between(lo,hi)]
            x=g[g.window.eq(span)].iloc[0].to_dict()
            x["annual_wins"]=int(annual.relative_0050.gt(0.).sum())
            x["annual_years"]=len(annual)
            comparisons.append(x)
    files={}
    output("PERIODS.csv",perf,files)
    output("DECISION_TABLE.csv",comparisons,files)
    output("DEVELOPMENT.csv",dev["development"],files)
    output("DEVELOPMENT_SELECTION.csv",dev["extra"],files)
    output("CANDIDATE_GATE.csv",selected["gate"],files)
    output("SWITCH_COUNTS.csv",switches,files)
    output("DONOR_AUDIT.csv",list(donors(events)),files)
    output("SWITCH_EVENTS.csv.gz",events,files,True)
    output("SWITCH_PAIRS.csv.gz",pair_grid,files,True)
    output("FUNDING_COUNTS.csv",funding,files)
    write_json(OUT/"REPLAY_AUDIT.json",dict(holdout_2026="SEALED",dev=dev,selection=selected,
                accounts=proofs,files=files,original_add_111_reproduced=True,train_prefix_identical=True))
    print(pd.DataFrame(comparisons).query("window=='2017-2025'")[[
        "profile","arm","multiple","cagr","mdd","closed","win_rate","annual_wins"]].to_string(index=False))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("train","gate","final"))
    stage=p.parse_args().stage
    {"train":freeze_development,"gate":gate,"final":final}[stage]()
