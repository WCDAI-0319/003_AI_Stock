"""Two predeclared execution sensitivities in an isolated frozen-engine namespace."""
import copy
import hashlib
import inspect
import importlib.util
from pathlib import Path
import textwrap
from types import SimpleNamespace
import numpy as np
import repository_runtime as rt
from continuation_engine_20261027 import runtime_binding, patched_source

MODES=('FULL_RECORDED_TAPE_ENVELOPE','UNSUPPORTED_ODDLOT_NO_FILL')
TERMINAL=('FILLED','PARTIAL','VOLUME_EXHAUSTED','UNSUPPORTED_ODDLOT')
AUCTION_TERMINAL=('FILLED','PARTIAL','VOLUME_EXHAUSTED')


def _amount(order,remaining,mode):
    requested=float(order['requested_quantity'])
    if mode=='UNSUPPORTED_ODDLOT_NO_FILL':
        return (0.,'UNSUPPORTED_ODDLOT') if order['venue'].startswith('ODD') else (requested,'FILLED')
    available=float(remaining[order['index']])
    if not np.isfinite(available) or available<0:raise ValueError('invalid recorded volume budget')
    lot=1000 if order['venue']=='BOARD' else 1
    filled=min(requested,float(np.floor((available+1e-9)/lot)*lot))
    return filled,('VOLUME_EXHAUSTED' if filled<=0 else 'PARTIAL' if filled<requested else 'FILLED')


def _success(order,quantity,status,remaining,mode):
    if mode=='FULL_RECORDED_TAPE_ENVELOPE':
        remaining[order['index']]-=quantity
        if remaining[order['index']] < -1e-8:raise AssertionError('recorded tape double spent')
    order.update(status=status,filled_quantity=float(quantity),
                 remainder_quantity=float(order['requested_quantity']-quantity))


def validate_partial_ticket(order,fill):
    q=float(fill['quantity']);requested=float(order['requested_quantity'])
    if not 0<q<=requested or requested!=order['quantity']:
        raise ValueError('fill cannot exceed or replace preopen requested quantity')
    if (not np.isclose(order['filled_quantity'],q,rtol=1e-12,atol=1e-8)
            or not np.isclose(order['remainder_quantity'],requested-q,rtol=1e-12,atol=1e-8)):
        raise ValueError('saved filled/remainder mismatch')
    if order['status']!=('FILLED' if q==requested else 'PARTIAL'):
        raise ValueError('partial terminal status mismatch')


def _nodes(controller,planner):
    if controller is None and planner is None:return []
    if controller is None or planner is None:raise ValueError('complete strategy decision chain required')
    if (controller.recipient_mode!='strong' or not planner.first_only or planner.original.modes!={'ranked_cash'}
            or planner.original.changes!=dict(kind='ticket_quota',sell_tickets=6)):
        raise ValueError('fixed160x decision policy required')
    probe=controller.original;base=probe.base
    return [(controller,['daily']),
            (probe,['current','good','nav','blocked','confirm','restore','bridge','_source_exposure']),
            (base,['current','good']), (planner,['study_daily']),
            (planner.original,['ages','diagnostics'])]


def decision_snapshot(controller,planner):
    return [{name:copy.deepcopy(getattr(obj,name)) for name in names if hasattr(obj,name)}
            for obj,names in _nodes(controller,planner)]


def restore_decisions(controller,planner,state):
    nodes=_nodes(controller,planner)
    if len(nodes)!=len(state):raise ValueError('complete decision state required')
    for (obj,names),saved in zip(nodes,state):
        if not set(saved)<=set(names) or not set(names)-{'_source_exposure'}<=set(saved):
            raise ValueError('missing or unexpected decision-state field')
        for name,value in saved.items():
            current=getattr(obj,name,None)
            if isinstance(current,list):current[:]=copy.deepcopy(value)
            else:setattr(obj,name,copy.deepcopy(value))


def build_engine(mode):
    if mode not in MODES:raise ValueError('only the two predeclared sensitivities')
    binding=runtime_binding()
    original=rt.simulate.__globals__['execute_batch']
    source=textwrap.dedent(inspect.getsource(original))
    initial=source
    buy='''                    qty[o['index']]+=quantity'''
    sell='''                    qty[o['index']]=max(0.,qty[o['index']]-quantity)'''
    allocate='''                    quantity,fill_status=_amount(o,remaining,MODE)
                    if quantity<=0:
                        o['status']=fill_status
                        continue
                    charge=quantity*price*fee
'''
    patches=[
        ("    points={};times={0.,AFTER_OPEN,ODD_START,1.,2.,3.,4.}",
         "    remaining=np.floor(np.maximum(volume,0.))\n    points={};times={0.,AFTER_OPEN,ODD_START,1.,2.,3.,4.}"),
        ("        o.setdefault('status','UNFILLED')",
         "        o.setdefault('status','UNFILLED')\n        o.update(requested_quantity=float(o['quantity']),filled_quantity=0.,remainder_quantity=float(o['quantity']))"),
        ("if key not in points or o['status']=='FILLED' or o['side']!='BUY':continue",
         "if key not in points or o['status'] in AUCTION_TERMINAL or o['side']!='BUY':continue"),
        ("if key not in points or o['status']=='FILLED':continue",
         "if key not in points or o['status'] in TERMINAL:continue"),
        (buy,allocate+buy),
        (sell,allocate+sell),
        ("                o['status']='FILLED';o['activation_time']=activation",
         "                _success(o,quantity,fill_status,remaining,MODE)\n                o['activation_time']=activation"),
        ("                record=dict(o,price=float(price),fee=float(charge),notional=quantity*price,",
         "                record=dict(o,quantity=float(quantity),qty=float(quantity),price=float(price),fee=float(charge),notional=quantity*price,")]
    for before,after in patches:
        if source.count(before)!=1:raise ValueError('frozen execution seam changed')
        source=source.replace(before,after)
    restored=source
    for before,after in reversed(patches):restored=restored.replace(after,before)
    if restored!=initial:raise ValueError('unexpected execution source modification')
    namespace=dict(rt.simulate.__globals__,MODE=mode,_amount=_amount,_success=_success,
                   TERMINAL=TERMINAL,AUCTION_TERMINAL=AUCTION_TERMINAL)
    exec(compile(source,'<uncapped-execution-'+mode+'>','exec'),namespace)
    simulate_source=textwrap.dedent(inspect.getsource(rt.simulate))
    exec(compile(simulate_source,'<uncapped-unchanged-simulate>','exec'),namespace)
    proof=dict(mode=mode,original_executor_sha256=hashlib.sha256(initial.encode()).hexdigest(),
               patched_executor_sha256=hashlib.sha256(source.encode()).hexdigest(),
               unchanged_simulate_source_sha256=hashlib.sha256(simulate_source.encode()).hexdigest(),
               reversible_exact_seams=len(patches),original_namespace_unmodified=True,**binding)
    return SimpleNamespace(execute_batch=namespace['execute_batch'],simulate=namespace['simulate'],
                           SettlementBook=namespace['SettlementBook'],namespace=namespace,binding=proof)


