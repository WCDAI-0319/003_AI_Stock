"""Causal replacement estimates and pre-open handoff state."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

HORIZON = 20
EDGE = .02
SLIP = .001
EPS = 1.e-8
MODES = ("NONE", "SIGNAL", "LOSS", "GAIN", "MEAN")


def venue_fee(q, price, fee):
    board, odd = divmod(int(q), 1000)
    return ((max(20., board*1000*price*fee) if board else 0.)
            + (max(1., odd*price*fee) if odd else 0.))


def historical_signals(panel, f, etf):
    """As-of J scores and matured 20-session bucket labels, with 2021 freeze."""
    dates = panel["dates"].astype(str)
    assert dates[-1] <= "2025-12-31"
    n = len(dates)
    adjusted = f["index"][:n].copy()
    raw_close = panel["close"]
    vol = panel["volume"]
    valid = (np.isfinite(raw_close) & (raw_close > 0.) & np.isfinite(vol) & (vol > 0.)
             & np.isfinite(adjusted) & (adjusted > 0.))
    adjusted[~valid] = np.nan
    ordinary = np.array([len(str(c)) == 4 and not str(c).startswith("0") for c in panel["codes"]])
    r20, r60 = f["r20"][:n], f["r60"][:n]
    score = .6*(r20-r20[:,etf,None])+.4*(r60-r60[:,etf,None])
    score = np.where(valid & f["coverage20"][:n] & f["coverage60"][:n],score,np.nan)
    levels = np.searchsorted([-.08,-.02,.02,.08], score)
    with np.errstate(invalid="ignore",divide="ignore"):
        returns = adjusted[1:]/adjusted[:-1]-1.
        forward = adjusted[HORIZON:]/adjusted[:-HORIZON]-1.
    daily = np.vstack([np.full(adjusted.shape[1], np.nan), returns])
    risk = pd.DataFrame(daily).rolling(20,min_periods=20).std().to_numpy()
    forward = np.clip(forward-forward[:,etf,None],-.35,.35)
    eligible = np.asarray(panel["eligible"],bool) & ordinary[None,:]
    prediction = np.full(score.shape,np.nan)
    observations = np.zeros(5,int)
    totals = np.zeros(5,float)
    used_days = 0
    records = []
    for j,date in enumerate(dates):
        if date <= "2021-12-31" and j >= HORIZON:
            k = j-HORIZON
            include = eligible[k] & np.isfinite(score[k]) & np.isfinite(forward[k])
            groups = levels[k,include]
            used_days += bool(groups.size)
            observations += np.bincount(groups,minlength=5)
            totals += np.bincount(groups,weights=forward[k,include],minlength=5)
        means = np.divide(totals,observations,out=np.full(5,np.nan),where=observations>=200)
        if used_days >= 120:
            prediction[j] = np.where(np.isfinite(score[j]),means[levels[j]],np.nan)
        records.append(dict(date=date, signal_days=used_days,
                            **{f"n_{b}":int(observations[b]) for b in range(5)},
                            **{f"expected_rel20_{b}":float(means[b]) for b in range(5)}))
    return score,prediction,risk,pd.DataFrame(records)


def shelf_order(cases, mode, prior_winner_mean):
    if mode == "MEAN" and not np.isfinite(prior_winner_mean):
        return []
    order = {
        "SIGNAL": lambda x: x["predicted_old"],
        "LOSS": lambda x: x["open_net_return"],
        "GAIN": lambda x: -x["open_net_return"],
        "MEAN": lambda x: abs(x["open_net_return"]-prior_winner_mean),
    }
    return sorted(cases,key=lambda x:(order[mode](x),x["old"]))


@dataclass
class Pair:
    ident: int
    new: int
    old: int
    start: int
    full_exit: bool
    target_qty: float
    cost: float
    sell_twd: float = 0.
    buy_twd: float = 0.
    booked_t: int = -1
    first_buy_t: int = -1
    last_due: str = ""


class Replacement:
    def __init__(self, mode, model, dates, codes, panel, classifier, avg, tracker, original_round, cfg, policy):
        self.mode = mode
        self.score,self.expected,self.risk,self.calibration = model
        self.dates = dates
        self.codes = codes
        self.panel = panel
        self.classifier = classifier
        self.avg = avg
        self.tracker = tracker
        self.round = original_round
        self.cfg,self.policy = cfg,policy
        self.etf = list(codes).index("0050")
        self.axis = {d:i for i,d in enumerate(dates)}
        self.pair = None
        self.counter = 0
        self.cooldowns = []
        self.audit = []
        self.comparisons = []
        self.protected = np.zeros(len(codes),bool)
        self.episode_win_sum = 0.
        self.episode_win_count = 0
        self.episodes_processed = 0
        self.day_pair_action = None

    def note(self, t, event, pair=None, **columns):
        record = dict(date=self.dates[t], event=event, pair_id=pair.ident if pair else None,
                      new_code=self.codes[pair.new] if pair else None,old_code=self.codes[pair.old] if pair else None)
        self.audit.append(dict(record,**columns))

    def fresh(self,t,qty,marks,weights,nav):
        prior = self.panel["close"][t-1]
        current = qty*np.where(np.isfinite(marks),marks,0.)
        gap = weights*nav-current
        panel_valid = np.isfinite(prior) & (prior > 0.) & np.isclose(prior,marks,rtol=1e-9,atol=1e-8)
        action = np.isclose(self.panel["actions"][t-1],1.,rtol=0.,atol=1e-12)
        buy_min = self.cfg.get("buy_min_error",self.cfg.get("execution_min_error",.01))
        mask = panel_valid & action & (weights > EPS) & ~self.protected & (self.classifier[t] != 2)
        mask &= np.asarray(self.panel["eligible"][t-1],bool)
        mask &= np.isfinite(self.expected[t-1]) & np.isfinite(self.risk[t-1])
        if self.avg is not None:
            mask &= np.isfinite(self.avg[t]) & (.05*self.avg[t] >= 1.)
        mask[self.etf] = False
        return panel_valid, gap, mask & (gap >= buy_min*nav), mask

    def compare(self,t,new,old,qty,marks,need,full,fee,nav,weights):
        old_qty = qty[old]
        sell_band = self.cfg["execution_sell_band"]
        if full and self.policy.get("exit_band") is not None:
            sell_band = self.policy["exit_band"]
        price_old = self.round(marks[old]*sell_band,"SELL",str(self.codes[old]))
        price_new = self.round(marks[new]*self.cfg["execution_buy_band"],"BUY",str(self.codes[new]))
        if price_old <= 0. or price_new <= 0.:
            return None
        want = int(old_qty) if full else min(int(old_qty)-1,int(np.ceil(need/(price_old*(1-.003-.001425-SLIP)))))
        gross = want*price_old
        q_new = max(1,int(np.floor((weights[new]*nav-qty[new]*marks[new])/price_new)))
        cost_sell = venue_fee(want, price_old, fee)+gross*(.003+SLIP)
        cost_buy = venue_fee(q_new,price_new,fee)+q_new*price_new*SLIP
        min_error=self.cfg.get("sell_min_error",self.cfg.get("execution_min_error",.01))
        if full and self.policy.get("exit_band") is not None:
            min_error=self.policy.get("exit_min_error",.002)
        if not full:
            min_error=max(min_error,self.policy.get("stable_gate",0.)/2.)
        expect_old, expect_new = self.expected[t-1,[old,new]]
        value = marks[old]*want
        if want < 1 or value+EPS < nav*min_error:
            return None
        if self.avg is not None:
            known = self.avg[t,old]
            if not np.isfinite(known) or np.floor(.05*known)*5 < want:
                return None
        ro,rn = self.risk[t-1,[old,new]]
        if not np.isfinite([ro,rn,expect_old,expect_new]).all() or rn > min(.05,1.25*ro):
            return None
        charge = cost_sell/gross+cost_buy/(q_new*price_new)
        net = expect_new-expect_old-charge
        e = self.tracker.open.get(old)
        if e is None or e["buy"] <= 0.:
            return None
        marked = old_qty*marks[old]
        p_ret = (e["sell"]+marked-venue_fee(old_qty,marks[old],fee)-.003*int(old_qty)*marks[old])/e["buy"]-1
        return dict(old=old, predicted_old=expect_old,predicted_new=expect_new,
                    gross_difference=expect_new-expect_old, net_edge=net, estimated_cost=charge,
                    open_net_return=p_ret,target_qty=0. if full else old_qty-want,sale_qty=want,
                    sale_limit=price_old, donor_daily_risk=ro, candidate_daily_risk=rn)

    def signal(self,t,qty,marks,cash,weights,confirmed,fee):
        self.day_pair_action=None
        if self.mode == "NONE":
            return weights
        safe=np.where(np.isfinite(marks),marks,0.)
        nav=float(cash+qty@safe)
        assert t>0 and nav>0
        panel_valid,gap,qualified,available=self.fresh(t,qty,marks,weights,nav)
        out=weights.copy()
        native_min=self.cfg.get("sell_min_error",self.cfg.get("execution_min_error",.01))
        native_sell=np.where(qty>=1.,np.maximum(native_min,self.policy.get("stable_gate",0.)/2.),native_min)
        forced=self.protected|(weights<=EPS)|(gap<=-native_sell*nav)
        self.cooldowns=[item for item in self.cooldowns if item[2]>=t and available[item[1]] and not forced[item[0]]]
        for old,_,_,ceiling in self.cooldowns:
            out[old]=min(out[old],ceiling*safe[old]/nav)
        full=bool(np.count_nonzero(qty>=1.)>=15)
        if self.pair is not None:
            pair=self.pair
            since=t-pair.start
            donor_reduction=qty[pair.old]>pair.target_qty+EPS
            needs_sale=donor_reduction and (pair.full_exit and qty[pair.old]>=1. or not pair.full_exit)
            if since > 5 or not available[pair.new] or forced[pair.old]:
                self.note(t,"WAIT_EXPIRED" if since>5 else "CANCEL_SIGNAL_OR_NATIVE_EXIT",pair,
                          sold_twd=pair.sell_twd,bought_twd=pair.buy_twd)
                self.pair=None
                return out
            old,new=pair.old,pair.new
            # Re-estimate both signals and risks at every waiting decision. Costs
            # remain the original conservative estimates from the opening pair.
            rr=self.risk[t-1,[old,new]]
            diff=self.expected[t-1,new]-self.expected[t-1,old]
            if (not np.isfinite([*rr,diff]).all() or rr[1]>min(.05,1.25*rr[0])
                    or diff-pair.cost < EDGE or not panel_valid[old]):
                self.note(t,"CANCEL_EDGE_RECHECK",pair,sold_twd=pair.sell_twd,bought_twd=pair.buy_twd)
                self.pair=None
                return out
            if needs_sale and not full and confirmed>=max(0.,gap[new])*(1.+fee):
                # An outside sale may free the slot and fund the recipient.
                pair.target_qty=float(qty[old])
                needs_sale=False
            out[old]=min(out[old],pair.target_qty*safe[old]/nav)
            self.day_pair_action=(pair,needs_sale)
            self.note(t,"REPLAN_SELL" if needs_sale else "WAIT_BUY",pair,confirmed_twd=confirmed,
                      actual_slot_room=not full,credited_prior_sale=pair.booked_t>=0 and pair.booked_t<t,
                      pending_existing_due=pair.last_due)
            return out
        fresh=np.flatnonzero(qualified & (qty<1.))
        tracked=np.zeros(len(qty),bool)
        if self.tracker.open:
            tracked[list(self.tracker.open)]=True
        retained=np.flatnonzero(panel_valid & ~forced & (qty>=1.) & tracked)
        retained=retained[retained!=self.etf]
        if not len(fresh):
            return out
        if not len(retained):
            self.note(t,"NO_RETAINED_DONOR",native_exit_count=int(np.count_nonzero(forced & (qty>=1.))))
            return out
        new=min(fresh,key=lambda i:(-self.expected[t-1,i],str(self.codes[i])))
        need=max(0.,gap[new]*(1.+fee)-confirmed)
        if not full and need <= EPS:
            return out
        cases=[z for old in retained if (z:=self.compare(t,new,old,qty,marks,need,full,fee,nav,weights)) is not None]
        valid=[z for z in cases if z["net_edge"]>=EDGE]
        for option in cases:
            self.comparisons.append(dict(date=self.dates[t],candidate_code=self.codes[new],donor_code=self.codes[option["old"]],
                                          eligible_net=option["net_edge"]>=EDGE, full_slot=full,
                                          **{k:v for k,v in option.items() if k!="old"}))
        avg=self.episode_win_sum/self.episode_win_count if self.episode_win_count>=10 else np.nan
        ranked=shelf_order(valid,self.mode,avg)
        if not ranked:
            self.note(t,"NO_NET_PAIR",comparison_count=len(cases),edge_pass=len(valid),full_slots=full,confirmed_twd=confirmed)
            return out
        choice=ranked[0]
        self.counter+=1
        pair=Pair(self.counter,new,choice["old"],t,full,choice["target_qty"],choice["estimated_cost"])
        self.pair=pair
        out[pair.old]=min(out[pair.old],pair.target_qty*safe[pair.old]/nav)
        self.day_pair_action=(pair,True)
        self.note(t,"OPEN_PAIR",pair,confirmed_twd=confirmed,needed_twd=need,full_slots=full,
                  donor_market_value_twd=qty[pair.old]*marks[pair.old],new_target=weights[new],
                  winner_mean=avg,native_exit_count=int(np.count_nonzero(forced & (qty>=1.))),latest_default_code=self.codes[shelf_order(valid,"SIGNAL",avg)[0]["old"]],
                  **{k:v for k,v in choice.items() if k!="old"})
        return out

    def observe(self,day,fills,batch,ending):
        t=self.axis[str(day)]
        self.tracker.advance(day,self.panel["actions"][t],fills)
        for episode in self.tracker.completed[self.episodes_processed:]:
            ret=episode["return_pct"]
            if ret>0.:
                self.episode_win_sum+=ret
                self.episode_win_count+=1
        self.episodes_processed=len(self.tracker.completed)
        if self.day_pair_action is None:
            return
        p,selling=self.day_pair_action
        relevant=[ticket for ticket in batch if (selling and ticket["side"]=="SELL" and ticket["index"]==p.old)
                  or (ticket["side"]=="BUY" and ticket["index"]==p.new)]
        for ticket in relevant:
            self.note(t,"SELL_ORDER" if ticket["side"]=="SELL" else "BUY_ORDER",p,
                      ticket=int(ticket["ticket_id"]),ticket_status=ticket.get("status"),
                      order_qty=ticket.get("submitted_quantity",ticket["quantity"]),limit=ticket["limit_price"],
                      venue=ticket.get("venue"),prior_confirmed=(p.booked_t>=0 and p.booked_t<t))
        for f in fills:
            if selling and f["side"]=="SELL" and f["index"]==p.old:
                p.sell_twd+=f["notional"]-f["fee"]
                self.note(t,"SELL_FILL",p,filled_qty=f["quantity"],price=f["price"],pnl_cash_twd=f["notional"]-f["fee"],
                          settle=f["settlement_date"],remaining_qty=ending[p.old])
            elif f["side"]=="BUY" and f["index"]==p.new:
                earlier = p.booked_t>=0 and p.booked_t<t and p.last_due<=str(f["settlement_date"])
                p.buy_twd+=f["notional"]+f["fee"]
                self.note(t,"BUY_AFTER_CONFIRMED_SELL" if earlier else "BUY_FROM_OTHER_CONFIRMED_CASH",p,
                          filled_qty=f["quantity"],price=f["price"],pnl_cash_twd=-(f["notional"]+f["fee"]),
                          settle=f["settlement_date"],remaining_qty=ending[p.new])
                if p.first_buy_t<0:p.first_buy_t=t
        today_sales=[f for f in fills if selling and f["side"]=="SELL" and f["index"]==p.old]
        if today_sales:
            p.booked_t=t
            p.last_due=max(str(f["settlement_date"]) for f in today_sales)
        reduced=ending[p.old]<1. if p.full_exit else ending[p.old]<p.target_qty+1.
        if p.first_buy_t>=0 and p.booked_t>=0 and reduced:
            self.cooldowns.append((p.old,p.new,t+HORIZON,p.target_qty))
            self.note(t,"COMPLETED_PAIR",p,sold_twd=p.sell_twd,bought_twd=p.buy_twd)
            self.pair=None
