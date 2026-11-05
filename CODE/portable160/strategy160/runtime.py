import copy
import hashlib
import json
import math
import platform
from datetime import date
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
from .loader import ROOT,calculations

NUMERIC=('open','high','low','close','volume','actions','revenue_yoy_pct','prior_revenue_yoy_pct','revenue_age_days')
FIELDS={'dates','codes','eligible','revenue_available_at',*NUMERIC}
ACCOUNT={'schema','dataset_type','signal_date','order_date','price_basis','volume_unit','bank_cash',
         'positions','trade_obligations','dividend_claims','pending_positions','calendar','actions_today'}
OPTIONAL_ACCOUNT={'trading_calendar'}


def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()


def iso(value,label):
    try:valid=isinstance(value,str) and date.fromisoformat(value).isoformat()==value
    except ValueError:valid=False
    if not valid:
        raise ValueError(label+' must be ISO date')
    return value


def number(x,label,nonnegative=True):
    if isinstance(x,bool):raise ValueError(label+' is not a number')
    d=Decimal(str(x))
    if not d.is_finite() or (nonnegative and d<0):raise ValueError(label+' must be finite and nonnegative')
    return d


def read_market(path):
    with np.load(path,allow_pickle=False) as z:
        if set(z.files)!=FIELDS:raise ValueError('market fields must be exactly '+','.join(sorted(FIELDS)))
        panel={k:z[k].copy() for k in z.files}
    dates=panel['dates'];codes=panel['codes']
    if dates.ndim!=1 or len(dates)<241:raise ValueError('market requires at least 241 observed sessions')
    if codes.ndim!=1 or len(codes)<2 or codes.dtype.kind not in 'US':raise ValueError('codes must be string axis')
    if dates.dtype.kind not in 'US':raise ValueError('dates must be string axis')
    for d in dates:iso(str(d),'market date')
    if any(not str(c) or len(str(c))>32 or not str(c).isascii() or not str(c).isalnum() for c in codes):
        raise ValueError('codes must be nonempty ASCII identifiers up to 32 characters')
    panel['dates']=dates.astype('U10');panel['codes']=codes.astype('U32')
    dates=panel['dates'];codes=panel['codes']
    if list(dates)!=sorted(set(dates)):raise ValueError('dates must be unique and increasing')
    for d in dates:iso(str(d),'market date')
    if list(codes)!=sorted(set(codes)) or list(codes).count('0050')!=1:raise ValueError('codes must be unique sorted strings including 0050')
    shape=(len(dates),len(codes))
    for field in FIELDS-{'dates','codes'}:
        if panel[field].shape!=shape:raise ValueError('market shape mismatch: '+field)
    if panel['eligible'].dtype.kind!='b':raise ValueError('eligible requires booleans')
    for field in NUMERIC:
        panel[field]=np.asarray(panel[field],dtype=np.float64)
        if np.isinf(panel[field]).any():raise ValueError('infinite market data: '+field)
    if not np.isfinite(panel['actions']).all() or (panel['actions']<=0).any():raise ValueError('actions must be finite positive factors')
    finite=np.isfinite(panel['close'])
    if (panel['close'][finite]<=0).any():raise ValueError('close must be positive or NaN')
    bad=finite&(np.isfinite(panel['high']))&(np.isfinite(panel['low']))&((panel['close']<panel['low'])|(panel['close']>panel['high'])|(panel['high']<panel['low']))
    if bad.any():raise ValueError('invalid OHLC bounds')
    avail=panel['revenue_available_at']
    if avail.dtype.kind not in 'US':raise ValueError('revenue_available_at must be a string array')
    for v in np.unique(avail):
        if str(v):iso(str(v),'revenue_available_at')
    avail=avail.astype('U10');panel['revenue_available_at']=avail
    for j in range(len(dates)):
        known=avail[j]!=''
        age=panel['revenue_age_days'][j]
        if (np.isfinite(age)&~known).any():raise ValueError('revenue age requires availability date')
        if (avail[j,known]>dates[j]).any():raise ValueError('future revenue_available_at')
        for v in avail[j,known]:iso(str(v),'revenue_available_at')
        for i in np.flatnonzero(known):
            expected=(date.fromisoformat(str(dates[j]))-date.fromisoformat(str(avail[j,i]))).days
            if not np.isfinite(age[i]) or age[i]!=expected:raise ValueError('revenue age must match calendar days since availability')
    e=list(codes).index('0050')
    if not np.isfinite(panel['close'][-1,e]) or not panel['volume'][-1,e]>0:raise ValueError('fresh latest 0050 quote required')
    return panel


