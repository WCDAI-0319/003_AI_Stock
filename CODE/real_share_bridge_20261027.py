"""Own-account daily controller/planner/execution seam, separate from old runs.

Keeps original OHLC/ticket execution as a declared research assumption. Uses no
synthetic action factor. Qualified terms and last-eligible dates are explicit;
subscriptions, entitlement rounding and fraction disposal are not inferred here.
This is a session interface, not an admitted full-period research account.
"""
import copy
import hashlib
import json
import math
from types import CodeType
from decimal import Decimal
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE/c1_execution_activation_20261014'))
import engine_activation as kernel
from real_share_runtime_20261027 import ResearchRuntime, base, canonical, digest
from real_share_no_subscription_20261104 import SubscriptionTerms


def pack(value):
    if isinstance(value,np.ndarray):
        if value.dtype.hasobject:
            raise ValueError('object arrays cannot enter decision snapshots')
        return dict(type='ndarray',dtype=value.dtype.str,value=pack(value.tolist()))
    if isinstance(value,np.generic):
        return pack(value.item())
    if isinstance(value,float):
        if not np.isfinite(value):
            raise ValueError('finite decision floats required')
        return dict(type='float',value=value.hex())
    if isinstance(value,Decimal):
        return dict(type='decimal',value=str(value))
    if isinstance(value,dict):
        pairs=[[pack(k),pack(v)] for k,v in value.items()]
        return dict(type='dict',value=sorted(pairs,key=lambda x:canonical(x[0])))
    if isinstance(value,(list,tuple,set)):
        values=[pack(v) for v in value]
        if isinstance(value,set):values.sort(key=canonical)
        return dict(type={list:'list',tuple:'tuple',set:'set'}[type(value)],value=values)
    if value is None or isinstance(value,(str,bool,int)):
        return value
    raise ValueError('unsupported decision state type')


def unpack(value):
    if not isinstance(value,dict):return value
    kind,payload=value['type'],value['value']
    if kind=='float':
        result=float.fromhex(payload)
        if not np.isfinite(result):raise ValueError('finite decision float required')
        return result
    if kind=='decimal':return Decimal(payload)
    if kind=='ndarray':
        dtype=np.dtype(value['dtype'])
        if dtype.hasobject:raise ValueError('object decision array rejected')
        return np.asarray(unpack(payload),dtype=dtype)
    if kind in ('list','tuple','set'):
        return {'list':list,'tuple':tuple,'set':set}[kind](unpack(v) for v in payload)
    if kind=='dict':
        result={}
        for key,item in payload:
            key=unpack(key)
            if key in result:raise ValueError('duplicate decision state key')
            result[key]=unpack(item)
        return result
    raise ValueError('unsupported decision state tag')


def restore_plain_planner(controller,planner,state):
    planner.__dict__.clear()
    planner.__dict__.update(copy.deepcopy(state))


def restore_fixed_decisions(controller,planner,state):
    from uncapped_execution_20261027 import restore_decisions,_nodes
    restore_decisions(controller,planner,state)
    # The original observer creates this optional field on its first t>0 call.
    # An aborted day must also remove fields absent from the saved prefix.
    for (node,names),saved in zip(_nodes(controller,planner),state):
        for name in names:
            if name not in saved and hasattr(node,name):delattr(node,name)


def code_structure(code):
    """Stable compiler structure, without marshal's object-intern flags."""
    def constant(value):
        if isinstance(value,CodeType):return dict(type='code',value=code_structure(value))
        if isinstance(value,bytes):return dict(type='bytes',value=value.hex())
        if isinstance(value,float):return dict(type='float',value=value.hex())
        if isinstance(value,complex):return dict(type='complex',value=[value.real.hex(),value.imag.hex()])
        if isinstance(value,(tuple,frozenset)):
            values=[constant(x) for x in value]
            return dict(type=type(value).__name__,value=sorted(values,key=canonical) if isinstance(value,frozenset) else values)
        if value is Ellipsis:return dict(type='ellipsis')
        if value is None or isinstance(value,(str,bool,int)):
            return dict(type=type(value).__name__,value=value)
        raise ValueError('unsupported decision code constant')
    return dict(bytecode=code.co_code.hex(),constants=[constant(x) for x in code.co_consts],
        names=code.co_names,varnames=code.co_varnames,freevars=code.co_freevars,cellvars=code.co_cellvars,
        flags=code.co_flags,argcount=code.co_argcount,posonly=code.co_posonlyargcount,kwonly=code.co_kwonlyargcount,
        exceptiontable=code.co_exceptiontable.hex())


