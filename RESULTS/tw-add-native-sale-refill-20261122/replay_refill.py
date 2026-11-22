"""Full 011 historical runner. Inputs and earlier wallets are byte-checked."""
import argparse
import json
from pathlib import Path
import pickle
import sys
from time import monotonic

import numpy as np
import pandas as pd

from refill import RefillStudy, instrument_factory

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
RESULTS=ROOT/"RESULTS"
LOCAL=ROOT/"DATA/local"/OUT.name
PRIOR=RESULTS/"tw-b0-return-verification-and-improvement-20261121"
PRIOR_WALLETS=ROOT/"DATA/local"/PRIOR.name
sys.path.append(str(PRIOR))
import replay_b0 as base
from priority import digest,install_priority,ranked_reservations,write_json

PUBLISHED=PRIOR/"CANDIDATE_AUDIT.json"
PARAMETERS=dict(send=.05,fill=.05,odd=True,slip=.001)
FEE=base.FEE


def archived(arm):
    if arm=="ADD":
        folder=PRIOR_WALLETS/"ADD_011_full"
        receipt=folder/"VERIFIED.json"
        published=json.loads(PUBLISHED.read_bytes())["accounts"]["ADD_011"]
        assert digest(receipt)==published["receipt_sha256"]
        files=json.loads(receipt.read_bytes())["files"]
    else:
        record=json.loads(base.INPUTS.read_bytes())["0050_011"]
        folder=ROOT/record["path"]
        files=record["files"]
        assert digest(folder/"result.pkl")==record["result_sha256"]
    for name in ("daily_account.csv","fills.csv.gz","holdings.csv.gz","orders.csv.gz","result.pkl","stock_attribution.csv"):
        assert digest(folder/name)==files.get(name,record["result_sha256"] if arm!="ADD" else None)
    return folder


def exact_archive(arm,frames):
    for tab,name in zip(frames,("daily_account.csv","fills.csv.gz","holdings.csv.gz","orders.csv.gz"),strict=True):
        source=base.read_csv(archived(arm)/name)
        pd.testing.assert_frame_equal(tab,source,check_exact=False,check_dtype=False,rtol=1e-10,atol=1e-7)


def save_csv(path,frame):
    zipped=path.suffix==".gz"
    comp={"method":"gzip","mtime":0} if zipped else None
    frame.to_csv(path,index=False,lineterminator="\n",compression=comp)


