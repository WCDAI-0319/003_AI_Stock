"""Source-bound candidate comparisons, using carried capital in every period."""
import argparse
import json

import numpy as np
import pandas as pd

from replay_b0 import INPUTS, RESULTS, load, read_csv
from priority import OUT, ROOT, LOCAL, POLICIES, digest, write_json

WINDOWS={"2017-2025":("2017","2025"),"2017-2021":("2017","2021"),"2022-2025":("2022","2025"),
         "2022-2023":("2022","2023"),"2024-2025":("2024","2025"),
         **{str(y):(str(y),str(y)) for y in range(2017,2026)}}
EPISODES=RESULTS/"tw-193-winner-loser-entry-features-20261112/position_episodes.py"
CANDIDATES=POLICIES[1:]


def saved_path(identities,key):
    ref=identities[key]
    folder=ROOT/ref["path"]
    for name in ("daily_account.csv","fills.csv.gz","holdings.csv.gz","stock_attribution.csv","result.pkl"):
        assert digest(folder/name)==ref["files"].get(name,ref["result_sha256"])
    return folder


def candidate_path(arm,profile,phase):
    folder=LOCAL/f"{arm}_{profile}_{phase}"
    receipt=json.loads((folder/"VERIFIED.json").read_bytes())
    assert receipt["fingerprint"]["protocol_sha256"]==digest(OUT/"PROTOCOL.md")
    assert receipt["fingerprint"]["priority_sha256"]==digest(OUT/"priority.py")
    for name,h in receipt["files"].items():
        assert digest(folder/name)==h
    return folder, receipt


def period(nav,start,end):
    dates=pd.Series(nav.index,index=nav.index)
    before=nav[dates.str[:4].lt(start)]
    during=nav[dates.str[:4].between(start,end)]
    initial=1e6 if before.empty else before.iloc[-1]
    anchor=during.index[0] if before.empty else before.index[-1]
    years=(pd.Timestamp(during.index[-1])-pd.Timestamp(anchor)).days/365.25
    peaks=np.maximum.accumulate(np.r_[initial,during.to_numpy()])[1:]
    return (float(during.iloc[-1]/initial),float((during.iloc[-1]/initial)**(1/years)-1),
            float(np.min(during.to_numpy()/peaks-1.)))


def gate_rows(metrics,mechanisms):
    wide=metrics.set_index(["arm","window"])
    rows=[]
    for arm,g in mechanisms.groupby("arm"):
        full=wide.loc[(arm,"2017-2025")]
        post=wide.loc[(arm,"2022-2025")]
        control=wide.loc[("control","2017-2025")]
        ref=wide.loc[("control","2022-2025")]
        annual_deltas=[wide.loc[(arm,span),"cagr"]-wide.loc[("control",span),"cagr"]
                       for span in ("2022-2023","2024-2025")]
        count=int(g.changed_days.sum())
        years=int(g.changed_days.gt(0).sum())
        full_cagr=float(full.cagr-control.cagr)
        post_cagr=float(post.cagr-ref.cagr)
        full_mdd=float(full.mdd-control.mdd)
        post_mdd=float(post.mdd-ref.mdd)
        pass_=count>=10 and years>=2 and min(full_cagr,post_cagr)>=.01 and min(full_mdd,post_mdd)>=-.03 and max(annual_deltas)>=0.
        rows.append(dict(arm=arm,changed_days=count,changed_years=years,full_cagr_improvement=full_cagr,late_cagr_improvement=post_cagr,
                         worst_cagr_improvement=min(full_cagr,post_cagr),full_mdd_improvement=full_mdd,late_mdd_improvement=post_mdd,
                         cagr_improvement_2022_23=annual_deltas[0],cagr_improvement_2024_25=annual_deltas[1],passes=pass_))
    return pd.DataFrame(rows).sort_values(["passes","worst_cagr_improvement","arm"],ascending=[False,False,True])


def journal(folders,profile):
    for arm,folder in folders.items():
        f=folder/"reservation.csv"
        if not f.exists():
            continue
        z=read_csv(f)
        z["year"]=z.date.str[:4]
        z["changed_days"]=z.changed_names.gt(0)
        z["days"]=1
        columns=["days","funding_needed","competition","slots_full","changed_days","changed_names",
                 "gross_shift_twd","held_shift_twd","new_shift_twd","etf_shift_twd"]
        totals=z.groupby("year",as_index=False)[columns].sum()
        totals["arm"]=arm
        totals["profile"]=profile
        yield totals


