"""Replay named B0 capital allocation variants through the archived engine."""
import argparse
from bisect import bisect_right
import importlib.util
import json
from pathlib import Path
import pickle
import sys
from time import monotonic

import numpy as np
import pandas as pd

from priority import OUT, ROOT, LOCAL, POLICIES, digest, install_priority, write_json

RESULTS = ROOT / "RESULTS"
SLEEVE = RESULTS / "tw-stable-sleeve-architecture-20261119/run_stable.py"
PANEL_SHA = "81e43d5c5e45e1e5a1a90d8b67e26b045b29d6608e1b1975a7c190aa2225fb08"
INPUTS = RESULTS / "tw-193-longrun-robustness-alpha-20261117/account_identities.json"
CAPACITY = RESULTS / "tw-193-executable-capacity-realistic-fills-20261112/replay_capacity.py"
UNCAPPED = RESULTS / "tw-193-uncapped-actions-holdings-policy-20261112/uncapped.py"
SLOTS = RESULTS / "tw-193-ignore-subshare-position-cap-20261112/subshare.py"
RULES = ROOT / "CODE/c1_frcs_20261016/rules.py"
FEE = .001425


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def read_csv(path):
    return pd.read_csv(path,dtype={"code":str},float_precision="round_trip")


def verify_account(path, dates, panel, calendar, profile, keep):
    daily=read_csv(path/"daily_account.csv")
    fill=read_csv(path/"fills.csv.gz")
    hold=read_csv(path/"holdings.csv.gz")
    order=read_csv(path/"orders.csv.gz")
    assert daily.date.tolist()==list(dates)
    assert not fill.duplicated(["date","ticket_id"]).any()
    assert not order.duplicated(["date","ticket_id"]).any()
    assert set(zip(fill.date,fill.ticket_id))<=set(zip(order.date,order.ticket_id))
    clocks=sorted(map(str,calendar))
    fiscal={day:clocks[bisect_right(clocks,day)+1] for day in dates}
    for table in (fill,order):
        assert table.signal_date.lt(table.date).all()
        assert table.settlement_date.eq(table.date.map(fiscal)).all()
    np.testing.assert_allclose(daily.nav,daily.bank_cash+daily.receivables-daily.payables
                               +hold.groupby("date").value.sum().reindex(dates,fill_value=0).to_numpy(),rtol=1e-11,atol=1e-5)
    taxes=np.where(fill.side.eq("SELL"),np.where(fill.code.eq("0050"),.001,.003)*fill.notional,0.)
    costs=np.maximum(fill.notional*FEE,np.where(fill.venue.eq("BOARD"),20,1))+taxes
    np.testing.assert_allclose(fill.fee,costs,rtol=1e-11,atol=1e-6)
    amounts=np.where(fill.side.eq("BUY"),-fill.notional,fill.notional)-costs
    cash=pd.Series(np.asarray(amounts),index=fill.date).groupby(level=0).sum().reindex(dates,fill_value=0)
    np.testing.assert_allclose(daily.cash,1e6+cash.cumsum(),rtol=1e-11,atol=1e-5)
    assert daily.minimum_projected_balance.min()>=-1e-5
    assert daily.planned_buy_commitment.le(daily.confirmed_buying_power_preopen+1e-5).all()
    assert fill.quantity.eq(np.floor(fill.quantity)).all()
    dt=dict(zip(dates,range(len(dates))))
    cd=dict(zip(panel["codes"].astype(str),range(len(panel["codes"]))))
    i,k=fill.date.map(dt),fill.code.map(cd)
    assert fill.price.le(panel["high"][i,k]+1e-7).all() and fill.price.ge(panel["low"][i,k]-1e-7).all()
    assert fill.loc[fill.side.eq("BUY"),"price"].le(fill.loc[fill.side.eq("BUY"),"limit_price"]+1e-7).all()
    assert fill.loc[fill.side.eq("SELL"),"price"].ge(fill.loc[fill.side.eq("SELL"),"limit_price"]-1e-7).all()
    if profile in ("011","111"):
        used=fill.groupby(["date","code"]).quantity.sum().reset_index()
        i,k=used.date.map(dt),used.code.map(cd)
        assert used.quantity.le(np.floor(.05*panel["volume"][i,k])).all()
        sent=keep.groupby(["date","code"]).agg(qty=("preopen_submitted","sum"),cap=("preopen_limit","first")).fillna(0.)
        assert sent.qty.le(sent.cap+1e-7).all()
    if profile=="111":
        assert fill.venue.eq("BOARD").all()
    return daily,fill,hold,order