def run(arm,path):
    start=monotonic()
    assert path in ("OHLC","OLHC")
    name=f"{arm}_{path}"
    wallet=LOCAL/name
    assert not wallet.exists(),name
    cp=base.load("refill_capacity",base.CAPACITY)
    stable=base.load("refill_stable",base.SLEEVE)
    unc=base.load("refill_uncapped",base.UNCAPPED)
    slots=base.load("refill_slots",base.SLOTS)
    cost,tr=cp.cost,cp.cost.tr
    exp=tr.Experiment()
    panel,weights,calendar,offset,_,f,long,ids=tr.context(exp,"original_A_strong_recycle","historical")
    dates,codes=panel["dates"].astype(str),panel["codes"].astype(str)
    assert len(dates)==2194 and dates[0]=="2017-01-03" and dates[-1]=="2025-12-31" and offset==0
    assert ids["historical_panel"]==base.PANEL_SHA
    e=list(codes).index("0050")
    study=None
    ctrl=None
    trace=[]
    settings=exp.catalog["strategies"]["preopen"]["settings"]
    if arm=="BENCH":
        benchmark_cfg=RESULTS/"c1-data-integrity-repair-20261021/ledgers/f0456eb562b3aedcd364d7d2/receipt.json"
        cfg=json.loads(benchmark_cfg.read_bytes())["fingerprint"]["settings"]["cfg"]
        weights=np.zeros_like(weights)
        weights[:,e]=1.
        planner=cp.CapPlanner(None,panel,PARAMETERS)
    else:
        labels={"UNKNOWN":0,"STRONG":1,"WEAK":2,"MIXED":3}
        classifier=np.array([[labels[k] for k in tr.classify(f,t-1,e)[1]] for t in range(len(dates))],dtype=np.uint8)
        market=np.array([tr.market_allowed(f,t-1,e) for t in range(len(dates))])
        rules=base.load("refill_rules",base.RULES)
        ctrl=cost.StrongRecycleController(rules.Controller(
            tr.TargetController(f,codes,exp.baselines["preopen"]["recipe"],long["targets"],long["ready"]),
            dict(kind="probe",destination="cash")),classifier,market,e)
        cfg=dict(settings["cfg"],max_orders=2*len(codes)+2,action_budget=len(codes)+1)
        native=tr.IntegrationPlanner(codes,dict(settings["policy"],stable_gate=.05),"ranked_cash",
                                     dict(kind="ticket_quota",sell_tickets=6))
        quality=unc.unlock_quality_planner(tr.frozen_quality()(native,classifier,dates))
        unc.limit_new_positions=slots.filter_orders
        planner=cp.CapPlanner(unc.SlotPlanner(quality,15),panel,PARAMETERS)
        trace=install_priority(quality,"ADD",classifier,dates,planner.average)
        round_price=type(native).plan.__globals__["round_price"]
        study=RefillStudy(dates,panel,planner.average,round_price,ranked_reservations)
        study.capture(quality,classifier)
    simulate,*_=cost.build_engine("fractional")
    factory=stable.corrected(cp.patched_execution)
    if study is not None:
        simulate.__globals__["map_tickets"]=unc.map_unlimited
        factory=instrument_factory(factory,study,arm=="REFILL")
    simulate.__globals__["execute_batch"]=factory(simulate,PARAMETERS)
    result=simulate(panel,weights,FEE,cfg,calendar,path=path,funding="preopen",integer=True,
                    initial_capital=1e6,odd_lots=True,controller=ctrl,planner=planner,
                    record_ledgers=True,allow_forward=False)
    assert len(result["dates"])==len(dates)
    wallet.mkdir(parents=True)
    (wallet/"result.pkl").write_bytes(pickle.dumps(result,protocol=pickle.HIGHEST_PROTOCOL))
    tr.rt.ledger_storage.OUT=LOCAL.resolve()
    identity=dict(account=name,first_date=dates[0],last_date=dates[-1],source_inputs=ids,
        execution=PARAMETERS,side_cost_model="original listed rate and ticket minima, tax ordinary 0.3% and 0050 0.1%",
        path=path,funding="confirmed T+2; supplemental current day earlier realized native sales only",
        plan_sha=digest(OUT/"PROTOCOL.md"),replay_sha=digest(Path(__file__)),adapter_sha=digest(OUT/"refill.py"),
        prior_result_manifest_sha=digest(PUBLISHED),historical_holdout_2026="SEALED")
    tr.rt.save_result(result,wallet,identity,"historical")
    cap=pd.DataFrame(planner.rows)
    save_csv(wallet/"capacity.csv.gz",cap)
    if study is not None:
        save_csv(wallet/"reservation.csv",pd.DataFrame(trace))
        save_csv(wallet/"funnel.csv",pd.DataFrame(study.days))
        save_csv(wallet/"frozen_shortfall.csv.gz",pd.DataFrame(study.intents))
        if study.events:
            save_csv(wallet/"refill_trace.csv.gz",pd.DataFrame(study.events))
    frames=base.verify_account(wallet,dates,panel,calendar,"011",cap)
    parity=arm in ("ADD","BENCH") and path=="OHLC"
    if parity:
        exact_archive(arm,frames)
    audit=dict(fingerprint=identity,elapsed_seconds=monotonic()-start,sessions=len(dates),archive_parity=parity,
               refill_count=0 if study is None else sum(row["refill_fills"] for row in study.days),
               nav=float(frames[0].nav.iloc[-1]),files={f.name:digest(f) for f in wallet.iterdir() if f.is_file()})
    write_json(wallet/"VERIFIED.json",audit)
    print(name,audit["nav"],audit["refill_count"],audit["elapsed_seconds"],flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("arm",choices=("ADD","REFILL","BENCH"))
    cli.add_argument("path",choices=("OHLC","OLHC"))
    args=cli.parse_args()
    run(args.arm,args.path)
