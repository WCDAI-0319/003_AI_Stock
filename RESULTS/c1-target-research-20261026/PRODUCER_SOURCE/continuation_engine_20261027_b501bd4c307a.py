"""Initialization/loop-only adapter around the byte-bound frozen engine body."""
import copy,hashlib,inspect,textwrap
from pathlib import Path
import numpy as np
import repository_runtime as rt

ENGINE_SHA='f8183134af5a772c648a931deb85a4072ec5ecb02b69f290f6e63ac2efc84b71'


def patched_source():
    path=Path(__file__).resolve().parent/'c1_execution_activation_20261014/engine_activation.py'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=ENGINE_SHA:raise ValueError('Frozen engine changed')
    original=textwrap.dedent(inspect.getsource(rt.simulate));source=original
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
    return source,dict(frozen_engine_sha256=ENGINE_SHA,original_function_sha256=hashlib.sha256(original.encode()).hexdigest(),patched_function_sha256=hashlib.sha256(source.encode()).hexdigest(),changed_seams=['initial_account_state','immutable_result_prefix','global_loop_start'],all_other_source_statements_exact=True)


def continue_account(panel,targets,fee,cfg,calendar,prefix,controller=None,planner=None):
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
    source,proof=patched_source();namespace=dict(rt.simulate.__globals__,_prefix=prefix,_start=n,_copy=copy)
    exec(compile(source,'<frozen-engine-state-continuation>','exec'),namespace)
    result=namespace['simulate'](panel,targets,fee,cfg,calendar,path='OHLC',funding='preopen',integer=True,initial_capital=prefix['initial_nav'],odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=True)
    for key,value in prefix.items():
        if isinstance(value,np.ndarray):np.testing.assert_array_equal(value,result[key][:n])
    result['continuation_execution']=dict(proof,historical_rows_reused=n,historical_dates_simulated=0,new_dates_simulated=len(dates)-n,first_new_date=str(dates[n]),first_new_signal_date=str(dates[n-1]),original_initial_nav=prefix['initial_nav'],year_start_nav=float(prefix['nav'][-1]),diagnostic_limit='Unsaved historical Planner age/StrongRecycle diagnostic buffers are not decision state under guardedselectedpolicy; not certified as bitwise historical buffer snapshots')
    return result
