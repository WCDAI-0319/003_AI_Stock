"""Fund B0 intents at the original pre-open seam, using only knowable inputs."""
from collections import defaultdict
from hashlib import sha256
import inspect
import json
from pathlib import Path
import textwrap
from types import MethodType

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
LOCAL = ROOT / "DATA/local" / OUT.name
EPS = 1e-7
POLICIES = ("control","ADD","NEW","RECLAIM")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
                    encoding="utf-8",newline="\n")


def ranked_reservations(desired, qty, money, factor, code_indices, strong, mode, past_caps=None):
    buys = [k for k,o in enumerate(desired) if o["side"]=="BUY"]
    index = lambda k: int(desired[k]["index"])
    size = lambda k: float(desired[k]["quantity"])
    unit = lambda k: float(desired[k]["limit_price"])*factor
    slots = max(0,15-int(np.count_nonzero(qty>=1)))
    entrants = [k for k in buys if qty[index(k)]<1 and index(k)!=code_indices and size(k)>=1]
    winners = [k for k in buys if qty[index(k)]>=1 and index(k)!=code_indices and strong[index(k)] and size(k)>=1]
    demand = sum(o["reserved_cash"] for o in desired)
    competition = bool(entrants and winners and demand > money+EPS)
    first = []
    if competition and mode=="ADD":
        first = winners
    if competition and mode=="NEW" and slots:
        first = entrants[:slots]
    favoured = set(first)
    sequence = first+[k for k in buys if k not in favoured]
    occupied = set(np.flatnonzero(qty>=1))
    remaining = max(0.,money)
    amounts = {}
    for k in sequence:
        i,q,price = index(k),size(k),unit(k)
        if mode=="RECLAIM":
            if past_caps is not None:
                q = min(q,past_caps[i])
            if i not in occupied and (not slots or q<1):
                q = 0.
        q = min(q,remaining/price)
        if mode=="RECLAIM" and i not in occupied and q>=1:
            occupied.add(i)
            slots -= 1
        remaining = max(0.,remaining-q*float(desired[k]["limit_price"])*factor)
        amounts[k] = q
    return amounts,competition,demand


def install_priority(planner, rule, classification, dates, cap):
    """Use the saved ranked-cash body and change only its funding loop."""
    original = planner.original
    function = original.plan.__func__
    source = textwrap.dedent(inspect.getsource(type(original).plan))
    anchor = "errors=weights*nav-values;error=cfg.get('execution_min_error',.01)"
    assert source.count(anchor)==1
    source = source.replace(anchor,anchor+"\n    errors=self._quality_owner.apply(errors,qty,day)")
    assert source.count("validation=dict(cfg,max_orders=budget,")==1
    source=source.replace("validation=dict(cfg,max_orders=budget,","validation=dict(cfg,max_orders=min(budget,30),")
    assert source.count("frozen_planner.plan_orders(qty,marks,cash,weights,fee,validation,budget)")==1
    source=source.replace("frozen_planner.plan_orders(qty,marks,cash,weights,fee,validation,budget)",
                          "frozen_planner.plan_orders(qty,marks,cash,weights,fee,validation,min(budget,30))")
    first=source.index("        remaining=max(0.,confirmed)",source.index("    if 'ranked_cash' in self.modes:"))
    last=source.index("    if 'backfill' in self.modes:",first)
    source=source[:first]+"        self._study_allocate(intents,desired,qty,fee,confirmed,day)\n"+source[last:]
    axis={str(day):i for i,day in enumerate(dates)}
    traces=[]
    original_codes=original.codes

    def allocate(intents, desired, qty, fee, confirmed, day):
        t=axis[str(day)]
        strong=classification[t]==1
        baseline,competition,demand=ranked_reservations(desired,qty,confirmed,1.+fee,original.etf,strong,"control")
        caps=None if cap is None else np.where(np.isfinite(cap[t]),np.floor(.05*cap[t]),0.)
        current,_,_=ranked_reservations(desired,qty,confirmed,1.+fee,original.etf,strong,rule,caps)
        change=defaultdict(float)
        for k,q in current.items():
            order=intents[k]
            i=int(order["index"])
            dollars=q*order["limit_price"]*(1.+fee)
            order["quantity"]=order["qty"]=q
            order["reserved_cash"]=dollars
            extra=q-baseline[k]
            if abs(extra) > EPS:
                group="ETF" if i==original.etf else "HELD" if qty[i]>=1 else "NEW"
                change[group]+=extra*order["limit_price"]*(1.+fee)
                change["gross"]+=abs(extra)*order["limit_price"]*(1.+fee)
                change["names"]+=1
        traces.append(dict(date=str(day),confirmed_twd=confirmed,desired_twd=demand,
                           funding_needed=demand>confirmed+EPS,competition=competition,
                           slots_full=bool(np.count_nonzero(qty>=1)>=15),
                           original_reserve_twd=sum(baseline[k]*desired[k]["limit_price"]*(1.+fee) for k in baseline),
                           variant_reserve_twd=sum(o["reserved_cash"] for o in intents),
                           changed_names=int(change["names"]),gross_shift_twd=change["gross"],
                           held_shift_twd=change["HELD"],new_shift_twd=change["NEW"],etf_shift_twd=change["ETF"]))

    original._study_allocate=allocate
    env=dict(function.__globals__)
    exec(compile(source,"<b0-only-rank-funding>","exec"),env)
    original.plan=MethodType(env["plan"],original)
    return traces