def table(daily,episodes,comparison,arm,profile):
    for label,(start,end) in WINDOWS.items():
        mult,cagr,mdd=period(daily.nav,start,end)
        bm,bc,bd=period(comparison.nav,start,end)
        years=daily.index.str[:4]
        a=daily[(years>=start)&(years<=end)]
        closed=episodes[episodes.status.eq("CLOSED") & episodes.end_date.fillna("").str[:4].between(start,end)]
        yield dict(arm=arm,profile=profile,window=label,sessions=len(a),multiple=mult,end_nav_twd=a.nav.iloc[-1],
                   cagr=cagr,mdd=mdd,reference_multiple=bm,reference_cagr=bc,reference_mdd=bd,
                   relative_0050=mult-bm,closed=len(closed),win_rate=closed.model_return.gt(0).mean(),
                   net_trade_median=closed.model_return.median(),
                   open_at_end=int(episodes.status.eq("OPEN").sum()) if label=="2017-2025" else None,
                   buys_cash=a.confirmed_buying_power_preopen.mean(),avg_exposure=a.exposure.mean(),
                   unreserved_before_trade=a.unreserved_buying_power_preopen.mean(),
                   total_cost_twd=a.fees.sum(),fills=int(a.fill_count.sum()),
                   gap_to_75_cagr=.75-cagr)


def read_nav(path):
    return read_csv(path/"daily_account.csv").set_index("date")


def pick():
    identities=json.loads(INPUTS.read_bytes())
    copied={arm:candidate_path(arm,"011","full")[0] for arm in POLICIES}
    manifests={arm:candidate_path(arm,"011","train")[1] for arm in POLICIES}
    dev=json.loads((LOCAL/"DEVELOPMENT.json").read_bytes())
    assert dev["priority_sha256"]==digest(OUT/"priority.py") and dev["protocol_sha256"]==digest(OUT/"PROTOCOL.md")
    for arm, folder in copied.items():
        full=read_nav(folder)
        train=read_nav(LOCAL/f"{arm}_011_train")
        pd.testing.assert_frame_equal(full.loc[train.index],train,check_exact=True)
        assert manifests[arm]["sessions"]==1224
        assert digest(LOCAL/f"{arm}_011_train"/"VERIFIED.json")==dev["development"][arm]["receipt_sha256"]
    traces=pd.concat(journal(copied,"011"),ignore_index=True)
    rows=[]
    for arm,folder in copied.items():
        daily=read_nav(folder)
        for span,(start,end) in WINDOWS.items():
            _,cagr,mdd=period(daily.nav,start,end)
            rows.append(dict(arm=arm,window=span,cagr=cagr,mdd=mdd))
    decision=gate_rows(pd.DataFrame(rows),traces[traces.arm.ne("control")])
    short=decision.loc[decision.passes,"arm"].tolist() or [decision.arm.iloc[0]]
    narrowed=dict(stress_arms=short,gate=decision.to_dict(orient="records"),development=dev)
    if (LOCAL/"PICK.json").exists():
        assert json.loads((LOCAL/"PICK.json").read_bytes())==narrowed
    else:
        write_json(LOCAL/"PICK.json",narrowed)
    print(decision.to_string(index=False),flush=True)
    print("stress:",", ".join(short),flush=True)
    return identities,copied,narrowed,decision


def concentration(folders,profile):
    original=read_csv(folders["control"]/"stock_attribution.csv").set_index("code").net_pnl
    head=original.nlargest(10)
    rows=[]
    for arm,p in folders.items():
        x=read_csv(p/"stock_attribution.csv").set_index("code").net_pnl
        positive=x[x.gt(0)].sum()
        for code,value in head.items():
            kept=code in x.index
            rows.append(dict(arm=arm,profile=profile,code=code,original_twd=value,
                             new_twd=float(x.get(code,0.)),stock_seen=kept,
                             own_total_positive_twd=positive,own_top5_twd=x.nlargest(5).sum(),own_top10_twd=x.nlargest(10).sum()))
    return pd.DataFrame(rows)