def decision_signature(controller,planner,save,load):
    """Bind called methods, explicit codecs and small immutable policy fields."""
    functions={};parameters={};seen=set();queue=[('controller',controller),('planner',planner)]
    def bind(name,function,source_hint=None):
        function=getattr(function,'__func__',function)
        code=getattr(function,'__code__',None)
        if code is None:raise ValueError('explicit decision implementation required')
        path=Path(code.co_filename).resolve()
        generated=None
        if code.co_filename in ('<probe-source-exposure-observer>','<quality-positive-buy-only-planner>'):
            # These two existing fixed160 wrappers compile an observed seam.
            # Bind the actual generated bytecode plus its original class source;
            # the outer wrapper source is a separate node in this same chain.
            if source_hint is None:raise ValueError('generated decision source binding required')
            path=Path(source_hint).resolve();generated=code.co_filename
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError('decision implementation source must be in this checkout')
        functions[name]=dict(module=function.__module__,qualname=function.__qualname__,
            source=path.relative_to(ROOT).as_posix(),generated_label=generated,
            defaults=pack(function.__defaults__),kwdefaults=pack(function.__kwdefaults__),
            code_sha256=digest(code_structure(code)))
    while queue:
        name,node=queue.pop(0)
        if node is None or id(node) in seen:continue
        seen.add(id(node))
        for method in ('decide','plan','apply'):
            if callable(getattr(node,method,None)):
                declared=getattr(type(node),method,None)
                hint=getattr(getattr(declared,'__code__',None),'co_filename',None)
                bind(name+'.'+method,getattr(node,method),hint)
        parameters[name]=pack({key:getattr(node,key) for key in
            ('policy','recipe','r','p','changes','modes','first_only','recipient_mode','etf','e','offset','codes') if hasattr(node,key)})
        for child in ('original','base'):
            item=getattr(node,child,None)
            if item is not None and any(callable(getattr(item,m,None)) for m in ('decide','plan')):
                queue.append((name+'.'+child,item))
    bind('codec.save',save);bind('codec.load',load)
    return dict(functions=functions,parameters=parameters)


def compare_kernel_cash(label,observed,expected,scale_hint=0):
    """Float transport only: >=1e-6 NTD or32 ULPs, never >=half a cent.

    The Decimal book remains authoritative and receives no tolerance credit.
    Very large floats require a different numeric kernel instead of more slack.
    """
    actual=Decimal(str(observed));expected=Decimal(expected)
    if not actual.is_finite() or not expected.is_finite():raise ValueError(label+' nonfinite cash')
    scale=max(abs(float(expected)),abs(float(actual)),abs(float(scale_hint)))
    tolerance=max(Decimal('0.000001'),Decimal(str(math.ulp(scale)))*32)
    if tolerance>=Decimal('0.005'):raise ValueError(label+' exceeds supported float cash precision')
    error=actual-expected
    if abs(error)>tolerance:raise ValueError(label+' kernel/exact cash reconciliation failed')
    return dict(label=label,expected=str(expected),kernel=str(actual),error=str(error),tolerance=str(tolerance))


def gross_by_due(items):
    result={}
    for due,amount in items:
        row=result.setdefault(due,dict(receivable=base.ZERO,payable=base.ZERO))
        row['receivable' if amount>=0 else 'payable']+=abs(amount)
    return result