def parity(profile,phase,tables):
    identities=json.loads(INPUTS.read_bytes())
    row=identities[f"B0_{profile}"]
    reference=ROOT/row["path"]
    for table,name in zip(tables,("daily_account.csv","fills.csv.gz","holdings.csv.gz","orders.csv.gz"),strict=True):
        assert digest(reference/name)==row["files"][name]
        expected=read_csv(reference/name)
        expected=expected[expected.date.le(table.date.max())].reset_index(drop=True) if phase=="train" else expected
        pd.testing.assert_frame_equal(table,expected,check_exact=False,check_dtype=False,rtol=1e-10,atol=1e-7)


def run(arm,profile,phase):
    start=monotonic()
    name=f"{arm}_{profile}_{phase}"
    target=LOCAL/name
    assert not target.exists(),f"Preserve previous wallet {target.name}"
    cp=load("b0_capacity",CAPACITY)
    stable=load("b0_stable",SLEEVE)
    unc=load("b0_uncapped",UNCAPPED)
    slot=load("b0_slot",SLOTS)
    cost,tr=cp.cost,cp.cost.tr
    exp=tr.Experiment()
    panel,weights,calendar,offset,_,f,long,ids=tr.context(exp,"original_A_strong_recycle","historical")
    assert len(panel["dates"])==2194 and str(panel["dates"][-1])=="2025-12-31" and offset==0
    assert ids["historical_panel"]==PANEL_SHA
    if phase=="train":
        n=int(np.searchsorted(panel["dates"].astype(str),"2022-01-01"))
        panel={k:(v if k=="codes" else v[:n]) for k,v in panel.items()}
        weights=weights[:n]
    dates,codes=panel["dates"].astype(str),panel["codes"].astype(str)
    settings=exp.catalog["strategies"]["preopen"]["settings"]
    cfg=dict(settings["cfg"],max_orders=2*len(codes)+2,action_budget=len(codes)+1)
    e=list(codes).index("0050")
    states={"UNKNOWN":0,"STRONG":1,"WEAK":2,"MIXED":3}
    classification=np.array([[states[label] for label in tr.classify(f,t-1,e)[1]]
                             for t in range(len(dates))],dtype=np.uint8)
    active=np.array([tr.market_allowed(f,t-1,e) for t in range(len(dates))],dtype=bool)
    rules=load("b0_rules",RULES)
    recipe=exp.baselines["preopen"]["recipe"]
    controller=cost.StrongRecycleController(
        rules.Controller(tr.TargetController(f,codes,recipe,long["targets"],long["ready"]),
                         dict(kind="probe",destination="cash")),classification,active,e)
    original=tr.IntegrationPlanner(codes,dict(settings["policy"],stable_gate=.05),"ranked_cash",
                                  dict(kind="ticket_quota",sell_tickets=6))
    wrapped=unc.unlock_quality_planner(tr.frozen_quality()(original,classification,dates))
    params=dict(send=.05,fill=.05 if profile in ("011","111") else 1.e9,odd=profile!="111",slip=.001)
    unc.limit_new_positions=slot.filter_orders
    planner=unc.SlotPlanner(wrapped,15)
    bounded=profile in ("011","111")
    capacity=cp.CapPlanner(planner,panel,params) if bounded else None
    probes=install_priority(wrapped,arm,classification,dates,capacity.average if bounded else None)
    outer=unc.TracePlanner(capacity if bounded else planner,codes)
    simulate,*_=cost.build_engine("fractional")
    simulate.__globals__["map_tickets"]=unc.map_unlimited
    if profile!="000":
        simulate.__globals__["execute_batch"]=stable.corrected(cp.patched_execution)(simulate,params)
    result=simulate(panel,weights,FEE,cfg,calendar,path="OHLC",funding="preopen",integer=True,
                    initial_capital=1e6,odd_lots=True,controller=controller,planner=outer,
                    record_ledgers=True,allow_forward=False)
    assert len(result["dates"])==len(dates)
    target.mkdir(parents=True)
    (target/"result.pkl").write_bytes(pickle.dumps(result,protocol=pickle.HIGHEST_PROTOCOL))
    fingerprint=dict(account_id=name,cost="listed, fractional cash rounding",fee_rate=FEE,
        profile=profile, profile_parameters=params if profile!="000" else None,
        initial_capital=1e6,funding="preopen",first_date=str(dates[0]),last_date=str(dates[-1]),holdout_2026="SEALED",
        sources=ids,protocol_sha256=digest(OUT/"PROTOCOL.md"),priority_sha256=digest(OUT/"priority.py"),
        runner_sha256=digest(Path(__file__)), archived_inputs_sha256=digest(INPUTS))
    tr.rt.ledger_storage.OUT=LOCAL.resolve()
    tr.rt.save_result(result,target,fingerprint,"historical")
    cap=pd.DataFrame(capacity.rows if bounded else [])
    if bounded:
        cap.to_csv(target/"capacity.csv.gz",index=False,compression={"method":"gzip","mtime":0},lineterminator="\n")
    pd.DataFrame(probes).to_csv(target/"reservation.csv",index=False,lineterminator="\n")
    pd.DataFrame(outer.snapshots).to_csv(target/"preopen_state.csv.gz",index=False,compression={"method":"gzip","mtime":0},lineterminator="\n")
    pd.DataFrame(planner.blocked,columns=["date","code","side","quantity","reason"]).to_csv(
        target/"blocked_slots.csv",index=False,lineterminator="\n")
    finish(target, dates,panel,calendar,profile,phase,arm,cap,fingerprint,monotonic()-start)