def continue_engine(engine,panel,targets,cfg,calendar,prefix,controller=None,planner=None):
    """Own scenario prefix only; callers carry its actual controller/planner state."""
    source,proof=patched_source()
    n=len(prefix['dates'])
    if prefix.get('execution_stress',{}).get('mode')!=engine.binding['mode']:
        raise ValueError('cannot borrow another execution identity boundary')
    if not 0<n<len(panel['dates']) or not np.array_equal(prefix['dates'],panel['dates'][:n]):
        raise ValueError('exact own-scenario historical prefix required')
    if len(calendar)<2 or str(panel['dates'][-1])>'2026-10-12':raise ValueError('fixed cutoff/calendar required')
    if list(prefix['stock_contribution'])!=list(map(str,panel['codes'])):raise ValueError('code axis mismatch')
    namespace=dict(engine.namespace,_copy=copy,_prefix=prefix,_start=n)
    exec(compile(source,'<uncapped-own-scenario-tail>','exec'),namespace)
    result=namespace['simulate'](panel,targets,.0035,cfg,calendar,path='OHLC',funding='preopen',
        integer=True,initial_capital=1e6,odd_lots=True,controller=controller,planner=planner,record_ledgers=True,allow_forward=True)
    result['execution_stress']=dict(engine.binding,history_rows_reused=n,tail_rows_simulated=len(panel['dates'])-n,
                                    continuation_seams=proof)
    return result


def verify_partial_ledger(case,panel,calendar,folder,mode):
    """Same saved-fill accounting; only requested/filled equality is generalized."""
    import pandas as pd
    path=Path(__file__).resolve().parent/'c1_risk_2341_20261014/verify_ledgers.py'
    if hashlib.sha256(path.read_bytes()).hexdigest()!='28b189ab2e29935e77c300afe4fea4f66feb389cf732022771096e3e41f2b08d':
        raise ValueError('original validator changed')
    spec=importlib.util.spec_from_file_location('uncapped_original_ledger_verifier',path)
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    source=textwrap.dedent(inspect.getsource(old.verify_case));original=source
    patches=[("assert o.status=='FILLED'","assert o.status in ['FILLED','PARTIAL']"),
             ("near(f['quantity'],o.quantity,'fixed whole ticket quantity')","validate_partial_ticket(o.to_dict(),f)")]
    for before,after in patches:
        if source.count(before)!=1:raise ValueError('validator seam changed')
        source=source.replace(before,after)
    restored=source
    for before,after in reversed(patches):restored=restored.replace(after,before)
    if restored!=original:raise ValueError('unintended validator change')
    ns=dict(old.__dict__,validate_partial_ticket=validate_partial_ticket)
    exec(compile(source,'<uncapped-independent-saved-ledger-verifier>','exec'),ns)
    result=ns['verify_case'](case,panel,calendar,folder)
    orders=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str},float_precision='round_trip')
    fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str},float_precision='round_trip')
    assert not fills.duplicated(['date','ticket_id']).any()
    assert ((orders.quantity==orders.requested_quantity)&
            np.isclose(orders.filled_quantity+orders.remainder_quantity,orders.requested_quantity)).all()
    assert len(fills)==orders.status.isin(['FILLED','PARTIAL']).sum()
    if mode=='FULL_RECORDED_TAPE_ENVELOPE':
        dm={str(d):i for i,d in enumerate(panel['dates'])};cm={str(c):i for i,c in enumerate(panel['codes'])}
        for (day,code),g in fills.groupby(['date','code']):
            assert g.quantity.sum()<=panel['volume'][dm[day],cm[code]]+1e-8
        board=fills[fills.venue=='BOARD'];assert (board.quantity%1000==0).all()
    elif mode=='UNSUPPORTED_ODDLOT_NO_FILL':assert (fills.venue=='BOARD').all()
    else:raise ValueError('unknown scenario')
    result.update(mode=mode,requested_filled_remainder_and_single_fill_verified=True,
                  partial_fills=int((orders.status=='PARTIAL').sum()),
                  scenario_volume_or_oddlot_invariant_passed=True)
    return result
