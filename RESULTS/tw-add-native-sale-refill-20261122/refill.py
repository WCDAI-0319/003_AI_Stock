"""Reuse the corrected ADD execution kernel and add a strictly-later refill observer."""
from collections import Counter
from dataclasses import dataclass
import inspect

import numpy as np

EPS=1e-8
BOARD=1000
RESERVE_BUFFER=300.
INVALID={"STALE_MARK","STALE_ACTION","LOCKED_LIMIT","INVALID_BAR"}
CLOCK_ANCHORS=(0.,1e-6,3.*10./270.,1.,2.,3.,4.)


def floor_units(q):
    return max(0,int(np.floor(q+1e-9)))


def permitted_qty(price,money,fee,minimum,step):
    gross=min(money/(1.+fee),money-minimum)
    return max(0,int(np.floor(gross/price/step+1e-10))*step)


def price_path(bar,path):
    op,hi,lo,cl=bar
    return (op,hi,lo,cl) if path=="OHLC" else (op,lo,hi,cl)


def crossing_times(points,limit):
    for s,(first,second) in enumerate(zip(points[:-1],points[1:])):
        if abs(second-first)>EPS and min(first,second)-EPS <= limit <= max(first,second)+EPS:
            point=s+min(1.,max(0.,(limit-first)/(second-first)))
            yield next((x for x in CLOCK_ANCHORS if abs(x-point)<=1e-12),point)


@dataclass
class DebtIntent:
    order: dict
    priority: int
    desired: int
    funded: int
    send_cap: int
    blocked: int
    sent_today: int=0
    filled_today: int=0
    native_sent: int=0
    last_stage: int=0
    cause: str="NO_STRICTLY_LATER_SALE_CREDIT"
    points: tuple|None=None

    def reach(self,n,why):
        if n>=self.last_stage:
            self.last_stage=n
            self.cause=why


class RefillStudy:
    def __init__(self,dates,panel,avg,round_price,ranked):
        self.dates=dates
        self.axis={str(d):i for i,d in enumerate(dates)}
        self.panel=panel
        self.avg=avg
        self.round=round_price
        self.ranked=ranked
        self.events=[]
        self.intents=[]
        self.days=[]
        self.known={}

    def capture(self,planner,classification):
        original=planner.original
        before=original._study_allocate
        def allocate(intents, desired, qty, fee, confirmed, day):
            before(intents,desired,qty,fee,confirmed,day)
            t=self.axis[str(day)]
            ordered,_,need=self.ranked(desired,qty,confirmed,1.+fee,original.etf,
                                      classification[t]==1,"ADD")
            d=[]
            for rank,k in enumerate(ordered,1):
                proposed=desired[k]
                i=int(proposed["index"])
                aim=floor_units(proposed["quantity"])
                got=floor_units(intents[k]["quantity"])
                if aim<=got:
                    continue
                cap=floor_units(.05*self.avg[t,i]) if np.isfinite(self.avg[t,i]) else 0
                o=dict(proposed)
                c=str(o["code"])
                o["limit_price"]=o["limit"]=self.round(o["limit_price"],"BUY",c)
                for field,side in (("lower_limit","SELL"),("upper_limit","BUY")):
                    o[field]=self.round(o[field],side,c)
                d.append(DebtIntent(o,rank,aim,got,cap,aim-got))
            self.known[str(day)]=(float(confirmed),float(need),d)
        original._study_allocate=allocate

    def day(self,batch,ohlc,volume,qty,book,day,fee,path,env,enabled):
        t=self.axis[str(day)]
        confirmed,need,intents=self.known.pop(str(day),(0.,0.,[]))
        return RefillDay(self,t,confirmed,need,intents,batch,ohlc,volume,qty,book,fee,path,env,enabled)


