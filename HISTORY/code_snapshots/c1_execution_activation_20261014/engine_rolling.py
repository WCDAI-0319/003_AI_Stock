"""Causal historical research execution, NOT broker or corporate-action certification.

Every economic intent is fixed before observing today's quotes. Synthetic
return-unit actions are retained and explicitly segregated in reporting.
The declared common price paths are sensitivity assumptions, not tick data.
"""
from __future__ import annotations

from bisect import bisect_right
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING
from pathlib import Path
import sys
import numpy as np

LEGACY = Path(__file__).resolve().parent.parent/'c1_independent_cash'
sys.path.insert(0,str(LEGACY))
import contingent_cash as frozen_planner
from engine_cash import performance

EPS=1e-8
AFTER_OPEN=1e-6
ODD_START=3.*10./270.  # declared uniform time interpolation, not observed clock


class SettlementBook:
    """Explicit gross obligations; daily CLIENT NETTING is a research assumption.

    bank_cash is the settled-account balance at the model's daily boundary.
    It does not certify intra-day 10:00 debit/11:00 receipt availability.
    """
    def __init__(self, initial_cash, calendar):
        if not np.isfinite(initial_cash) or initial_cash<0:
            raise ValueError('finite nonnegative initial cash required')
        self.bank_cash=float(initial_cash)
        self.calendar=sorted(set(map(str,calendar)))
        self.pending={}
        self.now=None

    def due_date(self, trade_date):
        nxt=bisect_right(self.calendar,str(trade_date))
        if nxt+1>=len(self.calendar):
            raise ValueError('calendar must cover second settlement day')
        return self.calendar[nxt+1]

    @property
    def economic_cash(self):
        return float(self.bank_cash+sum(x['receivable']-x['payable'] for x in self.pending.values()))

    @property
    def receivables(self):
        return float(sum(x['receivable'] for x in self.pending.values()))

    @property
    def payables(self):
        return float(sum(x['payable'] for x in self.pending.values()))

    def add(self,due_date,amount):
        if not np.isfinite(amount):raise ValueError('finite obligation required')
        entry=self.pending.setdefault(str(due_date),dict(receivable=0.,payable=0.))
        entry['receivable' if amount>=0 else 'payable']+=abs(float(amount))

    def advance(self,day):
        day=str(day)
        if self.now is not None and day<self.now:raise ValueError('settlement clock cannot rewind')
        rows=[]
        for due in sorted(d for d in self.pending if d<=day):
            entry=self.pending.pop(due);before=self.bank_cash
            self.bank_cash+=entry['receivable']-entry['payable']
            if self.bank_cash < -1e-5:raise AssertionError('unfunded due-date obligation')
            self.bank_cash=max(0.,self.bank_cash)
            rows.append(dict(date=due,observed_on=day,bank_before=before,
                             bank_after=self.bank_cash,**entry,
                             net_cash_flow=entry['receivable']-entry['payable']))
        self.now=day
        return rows

    def minimum_projected_balance(self):
        balance=self.bank_cash;minimum=balance
        for due in sorted(self.pending):
            entry=self.pending[due];balance+=entry['receivable']-entry['payable']
            minimum=min(minimum,balance)
        return float(minimum)

    def available(self,due_date,policy='net'):
        if policy=='settled':
            return max(0.,self.bank_cash-self.payables)
        if policy!='net':raise ValueError('unknown buying power policy')
        balance=self.bank_cash;levels=[]
        for due in sorted(set(self.pending)|{str(due_date)}):
            entry=self.pending.get(due,dict(receivable=0.,payable=0.))
            balance+=entry['receivable']-entry['payable']
            if due>=str(due_date):levels.append(balance)
        return max(0.,float(min(levels)))

    def can_buy(self,cost,due_date,policy='net'):
        return bool(np.isfinite(cost) and cost>=0 and cost<=self.available(due_date,policy)+EPS)


def tick(price,code):
    if str(code)=='0050':return .01 if price<50 else .05
    if price<10:return .01
    if price<50:return .05
    if price<100:return .1
    if price<500:return .5
    if price<1000:return 1.
    return 5.


def round_price(price,side,code):
    """BUY rounds limit down; SELL rounds up. Apply across grid boundaries."""
    if not np.isfinite(price) or price<=0:raise ValueError('positive price required')
    if side not in ['BUY','SELL']:raise ValueError('unknown side')
    value=Decimal(str(float(price)))
    step=Decimal(str(tick(float(value),code)))
    nearest=(value/step).to_integral_value()*step
    if abs(value-nearest)<=Decimal('1e-9'):
        value=nearest
    value=(value/step).to_integral_value(rounding=ROUND_FLOOR if side=='BUY' else ROUND_CEILING)*step
    return float(value)


