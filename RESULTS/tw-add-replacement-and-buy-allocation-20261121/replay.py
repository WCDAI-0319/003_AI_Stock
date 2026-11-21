"""Isolated historical portfolio replay using the pinned previous ADD engine."""
import argparse
import ast
import json
from pathlib import Path
import pickle
import sys
from time import monotonic

import numpy as np
import pandas as pd

from replacement import Replacement, historical_signals, venue_fee

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
LOCAL=ROOT/"DATA/local"/OUT.name
PREVIOUS=ROOT/"RESULTS/tw-b0-return-verification-and-improvement-20261121"
ARCHIVE=ROOT/"DATA/local"/PREVIOUS.name
sys.path.append(str(PREVIOUS))
import replay_b0 as base
from priority import digest,install_priority,ranked_reservations,write_json

FEE=base.FEE
CASES={"ADD":("NONE","ADD"),"PROP":("NONE","PROP"),"SW_ADD":("SIGNAL","ADD"),
       "SW_PROP":("SIGNAL","PROP"),"LOSS":("LOSS","ADD"),"GAIN":("GAIN","ADD"),"MEAN":("MEAN","ADD"),
       "EQUAL":("NONE","EQUAL"),"WEIGHT":("NONE","WEIGHT"),
       "PIT_ADD":("SIGNAL","ADD"),"PIT_PROP":("SIGNAL","PROP"),
       "PIT_LOSS":("LOSS","ADD"),"PIT_GAIN":("GAIN","ADD"),"PIT_MEAN":("MEAN","ADD")}
TRACKER=ROOT/"RESULTS/tw-193-williams-entry-risk-cap-gate-20261113/study_instrumented.py"
EXPECTED=ROOT/"RESULTS/tw-b0-return-verification-and-improvement-20261121/CANDIDATE_AUDIT.json"


def episode_tracker(size):
    tree=ast.parse(TRACKER.read_text(encoding="utf8"))
    node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="Episodes")
    namespace={"np":np}
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(TRACKER),"exec"),namespace)
    return namespace["Episodes"](size)


def compare_add(profile,phase,tables):
    ref=ARCHIVE/f"ADD_{profile}_{phase}"
    receipt=json.loads((ref/"VERIFIED.json").read_bytes())
    if phase=="full":
        anchor=json.loads(EXPECTED.read_bytes())["accounts"][f"ADD_{profile}"]["receipt_sha256"]
    else:
        anchor=json.loads(EXPECTED.read_bytes())["development"]["development"]["ADD"]["receipt_sha256"]
    assert digest(ref/"VERIFIED.json")==anchor
    for table,name in zip(tables,("daily_account.csv","fills.csv.gz","holdings.csv.gz","orders.csv.gz"),strict=True):
        assert digest(ref/name)==receipt["files"][name]
        pd.testing.assert_frame_equal(table,base.read_csv(ref/name),check_exact=False,check_dtype=False,rtol=1e-10,atol=1e-7)


def attach_funding(planner, rule, classification, codes, dates, avg, model, round_price):
    traces=install_priority(planner,"ADD",classification,dates,avg)
    original=planner.original
    if rule=="ADD":
        return traces
    from allocation import allocate
    idx={str(d):i for i,d in enumerate(dates)}
    prior=original._study_allocate
    preclose_scores=model[0]
    def apply(intents, desired, qty, fee, cash, day):
        t=idx[str(day)]
        want=sum(o["reserved_cash"] for o in desired)
        eligible=sum(o["side"]=="BUY" and o["quantity"]>=1. for o in desired)
        if eligible<2 or want<=cash+1e-7:
            prior(intents,desired,qty,fee,cash,day)
            traces[-1]["allocation_active"]=False
            return
        caps=None if avg is None else np.where(np.isfinite(avg[t]),np.floor(.05*avg[t]),0.)
        control,competition,_=ranked_reservations(desired,qty,cash,1.+fee,original.etf,classification[t]==1,"ADD")
        chosen=allocate(desired,qty,cash,fee,codes,rule,preclose_scores[t-1]/.08,caps,round_price=round_price)
        assert chosen.keys()==control.keys()
        planned=0.
        changed=0
        for k,shares in chosen.items():
            order=intents[k]
            i=order["index"]
            price=round_price(order["limit_price"],"BUY",str(codes[i]))
            planned+=shares*price+venue_fee(shares,price,fee)
            # The original planner remaps parent quantities and rounds price.
            order["quantity"]=order["qty"]=float(shares)
            order["reserved_cash"]=shares*price*(1.+fee)
            changed+=int(int(np.floor(control[k]))!=shares)
        assert planned<=cash+1e-6
        traces.append(dict(date=str(day),allocation_active=True,changed_names=changed,
                           confirmed_twd=cash,desired_twd=want,funding_needed=True,competition=competition,
                           slots_full=bool(np.count_nonzero(qty>=1.)>=15),
                           variant_reserve_twd=planned))
    original._study_allocate=apply
    return traces