class RefillDay:
    def __init__(self,study,t,confirmed,need,intents,batch,ohlc,volume,qty,book,fee,path,env,enabled):
        self.s=study
        self.t=t
        self.day=study.dates[t]
        self.known_cash=confirmed
        self.desired_cash=need
        self.debts=intents
        self.native=tuple(batch)
        self.batch=batch
        self.raw_price=ohlc
        self.volume=volume
        self.qty=qty
        self.book=book
        self.fee=fee
        self.path=path
        self.env=env
        self.enabled=enabled
        self.due=book.due_date(self.day)
        self.earned=0.
        self.spent=0.
        self.cumulative_early_net=0.
        self.sales=[]
        self.max_credit=0.
        self.max_book_room=0.
        self.max_joint=0.
        self.sent_count=0
        self.fill_count=0
        self.orig_opening_slots=int(np.count_nonzero(qty>=1.))
        self.send_count=Counter()
        for o in batch:
            self.send_count[o["index"]]+=floor_units(o["quantity"])
        for d in self.debts:
            i=d.order["index"]
            d.native_sent=self.send_count[i]
            # Today is read here in the model executor, never by the preopen planner.
            barred=self.market_bar(d.order)
            if barred:
                d.cause=barred
            else:
                d.points=price_path(self.raw_price[i],self.path)

    def market_bar(self,order):
        i=order["index"]
        t=self.t
        actions=self.s.panel["actions"]
        if not np.isclose(actions[t,i],1.,rtol=1e-12,atol=0.):
            return "STALE_ACTION"
        if t==0 or not np.isfinite(self.s.panel["close"][t-1,i]) or self.s.panel["close"][t-1,i]<=0:
            return "STALE_MARK"
        op,hi,lo,cl=self.raw_price[i]
        v=self.volume[i]
        if not np.isfinite([op,hi,lo,cl,v]).all() or min(op,hi,lo,cl,v)<=0 or not (lo-EPS<=op<=hi+EPS and lo-EPS<=cl<=hi+EPS and lo<=hi):
            return "INVALID_BAR"
        if hi==lo and any(np.isclose(hi,order[k],rtol=1e-10,atol=1e-10) for k in ("lower_limit","upper_limit")):
            return "LOCKED_LIMIT"
        return ""

    def extra_clock(self):
        if not self.native or not self.debts:
            return set()
        return {clock for d in self.debts if d.points is not None
                for clock in crossing_times(d.points,d.order["limit_price"]/1.001)}

    def commitments(self):
        shares=Counter()
        pending_new=set()
        reserve=0.
        for o in self.native:
            if o["side"]!="BUY" or o["status"] in INVALID or o["status"]=="FILLED":
                continue
            i=o["index"]
            reserve+=self.env["reserve"](o,self.fee)
            shares[i]+=floor_units(o["quantity"])
            if self.qty[i]<1.:
                pending_new.add(i)
        return reserve,shares,pending_new

    def tick(self,time,new_native,used,fills):
        sales=[o for o in new_native if o["side"]=="SELL"]
        later=sum(float(o["notional"]-o["fee"]) for o in sales)
        if self.earned-self.spent>EPS and self.debts:
            self.try_refills(time,later,used,fills)
        if sales:
            self.earned+=later
            if time<3.:
                self.cumulative_early_net+=later
            self.sales.extend((float(o["event_time"]),int(o["ticket_id"]),float(o["notional"]-o["fee"])) for o in sales)

    def try_refills(self,time,same_event_net,used,fills):
        reserved,unfilled,names=self.commitments()
        starting_credit=self.earned-self.spent
        available=max(0.,self.book.available(self.due,"net")-same_event_net-reserved-RESERVE_BUFFER)
        self.max_credit=max(self.max_credit,starting_credit)
        self.max_book_room=max(self.max_book_room,available)
        self.max_joint=max(self.max_joint,min(starting_credit,available))
        event_reserved=0.
        for d in self.debts:
            if d.points is None or d.sent_today>=d.blocked:
                continue
            d.reach(1,"VENUE_OR_LOT")
            i=d.order["index"]
            board=self.env["_venue_active"]("BOARD",time)
            odd_venue="ODD_INTRADAY" if str(self.day)>="2020-10-26" else "ODD_AFTERHOURS"
            odd=self.env["_venue_active"](odd_venue,time)
            if not (board or odd):
                continue
            price=self.s.round(self.env["_quote"](d.points,time)*1.001,"SELL",d.order["code"])
            if price>d.order["limit_price"]+EPS:
                d.reach(2,"LIMIT_NOT_REACHED_AFTER_SALE")
                continue
            if price>self.raw_price[i,1]+EPS or price<self.raw_price[i,2]-EPS:
                d.reach(2,"ADVERSE_PRICE_OUTSIDE_DAILY_BAR")
                continue
            occupied=int(np.count_nonzero(self.qty>=1.))+sum(self.qty[j]<1. for j in names)
            if self.qty[i]<1. and i not in names and occupied>=15:
                d.reach(3,"NO_PHYSICAL_SLOT_AFTER_NATIVE_RESERVATIONS")
                continue
            remaining=min(d.blocked-d.sent_today,d.desired-self.send_count[i],d.send_cap-self.send_count[i])
            if remaining<1:
                d.reach(4,"KNOWN_SEND_CAP_OR_ORIGINAL_SENT")
                continue
            credit=self.earned-self.spent
            money=min(available,credit)-event_reserved
            limit=d.order["limit_price"]
            plan_board=min(remaining//BOARD*BOARD,permitted_qty(limit,money,self.fee,20.,BOARD)) if board else 0
            plans=[(plan_board,"BOARD")] if plan_board else []
            if plan_board:
                money-=self.env["reserve"]({"quantity":plan_board,"limit_price":limit,"venue":"BOARD"},self.fee)
            cap_odd=(remaining-plan_board)%BOARD if not board else min(BOARD-1,remaining-plan_board)
            plan_odd=min(cap_odd,permitted_qty(limit,money,self.fee,1.,1)) if odd else 0
            if plan_odd:
                plans.append((plan_odd,odd_venue))
            if not plans:
                d.reach(5,"CONFIRMED_CASH_OR_ACTIVE_LOT_INSUFFICIENT")
                continue
            if not self.enabled:
                d.reach(6,"CONTROL_WOULD_SUBMIT")
                continue
            assert self.sales and max(x[0] for x in self.sales)<time
            for shares,venue in plans:
                room=max(0,int(np.floor(.05*self.volume[i]))-floor_units(used[i])-unfilled[i])
                traded=min(shares,room//BOARD*BOARD if venue=="BOARD" else room)
                order=dict(d.order,quantity=shares,qty=shares,venue=venue,ordinal=len(self.batch),
                           ticket_id=len(self.batch),status="REFILL_VOLUME_OR_NATIVE_CAP",
                           refill=True,preopen_funded=False,reserved_cash=0.,integer_ticket_proxy=True,
                           date=str(self.day),signal_date=str(self.s.dates[self.t-1]),settlement_date=self.due,
                           submitted_quantity=shares,activation_time=float(time))
                cost=self.env["reserve"](order,self.fee)
                assert cost<=min(available,self.earned-self.spent)-event_reserved+1e-5
                self.batch.append(order)
                self.sent_count+=1
                d.sent_today+=shares
                self.send_count[i]+=shares
                row=dict(date=str(self.day),signal_date=order["signal_date"],ticket_id=order["ticket_id"],
                         code=order["code"],due=self.due,event_time=time,last_source_sell_time=self.sales[-1][0],
                         prior_native_sell_ids="|".join(str(x[1]) for x in self.sales),priority=d.priority,
                         prior_sale_net=self.earned,prior_refill_spent=self.spent,
                         same_event_sale_net=same_event_net,native_pending_reserve=reserved,
                         book_free_before_order=available-event_reserved,
                         sale_credit_before_order=self.earned-self.spent-event_reserved,
                         reserve_at_limit=cost,limit=limit,model_price=price,venue=venue,
                         prior_intent_desired=d.desired,prior_intent_funded=d.funded,
                         prior_intent_shortage=d.blocked,native_sent_for_code=d.native_sent,
                         sent_qty=shares,total_sent_for_code=self.send_count[i],send_cap=d.send_cap,
                         before_qty=float(self.qty[i]),combined_occupied_slots=occupied,
                         execution_capacity_available=room,filled_qty=traded)
                if traded:
                    actual=traded*price
                    fee_paid=self.env["commission"](order,actual,self.fee)
                    self.book.add(self.due,-actual-fee_paid)
                    self.qty[i]+=traded
                    used[i]+=traded
                    self.spent+=actual+fee_paid
                    event_reserved+=max(0.,cost-actual-fee_paid)
                    available-=actual+fee_paid
                    d.filled_today+=traded
                    self.fill_count+=1
                    order.update(status="FILLED" if traded==shares else "PARTIAL",quantity=traded,qty=traded)
                    fills.append(dict(order,notional=actual,fee=fee_paid,price=price,
                                      event_time=float(time),price_source="SALE_FUNDED_DECLARED_PATH",
                                      fee_rate=fee_paid/actual))
                    d.reach(8,"REFILL_FILLED")
                    assert min(self.book.minimum_projected_balance(),self.book.economic_cash)>=-1e-5
                else:
                    event_reserved+=cost
                    d.reach(7,"SHARED_EXECUTION_CAPACITY")
                self.s.events.append(dict(row,**{"notional":traded*price,
                    "fee":self.env["commission"](order,traded*price,self.fee) if traded else 0.,
                    "model_status":order["status"]}))

    def finish(self):
        for d in self.debts:
            self.s.intents.append(dict(date=str(self.day),code=d.order["code"],rank=d.priority,limit=d.order["limit_price"],
                nominal_qty=d.desired,preopen_funded_qty=d.funded,shortage_qty=d.blocked,known_send_cap=d.send_cap,
                native_sent_qty=d.native_sent,extra_sent_qty=d.sent_today,extra_filled_qty=d.filled_today,
                furthest_gate=d.last_stage,reason=d.cause))
        self.s.days.append(dict(date=str(self.day),confirmed_preopen=self.known_cash,preopen_eligible_demand=self.desired_cash,
            funding_shortfall=self.desired_cash>self.known_cash+1e-7,shortage_intents=len(self.debts),
            slots_before_execution=self.orig_opening_slots,native_sell_fills=len(self.sales),early_sale_net=self.cumulative_early_net,
            same_day_native_sale_net=self.earned,strict_later_sale_credit_peak=self.max_credit,book_free_peak=self.max_book_room,
            combined_free_peak=self.max_joint,refill_sent=self.sent_count,refill_fills=self.fill_count,refill_spend=self.spent))


def instrument_factory(factory,study,enabled):
    """Patch the source that the pinned, corrected 011 factory itself compiles."""
    def compile_hook(source,filename,mode):
        assert filename=="<research-partial-fill-proxy>" and mode=="exec"
        edits={
            "    for time in sorted(times):\n":'''    native_times=times.copy()
    refill=research_refill.day(batch,ohlc,volume,qty,book,day,fee,path,globals(),research_enabled)
    for time in sorted(native_times | refill.extra_clock()):
        if time not in native_times:
            refill.tick(time,(),used,fills)
            continue
        event_start=len(fills)
''',
            "        # Failed preconfigured intents remain counted and unchanged.\n":
                "        refill.tick(time,fills[event_start:],used,fills)\n",
            "    return fills\n":"    refill.finish()\n    return fills\n",
        }
        for before,after in edits.items():
            assert source.count(before)==1,(before,filename)
            source=source.replace(before,after)
        return compile(source,filename,mode)
    factory.__globals__["compile"]=compile_hook
    def apply(simulate,params):
        simulate.__globals__.update(research_refill=study,research_enabled=enabled)
        return factory(simulate,params)
    return apply
