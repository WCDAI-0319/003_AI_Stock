"""Reprice ADD 011 continuity only by rejecting observed 2023 odd-lot limit misses."""
import inspect
import json

import pandas as pd

import replay
from compare import account, read_nav, annual_win, period
from replay import LOCAL, OUT, base, digest

SCOPE="ADD_011_2023_odd_limit_stress"


def coverage():
    f=base.read_csv(OUT/"ODD_LOT_EVIDENCE.csv")
    f=f[f.account.eq("ADD_011")&f.date.str.startswith("2023")&f.market_status.eq("QUOTE_AVAILABLE")]
    rows={}
    for q in f.itertuples(index=False):
        k=q.date,q.code,q.venue
        v=float(q.market_low),float(q.market_high)
        assert 0<v[0]<=v[1]
        assert rows.setdefault(k,v)==v
    assert ("2023-02-20","6472","ODD_INTRADAY") in rows
    return rows


def stage_range_guard(execute, rows, blocked):
    def run(batch,ohlc,volume,qty,book,day,fee,path,funding):
        kept=[]
        for order in batch:
            k=str(day),order.get("code"),order.get("venue")
            state=order.get("status")
            if k in rows and state not in ("STALE_ACTION","STALE_MARK"):
                low,high=rows[k]
                limit=float(order["limit_price"])
                can_touch=low<=limit+1e-8 if order["side"]=="BUY" else high>=limit-1e-8
                if not can_touch:
                    order["status"]="OFFICIAL_ODD_RANGE_NO_LIMIT_TOUCH"
                    blocked.append(dict(date=k[0],code=k[1],venue=k[2],side=order["side"],
                                        limit=limit,market_low=low,market_high=high,order_qty=order["quantity"]))
                    continue
            kept.append(order)
        return execute(kept,ohlc,volume,qty,book,day,fee,path,funding)
    return run


def evaluate():
    region=coverage()
    missed=[]
    source=inspect.getsource(replay.run)
    edits={
        'target=LOCAL/f"{arm}_{profile}_{phase}"':'target=LOCAL/SCOPE',
        '    if overlay is not None:\n        def observe':'    execute=stage_range_guard(execute,region,missed)\n    if overlay is not None:\n        def observe',
        '    if arm=="ADD":\n        compare_add(profile,phase,frames)':'    verify_prior_years(frames[0])',
        'add_parity=arm=="ADD"':'add_parity=False,official_range_rows=len(region)',
    }
    for before,after in edits.items():
        assert source.count(before)==1,before
        source=source.replace(before,after)
    archived,_=account("ADD","011","full")
    baseline=read_nav(archived)
    bench=read_nav(account("0050","011","full")[0])
    def verify_prior_years(actual):
        df=actual.set_index("date")
        pd.testing.assert_frame_equal(df[df.index<"2023"],baseline[baseline.index<"2023"],check_exact=True)
    env=dict(replay.__dict__,stage_range_guard=stage_range_guard,SCOPE=SCOPE,region=region,missed=missed,
             verify_prior_years=verify_prior_years)
    exec(compile(source,"<covered-odd-range-execution-only>","exec"),env)
    env["run"]("ADD","011","full")
    revised=read_nav(LOCAL/SCOPE).nav
    assert any(x["code"]=="6472" and x["date"]=="2023-02-20" and x["side"]=="SELL" for x in missed)
    rows=[]
    for first,last in (("2017","2025"),("2019","2019"),("2022","2025"),("2023","2023"),("2024","2024"),("2025","2025")):
        org,oc,om=period(baseline.nav,first,last)
        sens,cagr,mdd=period(revised,first,last)
        benchmark,_,_=period(bench.nav,first,last)
        rows.append(dict(start=first,end=last,add_multiple=org,add_cagr=oc,add_mdd=om,stress_multiple=sens,stress_cagr=cagr,
                         stress_mdd=mdd,reference_multiple=benchmark,add_excess=org-benchmark,stress_excess=sens-benchmark))
    out=OUT/"ODD_LIMIT_STRESS.csv"
    pd.DataFrame(rows).to_csv(out,index=False,float_format="%.12g",lineterminator="\n")
    replay.write_json(OUT/"ODD_LIMIT_STRESS.json",dict(
        year_checked="2023",market_snapshots=len(region),scan_scope="Verified exact session/code/date with official quote",
        whole_path_before_2023_exact=True, blocks=missed, scope_unknown="uncovered dates, queue, price-level share allocation, in-range pricing",
        original_annual_wins=annual_win(baseline.nav,bench.nav,"2017","2025"),
        revised_annual_wins=annual_win(revised,bench.nav,"2017","2025"),
        market_evidence_sha256=digest(OUT/"ODD_LOT_EVIDENCE.csv"),result_csv_sha256=digest(out),
        output_receipt_sha256=digest(LOCAL/SCOPE/"VERIFIED.json")))
    print(pd.DataFrame(rows).to_string(index=False))


if __name__=="__main__":
    evaluate()