def map_tickets(intents,day,cap,integer=True,odd_lots=True):
    """Fixed pre-open splits; a ticket consumes one slot even if never activated."""
    if not isinstance(cap,int) or not 0<=cap<=30:raise ValueError('ticket cap0..30')
    tickets=[]
    for parent,raw in enumerate(intents):
        q=float(raw['quantity'])
        if integer:
            q=int(np.floor(q+1e-9))
            if q<=0:continue
            board=(q//1000)*1000;odd=q%1000
            parts=[]
            if board:parts.append((board,'BOARD'))
            if odd and odd_lots:parts.append((odd,'ODD_INTRADAY' if str(day)>='2020-10-26' else 'ODD_AFTERHOURS'))
        else:parts=[(q,'RETURN_UNIT_PROXY')]
        for amount,venue in parts:
            if len(tickets)>=cap:return tickets
            o=dict(raw,quantity=amount,qty=amount,venue=venue,parent_intent=parent,ordinal=len(tickets),
                   ticket_id=len(tickets),status='UNFILLED')
            if integer:
                o['limit_price']=round_price(raw['limit_price'],raw['side'],raw['code'])
                o['lower_limit']=round_price(raw['lower_limit'],'SELL',raw['code'])
                o['upper_limit']=round_price(raw['upper_limit'],'BUY',raw['code'])
            o['limit']=o['limit_price']
            o['reserved_cash']=o['quantity']*o['limit_price']*(1+raw.get('fee_rate',0.)) if o['side']=='BUY' else 0.
            o['integer_ticket_proxy']=bool(integer)
            tickets.append(o)
    return tickets


def _quote(points,t):
    if t>=3:return float(points[3])
    segment=min(int(t),2);fraction=t-segment
    return float(points[segment]+fraction*(points[segment+1]-points[segment]))


def _venue_active(venue,time):
    if venue=='ODD_AFTERHOURS':return time==4.
    if venue=='ODD_INTRADAY':return ODD_START<=time<=3.
    return time<=3.


def execute_batch(batch,ohlc,volume,qty,book,day,fee,path,funding):
    """Consume a single frozen batch on a global monotone assumed event clock.

    Conditional buys are fixed cash-gated broker intentions: no new selection,
    quantity, price or priority decision. This controller's broker support is
    unverified. The opening/closing auction snapshot prevents backwards use of
    sale proceeds at the same auction. All other times are linear-path proxies.
    """
    if path not in ['OHLC','OLHC'] or funding not in ['conditional','preopen','settled']:
        raise ValueError('unknown execution convention')
    ohlc=np.asarray(ohlc,float);volume=np.asarray(volume,float)
    policy='settled' if funding=='settled' else 'net';due=book.due_date(day)
    points={};times={0.,AFTER_OPEN,ODD_START,1.,2.,3.,4.}
    for o in batch:
        o.setdefault('status','UNFILLED')
        if o.get('status') in ['STALE_ACTION','STALE_MARK']:
            continue
        i=o['index'];op,hi,lo,cl=ohlc[i]
        if (not np.all(np.isfinite([op,hi,lo,cl,volume[i]])) or min(op,hi,lo,cl,volume[i])<=0
                or lo>hi or op<lo-EPS or op>hi+EPS or cl<lo-EPS or cl>hi+EPS):
            o['status']='INVALID_BAR';continue
        if hi==lo and any(np.isclose(hi,o[k],rtol=1e-10,atol=1e-10) for k in ['lower_limit','upper_limit']):
            o['status']='LOCKED_LIMIT';continue
        p=np.array([op,hi,lo,cl]) if path=='OHLC' else np.array([op,lo,hi,cl])
        points[o['ticket_id'] if 'ticket_id' in o else o['ordinal']]=p
        for segment in range(3):
            a,b=p[segment:segment+2];limit=o['limit_price']
            if abs(b-a)>EPS and min(a,b)-EPS<=limit<=max(a,b)+EPS:
                times.add(float(segment+np.clip((limit-a)/(b-a),0.,1.)))
    # Numeric crossings arbitrarily close to a declared auction must share its
    # clock/snapshot. Otherwise a 09:10-1e-15 crossing bypasses the auction gate.
    anchors=[0.,AFTER_OPEN,ODD_START,1.,2.,3.,4.]
    times={next((a for a in anchors if abs(t-a)<=1e-12),t) for t in times}
    fills=[]
    for time in sorted(times):
        # Auction eligibility is fixed before processing any sale in that auction.
        auction=time in [0.,ODD_START,3.,4.]
        auction_budget=book.available(due,policy)
        eligible=set()
        if auction:
            for o in batch:
                key=o.get('ticket_id',o['ordinal'])
                if key not in points or o['status']=='FILLED' or o['side']!='BUY':continue
                venue=o.get('venue','BOARD')
                if not _venue_active(venue,time):continue
                requirement=float(o['quantity']*o['limit_price']*(1+fee))
                if requirement<=auction_budget+EPS:
                    eligible.add(key);auction_budget-=requirement
        changed=True
        while changed:
            changed=False
            for o in batch:
                key=o.get('ticket_id',o['ordinal'])
                if key not in points or o['status']=='FILLED':continue
                venue=o.get('venue','BOARD')
                if not _venue_active(venue,time):continue
                price=_quote(points[key],time)
                favorable=price<=o['limit_price']+EPS if o['side']=='BUY' else price>=o['limit_price']-EPS
                if not favorable:continue
                if o.get('integer_ticket_proxy'):
                    # Adverse rounding of an assumed executable quote.
                    price=round_price(price,'SELL' if o['side']=='BUY' else 'BUY',o['code'])
                    if (o['side']=='BUY' and price>o['limit_price']+EPS) or (o['side']=='SELL' and price<o['limit_price']-EPS):
                        continue
                quantity=float(o['quantity']);charge=quantity*price*fee
                if o['side']=='BUY':
                    requirement=quantity*o['limit_price']*(1+fee)
                    if funding in ['preopen','settled'] and not o.get('preopen_funded',False):continue
                    if auction and key not in eligible:continue
                    if not book.can_buy(requirement,due,policy):
                        o['funding_wait_events']=o.get('funding_wait_events',0)+1
                        continue
                    activation=0. if o.get('preopen_funded') else time
                    qty[o['index']]+=quantity
                    book.add(due,-quantity*price-charge)
                else:
                    if quantity>qty[o['index']]+EPS:raise AssertionError('sale exceeds current research inventory')
                    activation=0.
                    qty[o['index']]=max(0.,qty[o['index']]-quantity)
                    book.add(due,quantity*price-charge)
                o['status']='FILLED';o['activation_time']=activation
                source=('ODD_CLOSE_PROXY' if venue=='ODD_AFTERHOURS' else
                        'OPEN_AUCTION' if time==0. else 'DECLARED_PATH_PROXY')
                record=dict(o,price=float(price),fee=float(charge),notional=quantity*price,
                            event_time=float(time),activation_time=float(activation),price_source=source,
                            settlement_date=due,fee_rate=fee)
                fills.append(record);changed=True
                if book.minimum_projected_balance()<-1e-5 or book.economic_cash<-1e-5:
                    raise AssertionError('cash deficit or borrowing')
        # Failed preconfigured intents remain counted and unchanged.
    for o in batch:
        if o['status']=='UNFILLED' and o.get('funding_wait_events',0):o['status']='UNFUNDED_AT_ELIGIBLE_PRICES'
    return fills


def simulate(panel,targets,fee,cfg,calendar,path='OHLC',funding='conditional',integer=True,initial_capital=1e6,odd_lots=True,controller=None,record_ledgers=True,allow_forward=False,planner=None):
    dates=np.asarray(panel['dates']).astype(str);codes=np.asarray(panel['codes']).astype(str)
    if np.any(dates>='2026-01-01') and not allow_forward:raise ValueError('historical engine rejects future observations')
    rows,columns=panel['close'].shape
    if np.asarray(targets).shape!=(rows,columns):raise ValueError('target shape')
    cap=int(cfg['max_orders']);intent_cap=int(cfg.get('action_budget',cap))
    book=SettlementBook(initial_capital,calendar);qty=np.zeros(columns);marks=np.full(columns,np.nan)
    last_seen=np.full(columns,'',dtype='<U10');contribution=np.zeros(columns)
    series=['nav','cash','bank_cash','receivables','payables','pending_net','available_commitment',
            'strict_settled_available','minimum_projected_balance','turnover','count','exposure','concentration',
            'top3_weight','hhi','order_count','fill_count','fees','prior_net_cash','planned_buy_commitment',
            'fractional_residue_value','stale_mark_value','stale_holdings_count','action_affected_holdings',
            'integer_ticket_count','board_ticket_count','odd_ticket_count','primary_intent_count',
            'bank_cash_preopen','receivables_preopen','payables_preopen',
            'confirmed_buying_power_preopen','primary_buy_reservation','parking_buy_reservation','unreserved_buying_power_preopen','parking_sell_intents','parking_value']
    result=dict(dates=dates.copy(),initial_nav=float(initial_capital),orders=[],fills=[],holdings=[],settlements=[],risk=[])
    result.update({k:np.zeros(rows) for k in series})
    all_ohlc=np.stack([panel[k] for k in ['open','high','low','close']],axis=-1)
    for t,day in enumerate(dates):
        # Today T+2 receipts arrive after the opening, not in its bank balance.
        # Settle earlier calendar days (including non-trading settlement-only days)
        # before planning; settle today's obligations only at the daily boundary.
        yesterday=str(np.datetime64(day,'D')-np.timedelta64(1,'D'))
        result['settlements'].extend(book.advance(yesterday))
        result['bank_cash_preopen'][t]=book.bank_cash
        result['receivables_preopen'][t]=book.receivables
        result['payables_preopen'][t]=book.payables
        cash=book.economic_cash
        previous=qty*np.where(np.isfinite(marks),marks,0.);prior_nav=float(cash+previous.sum())
        due=book.due_date(day)
        # No today's quote, volume, target or action is examined while planning.
        weights=targets[t-1] if t else np.zeros(columns)
        session_cfg=cfg
        if controller is not None:
            weights,session_cfg,risk=controller.decide(t,weights,prior_nav,cfg)
            result['risk'].append(dict(date=str(day),signal_date=str(dates[t-1]) if t else '',**risk))
        day_intent_cap=int(session_cfg.get('action_budget',intent_cap))
        core={**session_cfg,'max_orders':day_intent_cap,'outer_ticket_cap':cap}
        confirmed=book.available(due,'settled' if funding=='settled' else 'net')
        result['confirmed_buying_power_preopen'][t]=confirmed
        if planner is None:
            intents=frozen_planner.plan_orders(qty,marks,cash,weights,fee,core,day_intent_cap) if t else []
        else:
            intents=planner.plan(qty,marks,cash,weights,fee,core,day_intent_cap,confirmed,day) if t else []
        result['primary_intent_count'][t]=len(intents)
        if funding in ['preopen','settled']:
            available=book.available(due,'settled' if funding=='settled' else 'net')
            total=sum(o['reserved_cash'] for o in intents)
            scale=min(1.,available/total) if total else 1.
            for o in intents:
                if o['side']=='BUY':o['quantity']=o['qty']=o['quantity']*scale
        for o in intents:
            o.update(code=str(codes[o['index']]),fee_rate=fee,
                     preopen_funded=funding in ['preopen','settled'])
        day_cap=int(session_cfg.get('operating_ticket_cap',cap))
        if not 0<=day_cap<=cap:raise ValueError('scheduled ticket cap exceeds allowance')
        batch=map_tickets(intents,day,day_cap,integer,odd_lots)
        for o in batch:o.update(date=str(day),signal_date=str(dates[t-1]),settlement_date=due)
        result['primary_buy_reservation'][t]=sum(o['reserved_cash'] for o in batch if o['side']=='BUY' and not o.get('parking_intent',False))
        result['parking_buy_reservation'][t]=sum(o['reserved_cash'] for o in batch if o['side']=='BUY' and o.get('parking_intent',False))
        result['parking_sell_intents'][t]=sum(o['side']=='SELL' and o.get('parking_release',False) for o in batch)
        result['unreserved_buying_power_preopen'][t]=max(0.,confirmed-result['primary_buy_reservation'][t]-result['parking_buy_reservation'][t])
        result['prior_net_cash'][t]=cash
        result['planned_buy_commitment'][t]=sum(o['reserved_cash'] for o in batch)
        if funding in ['preopen','settled'] and result['planned_buy_commitment'][t]>book.available(due,'settled' if funding=='settled' else 'net')+1e-5:
            raise AssertionError('pre-open committed batch exceeds available resources')
        # Events are existing synthetic reference neutralizations, not certified shares.
        factor=np.asarray(panel['actions'][t],float)
        if np.any(~np.isfinite(factor)) or np.any(factor<=0):raise ValueError('positive action factors required')
        affected=~np.isclose(factor,1.,rtol=1e-12,atol=0.)
        result['action_affected_holdings'][t]=int(np.count_nonzero(affected&(qty>EPS)))
        qty*=factor;marks/=factor
        for o in batch:
            if affected[o['index']]:o['status']='STALE_ACTION'
            elif integer and t and last_seen[o['index']]!=dates[t-1]:o['status']='STALE_MARK'
        fills=execute_batch(batch,all_ohlc[t],panel['volume'][t],qty,book,day,fee,path,funding)
        result['settlements'].extend(book.advance(day))
        flow=np.zeros(columns);gross=0.;fees=0.
        for f in fills:
            signed=f['quantity'] if f['side']=='BUY' else -f['quantity']
            flow[f['index']]-=signed*f['price']+f['fee'];gross+=f['notional'];fees+=f['fee']
        close=np.asarray(panel['close'][t]);good=np.isfinite(close)&(close>0)
        marks[good]=close[good];last_seen[good]=day
        values=qty*np.where(np.isfinite(marks),marks,0.)
        contribution+=values-previous+flow
        nav=float(book.economic_cash+values.sum());weights=values/nav if nav>0 else np.zeros(columns)
        result['nav'][t]=nav;result['cash'][t]=book.economic_cash;result['bank_cash'][t]=book.bank_cash
        result['receivables'][t]=book.receivables;result['payables'][t]=book.payables
        result['pending_net'][t]=book.receivables-book.payables
        result['available_commitment'][t]=book.available(due)
        result['strict_settled_available'][t]=book.available(due,'settled')
        result['minimum_projected_balance'][t]=book.minimum_projected_balance()
        result['turnover'][t]=gross/prior_nav if prior_nav else 0.
        result['count'][t]=np.count_nonzero(qty>EPS);result['exposure'][t]=weights.sum()
        result['concentration'][t]=weights.max(initial=0.);result['top3_weight'][t]=np.sort(weights)[-3:].sum()
        result['parking_value'][t]=values[list(codes).index('0050')] if planner is not None and planner.policy.get('parking_max',0)>0 else 0.
        result['hhi'][t]=np.sum(weights**2);result['order_count'][t]=len(batch);result['fill_count'][t]=len(fills)
        result['fees'][t]=fees
        residue=qty-np.floor(qty+1e-9)
        result['fractional_residue_value'][t]=float((np.maximum(residue,0.)*np.where(np.isfinite(marks),marks,0.)).sum())
        stale=(qty>EPS)&~good
        result['stale_mark_value'][t]=float(values[stale].sum());result['stale_holdings_count'][t]=stale.sum()
        result['integer_ticket_count'][t]=sum(o.get('integer_ticket_proxy',False) for o in batch)
        result['board_ticket_count'][t]=sum(o['venue']=='BOARD' for o in batch)
        result['odd_ticket_count'][t]=sum(o['venue'].startswith('ODD') for o in batch)
        if nav<=0 or book.economic_cash<-1e-5 or len(batch)>cap:raise AssertionError('portfolio constraint')
        if record_ledgers:
            result['orders'].extend(batch);result['fills'].extend(fills)
        for i in (np.flatnonzero(qty>EPS) if record_ledgers else []):
            result['holdings'].append(dict(date=str(day),code=str(codes[i]),quantity=float(qty[i]),
                research_return_units=float(qty[i]),mark=float(marks[i]),value=float(values[i]),
                weight=float(weights[i]),last_observed_date=str(last_seen[i]),stale_mark=bool(not good[i]),
                corporate_entitlement_certified=False))
    result['stock_contribution']={str(c):float(p) for c,p in zip(codes,contribution)}
    residual=float(result['nav'][-1]-initial_capital-contribution.sum())
    if abs(residual)>max(1e-4,result['nav'][-1]*1e-10):raise AssertionError('stock attribution fails')
    result['attribution_residual']=residual
    result['metrics']=performance(dates,result['nav'],initial_capital,initial_date=dates[0])
    result['state']=dict(qty=qty,marks=marks,last_seen=last_seen,bank_cash=book.bank_cash,
                         pending=book.pending,economic_cash=book.economic_cash)
    result['conventions']=dict(record_ledgers=record_ledgers,decision_seam='prior_close_only',path=path,funding=funding,integer_tickets=integer,odd_lots=odd_lots,
         outer_ticket_cap=cap,legacy_economic_intent_budget=intent_cap,
         corporate_actions='synthetic_return_units_NOT_certified_entitlements',
         net_settlement='client_daily_netting_assumption_NOT_verified_bank_or_broker_contract',
         odd_lot_prices='ordinary_OHLC_proxy_NOT_observed_odd_lot_market')
    return result
