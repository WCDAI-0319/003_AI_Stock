"""Initialization/loop-only adapter around the byte-bound frozen engine body."""
import copy,hashlib,inspect,textwrap,types
from pathlib import Path
import numpy as np
import repository_runtime as rt

ENGINE_SHA='f8183134af5a772c648a931deb85a4072ec5ecb02b69f290f6e63ac2efc84b71'


def runtime_binding():
    import engine_activation as engine
    root=Path(__file__).resolve().parent
    path=root/'c1_execution_activation_20261014/engine_activation.py'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=ENGINE_SHA:raise ValueError('Frozen engine changed')
    if rt.simulate is not engine.simulate or rt.simulate.__globals__ is not engine.__dict__:raise ValueError('Runtime simulation binding changed')
    compiled=compile(path.read_text(encoding='utf8'),str(path),'exec',dont_inherit=True)
    def code(parent,name):return next(x for x in parent.co_consts if isinstance(x,types.CodeType) and x.co_name==name)
    def content(value):
        if isinstance(value,types.CodeType):
            fields=['co_argcount','co_posonlyargcount','co_kwonlyargcount','co_nlocals','co_stacksize','co_flags','co_code','co_consts','co_names','co_varnames','co_filename','co_name','co_qualname','co_firstlineno','co_linetable','co_freevars','co_cellvars','co_exceptiontable']
            return tuple(content(getattr(value,k)) for k in fields)
        if isinstance(value,tuple):return tuple(content(x) for x in value)
        return value
    def equal(actual,wanted):
        if content(actual)!=content(wanted):raise ValueError('Actual runtime code differs from byte-bound source')
    for name in ['simulate','map_tickets','execute_batch','round_price','_quote','_venue_active']:
        equal(engine.__dict__[name].__code__,code(compiled,name))
    reference=code(compiled,'SettlementBook')
    for name,value in engine.SettlementBook.__dict__.items():
        if isinstance(value,property):equal(value.fget.__code__,code(reference,name))
        elif isinstance(value,types.FunctionType):equal(value.__code__,code(reference,name))
    if engine.EPS!=1e-8 or engine.AFTER_OPEN!=1e-6 or engine.ODD_START!=3.*10./270.:raise ValueError('Runtime execution constants changed')
    for obj,relative,digest in [(engine.performance,'c1_independent_cash/engine_cash.py','cd67411d86b89c0ea3cb75858c21ef6c5aec773041476e1522c559f5f7f29a71'),(engine.frozen_planner.plan_orders,'c1_independent_cash/contingent_cash.py','085b677178c1b8fb1567f7d5303ff5233b90bb5f262a2297b9637432db95bbd6')]:
        p=root/relative
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Frozen runtime dependency changed')
        expected=compile(p.read_text(encoding='utf8'),str(p),'exec',dont_inherit=True)
        equal(obj.__code__,code(expected,obj.__name__))
    return dict(actual_runtime_code_matches_bound_source=True,critical_engine_globals_and_book_methods_checked=True,performance_and_orderplanner_code_checked=True)


def patched_source():
    path=Path(__file__).resolve().parent/'c1_execution_activation_20261014/engine_activation.py'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=ENGINE_SHA:raise ValueError('Frozen engine changed')
    binding=runtime_binding();original=textwrap.dedent(inspect.getsource(rt.simulate));source=original
    initial="    book=SettlementBook(initial_capital,calendar);qty=np.zeros(columns);marks=np.full(columns,np.nan)\n    last_seen=np.full(columns,'',dtype='<U10');contribution=np.zeros(columns)"
    replacement="""    book=SettlementBook(initial_capital,calendar)
    book.bank_cash=float(_prefix['state']['bank_cash']);book.pending=_copy.deepcopy(_prefix['state']['pending'])
    book.now=str(dates[_start-1])
    qty=np.asarray(_prefix['state']['qty']).copy();marks=np.asarray(_prefix['state']['marks']).copy()
    last_seen=np.asarray(_prefix['state']['last_seen']).copy()
    contribution=np.asarray([_prefix['stock_contribution'][str(c)] for c in codes],float).copy()"""
    allocation="    result.update({k:np.zeros(rows) for k in series})"
    copied=allocation+"\n    for key in series:result[key][:_start]=np.asarray(_prefix[key])\n    for key in ['orders','fills','holdings','settlements','risk']:result[key]=_copy.deepcopy(_prefix[key])"
    loop='    for t,day in enumerate(dates):'
    continued='    for t in range(_start,rows):\n        day=dates[t]'
    patches=[(initial,replacement),(allocation,copied),(loop,continued)]
    for before,after in patches:
        if source.count(before)!=1:raise ValueError('Frozen continuation seam changed')
        source=source.replace(before,after)
    restored=source
    for before,after in reversed(patches):restored=restored.replace(after,before)
    if restored!=original:raise ValueError('Unexpected simulation statement change')
    return source,dict(frozen_engine_sha256=ENGINE_SHA,original_function_sha256=hashlib.sha256(original.encode()).hexdigest(),patched_function_sha256=hashlib.sha256(source.encode()).hexdigest(),changed_seams=['initial_account_state','immutable_result_prefix','global_loop_start'],all_other_source_statements_exact=True,**binding)