def match_exposure(daily,original,arm,profile):
    exposure=daily.exposure.shift().fillna(0.)
    base_exp=original.exposure.shift().fillna(0.)
    budget=np.minimum(exposure,base_exp)
    matched=[]
    for nav,exp in ((daily.nav,exposure),(original.nav,base_exp)):
        share=budget.div(exp.where(exp.gt(0))).fillna(0.)
        matched.append(1e6*(1.+nav.pct_change().fillna(0.)*share).cumprod())
    for span,(start,end) in WINDOWS.items():
        alt,_,risk=period(matched[0],start,end)
        base,_,brisk=period(matched[1],start,end)
        yield dict(arm=arm,profile=profile,window=span,common_average_exposure=float(budget.loc[start:end+"-12-31"].mean()),
                   multiple=alt,base_multiple=base,difference=alt-base,mdd=risk,base_mdd=brisk)


def final():
    identities,matched,picked,decision=pick()
    results=[]
    trace=[]
    exposure=[]
    winners=[]
    annual=[]
    evidence={}
    tool=load("b0_completed_episodes",EPISODES)
    for profile in ("011","001","111"):
        folders=matched if profile=="011" else {
            "control":candidate_path("control",profile,"full")[0],
            **{a:candidate_path(a,profile,"full")[0] for a in picked["stress_arms"]},
        }
        control=saved_path(identities,"B0_"+profile)
        assert json.loads((folders["control"]/"VERIFIED.json").read_bytes())["verified_original_parity"]
        benchmark=read_nav(saved_path(identities,"0050_"+profile))
        base=read_nav(folders["control"])
        pd.testing.assert_frame_equal(base,read_nav(control),check_exact=False,rtol=1e-10,atol=1e-7)
        winners.append(concentration(folders,profile))
        trace.extend(journal(folders,profile))
        for arm,folder in folders.items():
            daily=read_nav(folder)
            assert daily.index.equals(benchmark.index) and daily.index.equals(base.index)
            target=LOCAL/"episodes"/f"{arm}_{profile}"
            target.mkdir(exist_ok=True,parents=True)
            tool.L,tool.O=folder,target
            tool.main()
            ep=read_csv(target/"position_episodes.csv.gz")
            results.extend(table(daily,ep,benchmark,arm,profile))
            exposure.extend(match_exposure(daily,base,arm,profile))
            annual.append(dict(arm=arm,profile=profile,years_beating_0050=sum(
                period(daily.nav,y,y)[0]>period(benchmark.nav,y,y)[0] for y in map(str,range(2017,2026)))))
            evidence[f"{arm}_{profile}"]=dict(
                daily_sha256=digest(folder/"daily_account.csv"),episode_sha256=digest(target/"position_episodes.csv.gz"),
                receipt_sha256=digest(folder/"VERIFIED.json") if (folder/"VERIFIED.json").exists()
                else identities[f"B0_{profile}"]["result_sha256"])
    outputs={"CANDIDATE_GATE.csv":decision,"CANDIDATE_PERIODS.csv":pd.DataFrame(results),
             "CANDIDATE_EXPOSURE.csv":pd.DataFrame(exposure),"CANDIDATE_WINNERS.csv":pd.concat(winners,ignore_index=True),
             "CANDIDATE_FUNDING.csv":pd.concat(trace,ignore_index=True),"CANDIDATE_ANNUAL_WINS.csv":pd.DataFrame(annual)}
    for name,df in outputs.items():
        df.to_csv(OUT/name,index=False,lineterminator="\n",float_format="%.12g")
    write_json(OUT/"CANDIDATE_AUDIT.json",dict(
        holdout_2026="SEALED",input_identity_sha256=digest(INPUTS),development=picked["development"],
        stress_arms=picked["stress_arms"],candidate_full_011_prefix_exact=True,accounts=evidence,
        files={name:digest(OUT/name) for name in outputs}))
    print(outputs["CANDIDATE_PERIODS.csv"].query("window in ['2017-2025','2022-2025']")[
        ["profile","arm","window","multiple","cagr","mdd","closed","win_rate","avg_exposure"]].to_string(index=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("pick","final"))
    (pick if parser.parse_args().phase=="pick" else final)()