def json_lines(folder,name,items):
    pd.DataFrame(items).to_csv(folder/name,index=False,compression={"method":"gzip","mtime":0},
                               lineterminator="\n")


def run(arm,profile,phase):
    start=monotonic()
    target=LOCAL/f"{arm}_{profile}_{phase}"
    assert not target.exists()
    if phase=="full" and arm!="ADD":
        frozen=json.loads((LOCAL/"DEVELOPMENT.json").read_bytes())
        for name,h in frozen["fixed_files"].items():
            assert digest(OUT/name)==h
        assert arm in frozen["full_arms"]
    mode,allocation=CASES[arm]
    cp=base.load("replace_capacity",base.CAPACITY)
    unc=base.load("replace_uncapped",base.UNCAPPED)
    stable=base.load("replace_stable",base.SLEEVE)
    slot=base.load("replace_slots",base.SLOTS)
    cost,tr=cp.cost,cp.cost.tr
    exp=tr.Experiment()
    panel,weights,calendar,offset,_,f,long,ids=tr.context(exp,"original_A_strong_recycle","historical")
    assert len(panel["dates"])==2194 and str(panel["dates"][-1])=="2025-12-31" and offset==0
    assert ids["historical_panel"]==base.PANEL_SHA
    if phase=="train":
        n=int(np.searchsorted(panel["dates"].astype(str),"2022-01-01"))
        panel={k:(v if k=="codes" else v[:n]) for k,v in panel.items()}
        weights=weights[:n]
    dates,codes=panel["dates"].astype(str),panel["codes"].astype(str)
    settings=exp.catalog["strategies"]["preopen"]["settings"]
    cfg=dict(settings["cfg"],max_orders=2*len(codes)+2,action_budget=len(codes)+1)
    policy=dict(settings["policy"],stable_gate=.05)
    e=list(codes).index("0050")
    mapping={"UNKNOWN":0,"STRONG":1,"WEAK":2,"MIXED":3}
    classifier=np.array([[mapping[k] for k in tr.classify(f,t-1,e)[1]] for t in range(len(dates))],dtype=np.uint8)
    market=np.array([tr.market_allowed(f,t-1,e) for t in range(len(dates))],dtype=bool)
    rules=base.load("replace_rules",base.RULES)
    controller=cost.StrongRecycleController(rules.Controller(
        tr.TargetController(f,codes,exp.baselines["preopen"]["recipe"],long["targets"],long["ready"]),
        dict(kind="probe",destination="cash")),classifier,market,e)
    original=tr.IntegrationPlanner(codes,policy,"ranked_cash",dict(kind="ticket_quota",sell_tickets=6))
    quality=unc.unlock_quality_planner(tr.frozen_quality()(original,classifier,dates))
    round_price=type(original).plan.__globals__["round_price"]
    unc.limit_new_positions=slot.filter_orders
    prior_slot=unc.SlotPlanner(quality,15)
    bounded=profile in ("011","111")
    params=dict(send=.05,fill=.05 if bounded else 1e9,odd=profile!="111",slip=.001)
    capacity=cp.CapPlanner(prior_slot,panel,params) if bounded else None
    avg=capacity.average if bounded else None
    signals=historical_signals(panel,f,e) if arm!="ADD" else (None,None,None,None)
    if arm.startswith("PIT_"):
        from pit_estimator import estimate
        signals=estimate(panel,f,e,weights,signals)
    trace=attach_funding(quality,allocation,classifier,codes,dates,avg,signals,round_price)
    overlay=None
    outer=capacity if bounded else prior_slot
    if mode!="NONE":
        overlay=Replacement(mode,signals,dates,codes,panel,classifier,avg,episode_tracker(len(codes)),round_price,cfg,policy)
        native=outer
        class SwapPlanner:
            policy=native.policy

            def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
                overlay.protected=controller.original.restore<1.
                changed=overlay.signal(overlay.axis[str(day)],qty,marks,cash,weights,confirmed,fee)
                return native.plan(qty,marks,cash,changed,fee,cfg,budget,confirmed,day)
        outer=SwapPlanner()
    simulate,*_=cost.build_engine("fractional")
    simulate.__globals__["map_tickets"]=unc.map_unlimited
    execute=stable.corrected(cp.patched_execution)(simulate,params)
    if overlay is not None:
        def observe(batch,ohlc,volume,qty,book,day,fee,path,funding):
            fills=execute(batch,ohlc,volume,qty,book,day,fee,path,funding)
            overlay.observe(day,fills,batch,qty)
            return fills
        simulate.__globals__["execute_batch"]=observe
    else:
        simulate.__globals__["execute_batch"]=execute
    result=simulate(panel,weights,FEE,cfg,calendar,path="OHLC",funding="preopen",integer=True,
                    initial_capital=1e6,odd_lots=True,controller=controller,planner=outer,
                    record_ledgers=True,allow_forward=False)
    target.mkdir(parents=True)
    (target/"result.pkl").write_bytes(pickle.dumps(result,protocol=pickle.HIGHEST_PROTOCOL))
    tr.rt.ledger_storage.OUT=LOCAL.resolve()
    fp=dict(account=target.name,first_date=dates[0],last_date=dates[-1],holdout="2026_SEALED",
            profile_parameters=params,original_inputs=ids,original_ADD_digest=digest(EXPECTED),
            rules={n:digest(OUT/n) for n in ("PROTOCOL.md","replacement.py","replay.py")+
                   (("allocation.py",) if allocation!="ADD" else ()) +
                   (("ESTIMATOR_ADDENDUM.md","pit_estimator.py") if arm.startswith("PIT_") else ())})
    tr.rt.save_result(result,target,fp,"historical")
    cap=pd.DataFrame(capacity.rows if bounded else [])
    if bounded:
        cap.to_csv(target/"capacity.csv.gz",index=False,compression={"method":"gzip","mtime":0},lineterminator="\n")
    json_lines(target,"allocation.csv.gz",trace)
    if overlay is not None:
        json_lines(target,"pair_events.csv.gz",overlay.audit)
        json_lines(target,"pair_comparisons.csv.gz",overlay.comparisons)
        signals[3].to_csv(target/"calibration.csv",index=False,lineterminator="\n")
    frames=base.verify_account(target,dates,panel,calendar,profile,cap)
    if arm=="ADD":
        compare_add(profile,phase,frames)
    write_json(target/"VERIFIED.json",dict(
        fingerprint=fp, seconds=monotonic()-start, end_nav=float(frames[0].nav.iloc[-1]), sessions=len(dates),
        add_parity=arm=="ADD", switches=0 if overlay is None else overlay.counter,
        model_fills=len(frames[1]), changed_alloc_days=sum(row["changed_names"]>0 and row.get("allocation_active",False) for row in trace),
        files={p.name:digest(p) for p in target.iterdir() if p.is_file()}))
    print(target.name,"NAV",fp["last_date"],frames[0].nav.iloc[-1],"switches",overlay.counter if overlay else 0,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("arm",choices=tuple(CASES))
    p.add_argument("profile",choices=("001","011","111"))
    p.add_argument("phase",choices=("train","full"))
    x=p.parse_args()
    run(x.arm,x.profile,x.phase)