def selected_state_guard(controller,planner,certificate,prefix_rows):
    recipe=dict(kind='dynamic',source='core_market',threshold=-.05,high=.75,low=0.,market_gate=True,long=dict(power=1.25))
    if certificate['prefix_rows']!=prefix_rows or controller is None or planner is None:raise ValueError('Bound selected decision-state certificate required')
    probe=controller.original;base=probe.base;original=planner.original
    if probe.p!=dict(kind='probe',destination='cash') or base.r!=recipe:raise ValueError('Selected probe/P3 branch required')
    if controller.recipient_mode!='strong' or not planner.first_only:raise ValueError('Selected recycle/quality branch required')
    if original.modes!={'ranked_cash'} or original.changes!=dict(kind='ticket_quota',sell_tickets=6):raise ValueError('Inert age exemption requires exact ranked_cash/ticket_quota')
    if base.current!=certificate['p3']['current'] or base.good!=certificate['p3']['good']:raise ValueError('P3 endpoint injection mismatch')
    for key in ['restore','confirm','blocked']:
        if not np.array_equal(getattr(probe,key),certificate[key]):raise ValueError('Probe endpoint injection mismatch')


def continue_account(panel,targets,fee,cfg,calendar,prefix,controller=None,planner=None,state_certificate=None):
    dates=np.asarray(panel['dates']).astype(str);old=np.asarray(prefix['dates']).astype(str);codes=np.asarray(panel['codes']).astype(str);n=len(old)
    if fee!=.0035 or int(cfg['max_orders'])!=15:raise ValueError('Fixed35bps/15tickets only')
    if not 0<n<len(dates) or np.any(dates[1:]<=dates[:-1]) or not np.array_equal(old,dates[:n]):raise ValueError('Exact increasing date prefix required')
    if dates[-1]>'2026-10-12':raise ValueError('Existing exposed cutoff only')
    if list(prefix['stock_contribution'])!=list(codes):raise ValueError('Original code axis required')
    if np.asarray(targets).shape!=panel['close'].shape:raise ValueError('Full original target axes required')
    state=prefix['state'];columns=len(codes)
    if any(np.asarray(state[k]).shape!=(columns,) for k in ['qty','marks','last_seen']):raise ValueError('Complete endpoint vector state required')
    if np.any(np.asarray(state['qty'])<0) or not np.isfinite(state['qty']).all():raise ValueError('Invalid endpoint quantities')
    for due,value in state['pending'].items():
        if due<=old[-1] or due not in calendar or set(value)!=set(['receivable','payable']) or any(not np.isfinite(v) or v<0 for v in value.values()):raise ValueError('Original gross pending obligations required')
    economic=float(state['bank_cash']+sum(v['receivable']-v['payable'] for v in state['pending'].values()))
    if not np.isclose(economic,state['economic_cash'],rtol=0,atol=1e-6):raise ValueError('Endpoint bank/obligation cash mismatch')
    nav=float(economic+np.sum(state['qty']*np.where(np.isfinite(state['marks']),state['marks'],0.)))
    if not np.isclose(nav,prefix['nav'][-1],rtol=1e-12,atol=1e-6):raise ValueError('Endpoint NAV mismatch')
    convention=prefix['conventions']
    if any(convention[k]!=v for k,v in dict(path='OHLC',funding='preopen',integer_tickets=True,odd_lots=True,outer_ticket_cap=15,record_ledgers=True).items()):raise ValueError('Exact original execution conventions required')
    if any(o['fee_rate']!=fee for o in prefix['orders']):raise ValueError('Historical cost mismatch')
    if state_certificate is not None:selected_state_guard(controller,planner,state_certificate,n)
    source,proof=patched_source();namespace=dict(rt.simulate.__globals__,_prefix=prefix,_start=n,_copy=copy)
    exec(compile(source,'<frozen-engine-state-continuation>','exec'),namespace)
    result=namespace['simulate'](panel,targets,fee,cfg,calendar,path='OHLC',funding='preopen',integer=True,initial_capital=prefix['initial_nav'],odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=True)
    for key,value in prefix.items():
        if isinstance(value,np.ndarray):np.testing.assert_array_equal(value,result[key][:n])
    limit=('Exact selected policy/endpoint injection guarded; unsaved age/dailybuffers are economically inert, not certified bitwise historicaldiagnostic snapshots' if state_certificate is not None else 'No selected-policy inert-state exemption claimed; generic caller owns controller/Planner state completeness')
    result['continuation_execution']=dict(proof,historical_rows_reused=n,historical_dates_simulated=0,new_dates_simulated=len(dates)-n,first_new_date=str(dates[n]),first_new_signal_date=str(dates[n-1]),original_initial_nav=prefix['initial_nav'],year_start_nav=float(prefix['nav'][-1]),selected_policy_state_guarded=state_certificate is not None,diagnostic_limit=limit)
    return result