def finish(target,dates,panel,calendar,profile,phase,arm,cap,fingerprint,seconds):
    assert not (target/"VERIFIED.json").exists()
    comparison=verify_account(target,dates,panel,calendar,profile,cap)
    if arm=="control":
        parity(profile,phase,comparison)
    receipt=dict(fingerprint=fingerprint,verified_original_parity=arm=="control",sessions=len(dates),
                 seconds=seconds, verification_runner_sha256=digest(Path(__file__)),
                 changed_days=int(read_csv(target/"reservation.csv").changed_names.gt(0).sum()),
                 files={p.name:digest(p) for p in target.iterdir() if p.is_file()})
    write_json(target/"VERIFIED.json",receipt)
    print(target.name, len(dates),"days",round(comparison[0].nav.iloc[-1]/1e6,8),"x",receipt["changed_days"],
          "change days",receipt["seconds"],"seconds",flush=True)


def recover(arm, profile, phase):
    target=LOCAL/f"{arm}_{profile}_{phase}"
    complete=json.loads((target/"COMPLETE.json").read_bytes())
    fp=complete["fingerprint"]
    assert fp["account_id"]==target.name
    assert fp["priority_sha256"]==digest(OUT/"priority.py") and fp["protocol_sha256"]==digest(OUT/"PROTOCOL.md")
    for name,sha in complete["files"].items():
        assert digest(target/name)==sha
    source=ROOT/"DATA/local/c1-data-integrity-repair-20261021/panel.npz"
    calendar=ROOT/"DATA/calendars/historical.json"
    assert digest(source)==fp["sources"]["historical_panel"]==PANEL_SHA
    assert digest(calendar)==fp["sources"]["calendar"]
    with np.load(source,allow_pickle=False) as npz:
        dates=npz["dates"].astype(str)
        dates=dates[dates<=fp["last_date"]]
        panel={k:npz[k] for k in ("codes","high","low","volume")}
    cap=read_csv(target/"capacity.csv.gz") if profile in ("011","111") else pd.DataFrame()
    finish(target,dates,panel,json.loads(calendar.read_bytes())["dates"],profile,phase,arm,cap,fp,None)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("arm",choices=POLICIES)
    parser.add_argument("profile",choices=("000","001","011","111"))
    parser.add_argument("phase",choices=("train","full"))
    parser.add_argument("--verify-saved",action="store_true")
    args=parser.parse_args()
    (recover if args.verify_saved else run)(args.arm,args.profile,args.phase)