class OwnAccountBridge:
    def __init__(self,runtime,codes,cfg,planner,controller=None,*,marks,last_seen,
                 last_date,decision_codec=None):
        self.runtime=runtime
        self.codes=tuple(map(str,codes))
        if len(set(self.codes))!=len(self.codes) or '0050' not in self.codes:
            raise ValueError('unique bound Taiwan-stock universe with0050 required')
        self.cfg=copy.deepcopy(cfg)
        self._config_digest=digest(pack(cfg))
        cap=cfg.get('max_orders')
        if isinstance(cap,bool) or not isinstance(cap,int) or not 0<=cap<=15:
            raise ValueError('at most15 actual tickets required')
        self.planner,self.controller=planner,controller
        if decision_codec is None:
            if controller is None:
                decision_codec=(lambda c,p:copy.deepcopy(p.__dict__),
                    restore_plain_planner,
                    'BENCHMARK_STATELESS_PLANNER_DICT_V1')
            else:
                from uncapped_execution_20261027 import decision_snapshot
                decision_codec=(decision_snapshot,restore_fixed_decisions,'FIXED160_SELECTIVE_STATE_V1')
        self.save_decisions,self.load_decisions,self.codec_id=decision_codec
        self._decision_signature=decision_signature(controller,planner,self.save_decisions,self.load_decisions)
        paths={x['source'] for x in self._decision_signature['functions'].values()}
        self._decision_binding=dict(signature=copy.deepcopy(self._decision_signature),
            sources={path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in sorted(paths)})
        self.marks={c:(None if marks.get(c) is None else base.number(marks[c],'prior raw mark')) for c in self.codes}
        self.last_seen={c:last_seen.get(c,'') for c in self.codes}
        self.last_date=last_date
        self.t=0
        self.eligibility={}
        self.code_identity={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__),Path(kernel.__file__))}

    def _guard(self):
        self.runtime._guard_identity()
        if digest(pack(self.cfg))!=self._config_digest:
            raise ValueError('bound planner configuration changed')
        if decision_signature(self.controller,self.planner,self.save_decisions,self.load_decisions)!=self._decision_signature:
            raise ValueError('decision implementation/configuration changed')

    def capture_eligibility(self,event_id,code,at,evidence):
        """Capture own ordinary whole-share ownership at an explicit close.

        The caller must supply a source-qualified last-eligible close. Undelivered
        bonus/fraction claims are not silently treated as issued ordinary stock.
        """
        self._guard();base.evidence(evidence)
        if (not isinstance(event_id,str) or not event_id.strip() or code not in self.codes
                or at[1]!='CLOSE' or base.clock(at)!=self.runtime.book.now):
            raise ValueError('current own-book eligible CLOSE and event/code required')
        quantity=self.runtime.book.tradable(code)+sum((x['quantity'] for x in self.runtime.book._stock.values()
            if x['code']==code and x['delivered']),base.ZERO)
        ref='own_book_snapshot_sha256:'+self.runtime.snapshot()['sha256']
        eligible=base.Eligibility(event_id,code,str(quantity),at,evidence+(ref,))
        key=(code,event_id)
        if key in self.eligibility and self.eligibility[key]!=eligible:
            raise ValueError('captured eligibility cannot be overwritten')
        self.eligibility[key]=eligible
        return eligible

    def _view(self,runtime,marks,due,fraction_values):
        book=runtime.book
        nav=book.nav({c:str(v) for c,v in marks.items() if v is not None},fraction_values=fraction_values)
        values=[];projection=[];available=[]
        for code in self.codes:
            q=book.tradable(code)+book.pending_shares(code)
            fraction=sum((base.number(fraction_values[key]) for key,claim in book._fraction.items()
                          if claim['code']==code),base.ZERO)
            mark=marks.get(code)
            value=q*(mark or base.ZERO)+fraction
            if value and not mark:raise ValueError('raw mark required for economic exposure')
            projected=value/mark if mark else base.ZERO
            if max(projected,book.tradable(code))>2**53:
                raise ValueError('integer inventory exceeds exact frozen-kernel numeric range')
            values.append(value);projection.append(float(projected));available.append(float(book.tradable(code)))
        # This cash proxy gives the old planner the correct own NAV. It is never
        # used as the funding pool; confirmed buying power excludes dividends.
        cash_proxy=nav-sum(values,base.ZERO)
        return dict(nav=nav,planning_quantity=np.asarray(projection),tradable=np.asarray(available),
            marks=np.array([float(marks[c]) if marks[c] else np.nan for c in self.codes]),
            planning_cash=cash_proxy,confirmed=book.buying_power(due))

    def step(self,*,day,signal_date,prior_weights,raw_ohlc,volume_shares,
             price_basis,volume_unit,actions=(),prior_fraction_values=None,close_fraction_values=None,
             raw_action_codes=()):
        self._guard()
        if (not isinstance(raw_action_codes,(tuple,list,set,frozenset))
                or any(not isinstance(code,str) or code not in self.codes for code in raw_action_codes)):
            raise ValueError('bound raw action codes required')
        raw_action_codes=frozenset(raw_action_codes)
        if price_basis!='RAW_UNADJUSTED' or volume_unit!='SHARES':
            raise ValueError('raw execution prices and shares volume required')
        if signal_date!=self.last_date or (self.last_date is not None and day<=self.last_date):
            raise ValueError('strict next-session/prior-signal date binding required')
        weights=np.asarray(prior_weights,float)
        if weights.shape!=(len(self.codes),) or not np.all(np.isfinite(weights)) or np.any(weights<0):
            raise ValueError('finite nonnegative prior target vector required')
        if np.asarray(raw_ohlc).shape!=(len(self.codes),4) or np.asarray(volume_shares).shape!=(len(self.codes),):
            raise ValueError('bound current bar dimensions required')
        candidate=type(self.runtime).restore(self.runtime.snapshot(),self.runtime.book.calendar,self.runtime.identity)
        decisions_before=self.save_decisions(self.controller,self.planner)
        try:
            candidate.frame((day,'PREOPEN'))
            idx=candidate.book.calendar.index(day)
            if idx+2>=len(candidate.book.calendar):raise ValueError('T+2 calendar extension required')
            due=(candidate.book.calendar[idx+2],'CLOSE')
            view=self._view(candidate,self.marks,due,prior_fraction_values or {})
            session_cfg=copy.deepcopy(self.cfg);risk={}
            if self.controller is not None:
                weights,session_cfg,risk=self.controller.decide(self.t,weights.copy(),float(view['nav']),session_cfg)
            budget=int(session_cfg.get('action_budget',self.cfg['max_orders']))
            if not 0<=budget<=15:raise ValueError('action budget exceeds15')
            core=dict(session_cfg,max_orders=budget,outer_ticket_cap=self.cfg['max_orders'])
            intents=self.planner.plan(view['planning_quantity'].copy(),view['marks'].copy(),
                float(view['planning_cash']),np.asarray(weights).copy(),.0035,core,budget,float(view['confirmed']),day)
            clipped=[]
            for raw in intents:
                order=dict(raw);i=order['index']
                if not isinstance(i,(int,np.integer)) or not 0<=i<len(self.codes) or order['code']!=self.codes[i]:
                    raise ValueError('planner code/index binding mismatch')
                if order['side']=='SELL':order['quantity']=min(order['quantity'],view['tradable'][i])
                order['qty']=order['quantity'];order.update(fee_rate=.0035,preopen_funded=True)
                clipped.append(order)
            batch=kernel.map_tickets(clipped,day,self.cfg['max_orders'],integer=True,odd_lots=True)
            reservation=sum((base.number(str(o['quantity']))*base.number(str(o['limit_price']))*Decimal('1.0035')
                for o in batch if o['side']=='BUY'),base.ZERO)
            if reservation>view['confirmed']:raise ValueError('unfunded preopen reservation')
            actions=tuple(actions)
            for terms,eligible in actions:
                if isinstance(terms,(base.CashTerms,base.BonusTerms,SubscriptionTerms)) and self.eligibility.get((terms.code,terms.event_id))!=eligible:
                    raise ValueError('own captured eligibility required')
            candidate.frame((day,'PREOPEN'),actions=actions)
            # Raw corporate-action days quarantine orders even when this book
            # has zero eligibility and therefore no entitlement to apply.
            affected=raw_action_codes|{terms.code for terms,_ in actions if hasattr(terms,'code')}
            for order in batch:
                order.update(date=day,signal_date=signal_date,settlement_date=due[0])
                if order['code'] in affected:order['status']='STALE_ACTION'
                elif self.last_seen.get(order['code'])!=signal_date:order['status']='STALE_MARK'
            # Seed only settled cash and confirmed trade obligations into the
            # unchanged execution kernel. Dividend claims are absent here.
            proxy=kernel.SettlementBook(float(candidate.book.bank_cash),candidate.book.calendar)
            for item in candidate.book._trade_cash.values():proxy.add(item['due'][0],float(item['amount']))
            old_trade_items=[(item['due'][0],item['amount']) for item in candidate.book._trade_cash.values()]
            bank_before_close=candidate.book.bank_cash
            close_clock=base.clock((day,'CLOSE'))
            dividend_paid=sum((x['amount'] for x in candidate.book._cash.values() if x['due']<=close_clock),base.ZERO)
            old_trade_settled=sum((x['amount'] for x in candidate.book._trade_cash.values() if x['due']<=close_clock),base.ZERO)
            dividend_claims_before=candidate.book.cash_claims_total
            qty=np.array([float(candidate.book.tradable(c)) for c in self.codes])
            fills=kernel.execute_batch(batch,np.asarray(raw_ohlc,float),np.asarray(volume_shares,float),qty,proxy,day,.0035,'OHLC','preopen')
            pending_close={c:sum((x['quantity'] for x in candidate.book._stock.values() if x['code']==c
                and x['delivery']<=base.clock((day,'CLOSE')) and x['tradable']<=base.clock((day,'CLOSE'))),base.ZERO) for c in self.codes}
            trades=[];new_trade_items=[];cash_reconciliation=[]
            for fill in fills:
                quantity=base.number(str(fill['quantity']))
                if quantity!=quantity.to_integral_value():raise ValueError('whole actual fill quantity required')
                price=base.number(str(fill['price']));notional=quantity*price;fee=notional*Decimal('0.0035')
                net=notional-fee if fill['side']=='SELL' else -notional-fee
                cash_reconciliation.append(compare_kernel_cash('fill notional',fill['notional'],notional,notional))
                cash_reconciliation.append(compare_kernel_cash('fill fee',fill['fee'],fee,notional))
                fill.update(kernel_fee=fill['fee'],kernel_notional=fill['notional'],
                    fee=str(fee),notional=str(notional),net_cash=str(net),
                    cash_authority='EXACT_DECIMAL_BOOK_GROSS_RESEARCH_COST')
                new_trade_items.append((due[0],net))
                trades.append(dict(trade_id=canonical(['FILL',day,fill['ticket_id']]),code=fill['code'],side=fill['side'],
                    quantity=str(quantity),price=str(fill['price']),settle_at=due,
                    **(dict(tradable_at=(day,'CLOSE')) if fill['side']=='BUY' else {})))
            expected_gross=gross_by_due(old_trade_items+new_trade_items)
            scale=sum((abs(amount) for _,amount in old_trade_items+new_trade_items),base.ZERO)+bank_before_close
            for date in sorted(set(expected_gross)|set(proxy.pending)):
                for kind in ('receivable','payable'):
                    cash_reconciliation.append(compare_kernel_cash('due '+date+' '+kind,
                        proxy.pending.get(date,{}).get(kind,0.),expected_gross.get(date,{}).get(kind,base.ZERO),scale))
            cash_reconciliation.append(compare_kernel_cash('kernel bank',proxy.bank_cash,bank_before_close,scale))
            trade_economic=bank_before_close+sum((a for _,a in old_trade_items+new_trade_items),base.ZERO)
            cash_reconciliation.append(compare_kernel_cash('trade economic cash',proxy.economic_cash,trade_economic,scale))
            candidate.frame((day,'CLOSE'),trades=trades)
            if (candidate.book.bank_cash!=bank_before_close+dividend_paid+old_trade_settled
                    or candidate.book.cash_claims_total!=dividend_claims_before-dividend_paid
                    or candidate.book.bank_cash+candidate.book.trade_cash_total!=trade_economic+dividend_paid):
                raise ValueError('exact bank/trade/dividend cash reconciliation failed')
            expected_remaining=gross_by_due([(d,a) for d,a in old_trade_items+new_trade_items if d>day])
            actual_remaining=gross_by_due([(x['due'][0],x['amount']) for x in candidate.book._trade_cash.values()])
            if actual_remaining!=expected_remaining:raise ValueError('exact due-date trade cash reconciliation failed')
            for i,c in enumerate(self.codes):
                if candidate.book.tradable(c)!=Decimal(str(qty[i]))+pending_close[c]:
                    raise ValueError('kernel/book actual inventory reconciliation failed')
            marks=copy.deepcopy(self.marks);last_seen=self.last_seen.copy()
            closes=np.asarray(raw_ohlc,float)[:,3]
            for code in affected:
                if candidate.book.economic_shares(code) and (not np.isfinite(closes[self.codes.index(code)]) or closes[self.codes.index(code)]<=0):
                    raise ValueError('fresh post-action raw close required for changed units/rights')
            for i,c in enumerate(self.codes):
                if np.isfinite(closes[i]) and closes[i]>0:marks[c]=Decimal(str(closes[i]));last_seen[c]=day
            nav=candidate.book.nav({c:str(v) for c,v in marks.items() if v is not None},fraction_values=close_fraction_values or {})
            capacity=[]
            for i,c in enumerate(self.codes):
                filled=sum((Decimal(str(f['quantity'])) for f in fills if f['code']==c),base.ZERO)
                if filled:
                    observed=base.number(str(volume_shares[i]),'recorded shares volume')
                    capacity.append(dict(code=c,filled_shares=str(filled),recorded_volume_shares=str(observed),
                        daily_volume_ratio=str(filled/observed),above_recorded_daily_volume=filled>observed,
                        interpretation='RECORDED_DAILY_SHARE_VOLUME_PROXY_NOT_INTRADAY_EXECUTION_CERTIFICATION'))
        except Exception:
            self.load_decisions(self.controller,self.planner,decisions_before)
            raise
        self.runtime=candidate;self.marks=marks;self.last_seen=last_seen;self.last_date=day;self.t+=1
        return dict(date=day,nav=str(nav),orders=batch,fills=fills,risk=risk,capacity=capacity,
            cash_reconciliation=cash_reconciliation,dividend_paid_at_close=str(dividend_paid),
            prior_nav=str(view['nav']),confirmed_preopen=str(view['confirmed']),reserved_preopen=str(reservation),
            book_snapshot=candidate.snapshot(),semantics='REAL_SHARE_BOOK_WITH_ORIGINAL_OHLC_RESEARCH_KERNEL_NOT_LIVE')

    def snapshot(self):
        self._guard()
        state=dict(marks=self.marks,last_seen=self.last_seen,last_date=self.last_date,t=self.t,
            eligibility={key:tuple(value) for key,value in self.eligibility.items()},
            decisions=self.save_decisions(self.controller,self.planner))
        payload=dict(schema='OWN_ACCOUNT_SESSION_V1',codes=list(self.codes),cfg=pack(self.cfg),
            codec_id=self.codec_id,code_identity=self.code_identity.copy(),decision_binding=copy.deepcopy(self._decision_binding),
            book=self.runtime.snapshot(),state=pack(state))
        return dict(payload=payload,sha256=digest(payload))

    def restore(self,capsule):
        self._guard();payload=capsule.get('payload',{})
        if digest(payload)!=capsule.get('sha256'):raise ValueError('session snapshot digest mismatch')
        if (payload.get('schema')!='OWN_ACCOUNT_SESSION_V1' or payload.get('codes')!=list(self.codes)
                or payload.get('cfg')!=pack(self.cfg) or payload.get('codec_id')!=self.codec_id
                or payload.get('code_identity')!=self.code_identity or payload.get('decision_binding')!=self._decision_binding):
            raise ValueError('session dependency/configuration mismatch')
        candidate=type(self.runtime).restore(payload['book'],self.runtime.book.calendar,self.runtime.identity)
        state=unpack(payload['state'])
        required={'marks','last_seen','last_date','t','eligibility','decisions'}
        if set(state)!=required:raise ValueError('complete session state required')
        eligibility={key:base.Eligibility(*value) for key,value in state['eligibility'].items()}
        previous=self.save_decisions(self.controller,self.planner)
        try:self.load_decisions(self.controller,self.planner,state['decisions'])
        except Exception:
            self.load_decisions(self.controller,self.planner,previous)
            raise
        self.runtime=candidate;self.marks=state['marks'];self.last_seen=state['last_seen']
        self.last_date=state['last_date'];self.t=state['t'];self.eligibility=eligibility