def panel_hash(panel,count=None):
    h=hashlib.sha256()
    for key in sorted(panel):
        x=panel[key] if key=='codes' else panel[key][:count]
        h.update(key.encode()+b'\0'+str(x.dtype).encode()+b'\0'+str(x.shape).encode()+b'\0'+x.tobytes())
    return h.hexdigest()


def holdings(raw,codes,label):
    if not isinstance(raw,dict) or any(k not in codes for k in raw):raise ValueError(label+' contains unknown position code')
    values=np.zeros(len(codes))
    for k,v in raw.items():
        d=number(v,label)
        if d!=d.to_integral_value() or d>2**53:raise ValueError(label+' requires whole exact shares')
        values[codes.index(k)]=float(d)
    return values


def calendar_dates(value,label):
    if not isinstance(value,list):raise ValueError(label+' requires sorted unique dates')
    for item in value:iso(item,label)
    if value!=sorted(set(value)):raise ValueError(label+' requires sorted unique dates')
    return list(value)


def calendar_binding(raw):
    settlement=calendar_dates(raw['calendar'],'settlement calendar')
    if 'trading_calendar' in raw:
        trading=calendar_dates(raw['trading_calendar'],'trading calendar')
        mode='EXPLICIT_TRADING_AND_SETTLEMENT_V1'
    else:
        if raw['dataset_type']!='SYNTHETIC':
            raise ValueError('USER_SUPPLIED requires explicit trading_calendar')
        trading=settlement.copy();mode='SYNTHETIC_V1_SHARED_CALENDAR'
    return dict(mode=mode,trading_calendar=trading,settlement_calendar=settlement)


def guard_calendar_resume(previous,current):
    if not isinstance(previous,dict) or set(previous)!=set(current):
        raise ValueError('state calendar binding required')
    if previous['mode']!=current['mode']:raise ValueError('state calendar mode changed')
    for key in ['trading_calendar','settlement_calendar']:
        old=calendar_dates(previous[key],'state '+key)
        if current[key][:len(old)]!=old:raise ValueError('state calendar prefix changed: '+key)


def account_view(raw,panel,kernel):
    if not isinstance(raw,dict) or set(raw) not in (ACCOUNT,ACCOUNT|OPTIONAL_ACCOUNT):
        raise ValueError('account fields must be required fields and optional trading_calendar')
    if raw['schema']!='strategy160.account.v1':raise ValueError('unknown account schema')
    if raw['dataset_type'] not in ['SYNTHETIC','USER_SUPPLIED']:raise ValueError('dataset_type must be SYNTHETIC or USER_SUPPLIED')
    if raw['price_basis']!='RAW_UNADJUSTED' or raw['volume_unit']!='SHARES':raise ValueError('RAW_UNADJUSTED prices and SHARES volume required')
    signal=iso(raw['signal_date'],'signal_date');day=iso(raw['order_date'],'order_date')
    if signal!=str(panel['dates'][-1]) or day<=signal:raise ValueError('signal_date must be final observed date; order_date must be later')
    binding=calendar_binding(raw);cal=binding['settlement_calendar'];trading=binding['trading_calendar']
    if signal not in trading or day not in trading or trading.index(day)!=trading.index(signal)+1:
        raise ValueError('order_date must be the next session in trading_calendar')
    if day not in cal or signal not in cal or cal.index(day)+2>=len(cal):raise ValueError('calendar must contain signal/order dates and T+2 extension')
    codes=list(panel['codes']);actual=holdings(raw['positions'],codes,'positions');pending=holdings(raw['pending_positions'],codes,'pending_positions')
    if ((actual+pending)>2**53).any():raise ValueError('position total exceeds exact share range')
    marks=np.full(len(codes),np.nan);seen=['']*len(codes)
    for i in range(len(codes)):
        good=np.flatnonzero(np.isfinite(panel['close'][:,i])&(panel['close'][:,i]>0))
        if len(good):marks[i]=panel['close'][good[-1],i];seen[i]=str(panel['dates'][good[-1]])
        if actual[i]+pending[i]>0 and not np.isfinite(marks[i]):raise ValueError('position has no raw mark')
    bank=number(raw['bank_cash'],'bank_cash');book=kernel.SettlementBook(float(bank),cal)
    for row in raw['trade_obligations']:
        if not isinstance(row,dict) or set(row)!={'due','amount'}:raise ValueError('trade obligation requires due/amount')
        due=iso(row['due'],'trade due')
        if due<=signal or due not in cal:raise ValueError('trade due must be unsettled and in calendar')
        book.add(due,float(number(row['amount'],'trade cash',False)))
    if book.minimum_projected_balance()<-1e-8:raise ValueError('unfunded trade cash obligation')
    dividend=Decimal(0)
    for row in raw['dividend_claims']:
        if not isinstance(row,dict) or set(row)!={'due','amount'}:raise ValueError('dividend claim requires due/amount')
        if iso(row['due'],'dividend due')<=signal:raise ValueError('past dividend cash must already be in bank_cash')
        dividend+=number(row['amount'],'dividend cash')
    actions=raw['actions_today']
    if not isinstance(actions,list) or len(actions)!=len(set(actions)) or any(c not in codes for c in actions):raise ValueError('actions_today requires unique known codes')
    planning_cash=book.economic_cash+float(dividend)
    nav=planning_cash+float(np.sum((actual+pending)*np.where(np.isfinite(marks),marks,0.)))
    if not math.isfinite(nav) or nav<=0:raise ValueError('positive finite account NAV required')
    due=book.due_date(day)
    return dict(codes=codes,qty=actual+pending,tradable=actual,marks=marks,seen=seen,
        planning_cash=planning_cash,nav=nav,confirmed=book.available(due,'net'),due=due,
        calendar_binding=binding)


def prepare(panel,c):
    cfg=c['cfg'];calc=calculations()
    native=calc.signal.targets(panel,calc.signal.features(panel),cfg)
    f=calc.alpha.build_features(panel,native)
    for k in [5,10]:
        x=f['index'];r=np.full_like(x,np.nan);np.divide(x[k:],x[:-k],out=r[k:],where=np.isfinite(x[:-k])&(x[:-k]>0));r[k:]-=1;f['r'+str(k)]=r
    long,ready=calc.p3.long_targets(panel,f,dict(calc.p3.DEFAULT,**c['recipe']['long']))
    f.update(calc.p3.shadow_returns(f['index'],long))
    drift=calc.anchor.anchor_targets(native,f['index'],drift=True)
    e=list(panel['codes']).index('0050')
    confirmed=np.array([calc.state.market_allowed(f,j,e) for j in range(len(native))],bool)
    raw=calc.allocation.confirmed_allocation(native,drift,confirmed)
    f.update(calc.anchor.core_shadow(f['index'],raw))
    return calc,f,raw,long,ready,e


def run(market_path,account_path,state_path=None):
    panel=read_market(market_path);account=json.loads(Path(account_path).read_text(encoding='utf8'))
    config=json.loads((ROOT/'settings.json').read_text())
    calc,f,raw,long,ready,e=prepare(panel,config);view=account_view(account,panel,calc.kernel)
    n=len(panel['dates']);codes=view['codes'];date=account['order_date']
    stock=np.zeros((n+1,len(codes)),dtype=np.uint8);confirmed=np.zeros(n+1,bool)
    for t in range(n+1):
        _,labels=calc.state.classify(f,t-1,e);stock[t]=np.select([labels=='STRONG',labels=='WEAK',labels=='MIXED'],[1,2,3],0)
        confirmed[t]=calc.state.market_allowed(f,t-1,e)
    base=calc.p3.Controller(f,codes,config['recipe'],long,ready)
    probe=calc.probe.Controller(base,dict(kind='probe',destination='cash'))
    ctrl=calc.recycle.StrongRecycleController(probe,stock,confirmed,e)
    planner=calc.planner.IntegrationPlanner(codes,config['policy'],'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
    quality=calc.quality.QualityPlanner(planner,stock,list(panel['dates'])+[date],first_only=True)
    environment=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__)
    state_input=None
    if state_path:
        state=json.loads(Path(state_path).read_text(encoding='utf8'));p=state.get('payload',{})
        if state.get('sha256')!=digest(p) or p.get('schema')!='strategy160.state.v2':raise ValueError('state digest/schema mismatch')
        if p.get('code_identity')!=calc.identity or p.get('environment')!=environment or p.get('codes')!=codes:raise ValueError('state dependency mismatch')
        guard_calendar_resume(p.get('calendar_binding'),view['calendar_binding'])
        if p.get('last_signal_date')!=str(panel['dates'][-2]) or p.get('last_order_date')!=account['signal_date']:
            raise ValueError('state requires exactly one new session; duplicate/stale state rejected')
        if p.get('market_prefix_sha256')!=panel_hash(panel,n-1):raise ValueError('state historical market prefix changed')
        base.current=float(p['p3']['current']);base.good=int(p['p3']['good'])
        if base.current not in [0.,.25,.5,.75] or not 0<=base.good<=2:raise ValueError('state P3 bounds')
        for name,dtype in [('restore',float),('confirm',int),('blocked',bool)]:
            a=np.asarray(p['probe'][name],dtype=dtype)
            if a.shape!=(len(codes),):raise ValueError('state probe axes')
            setattr(probe,name,a)
        if not np.isin(probe.restore,[0.,.25,.5,.75,1.]).all() or not np.isin(probe.confirm,[0,1,2]).all():raise ValueError('state probe bounds')
        probe.nav=list(p['probe']['nav']);planner.ages=np.asarray(p['planner_ages'],int)
        if planner.ages.shape!=(len(codes),):raise ValueError('state planner axes')
        state_input=state['sha256']
    weights,session_cfg,risk=ctrl.decide(n,raw[-1].copy(),view['nav'],copy.deepcopy(config['cfg']))
    core=dict(session_cfg,max_orders=session_cfg.get('action_budget',15),outer_ticket_cap=15)
    intents=quality.plan(view['qty'],view['marks'],view['planning_cash'],weights,.0035,core,core['max_orders'],view['confirmed'],date)
    for row in intents:
        if row['side']=='SELL':row['quantity']=row['qty']=min(row['quantity'],view['tradable'][row['index']])
    orders=calc.kernel.map_tickets(intents,date,15,integer=True,odd_lots=True)
    for row in orders:
        row['status']='STALE_ACTION' if row['code'] in account['actions_today'] else 'STALE_MARK' if view['seen'][row['index']]!=account['signal_date'] else 'PLANNED'
    reserved=sum(o['reserved_cash'] for o in orders)
    if reserved>view['confirmed']+1e-6:raise ValueError('reservation exceeds confirmed buying power')
    payload=dict(schema='strategy160.state.v2',code_identity=calc.identity,environment=environment,codes=codes,
        calendar_binding=copy.deepcopy(view['calendar_binding']),
        last_signal_date=account['signal_date'],last_order_date=date,market_prefix_sha256=panel_hash(panel),
        p3=dict(current=float(base.current),good=int(base.good)),
        probe=dict(restore=probe.restore.tolist(),confirm=probe.confirm.tolist(),blocked=probe.blocked.tolist(),nav=probe.nav),
        planner_ages=planner.ages.tolist())
    result=dict(schema='strategy160.decision.v1',dataset_type=account['dataset_type'],signal_date=account['signal_date'],order_date=date,
        environment=environment,code_identity=calc.identity,market_sha256=panel_hash(panel),account_sha256=digest(account),
        input_state_sha256=state_input,initialization='CONTINUATION' if state_input else 'FRESH_CONTROLLER',
        calendar_mode=view['calendar_binding']['mode'],calendar_binding_sha256=digest(view['calendar_binding']),
        settlement_due_date=view['due'],
        nav_at_prior_marks=view['nav'],confirmed_buying_power=view['confirmed'],reserved_cash=reserved,
        unreserved_buying_power=max(0.,view['confirmed']-reserved),orders=orders,
        targets=[dict(code=c,weight=float(w),stock_state=['UNKNOWN','STRONG','WEAK','MIXED'][int(stock[n,i])]) for i,(c,w) in enumerate(zip(codes,weights))],
        risk=risk,planner=planner.diagnostics[-1] if planner.diagnostics else {},
        quality=quality.study_daily[-1] if quality.study_daily else {},
        no_order_reason=None if orders else 'NO_ORDER_AFTER_TARGET_GATES_FUNDING_AND_INTEGER_TICKETS',
        execution='ORDER_LIST_ONLY_NO_FILLS_NO_BROKER')
    # Convert numpy scalars; reject nonfinite output rather than emitting invalid JSON.
    clean=lambda v:json.loads(json.dumps(v,default=lambda x:x.item() if isinstance(x,np.generic) else (_ for _ in ()).throw(TypeError(type(x).__name__)),allow_nan=False))
    return clean(result),dict(payload=payload,sha256=digest(payload))
