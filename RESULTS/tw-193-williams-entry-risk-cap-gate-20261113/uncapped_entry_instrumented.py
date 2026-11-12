"""Uncapped 193 study helpers; only 2017-2025, synthetic model not real fills."""
from pathlib import Path
import sys,inspect
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'CODE'))
import repository_runtime
from engine_activation import map_tickets

def unlimited_tickets(intents,day):
    # At most two tickets (board and odd) arise per intent; this is an exact
    # structural bound, not an economic limit on daily tickets.
    src=inspect.getsource(map_tickets).replace("if not isinstance(cap,int) or not 0<=cap<=30:","if not isinstance(cap,int) or cap<0:")
    env=dict(map_tickets.__globals__);exec(compile(src,'<study_unlimited_tickets>','exec'),env)
    return env['map_tickets'](intents,day,2*len(intents))

def unique_daily_codes(records):
    days={}
    for row in records:days.setdefault(str(row['date']),set()).add(str(row['code']))
    return {day:len(codes) for day,codes in days.items()}
import types,textwrap

def map_unlimited(intents,day,cap,integer=True,odd_lots=True):
    src=inspect.getsource(map_tickets).replace("if not isinstance(cap,int) or not 0<=cap<=30:","if not isinstance(cap,int) or cap<0:")
    env=dict(map_tickets.__globals__);exec(compile(src,'<study_unlimited_tickets>','exec'),env)
    return env['map_tickets'](intents,day,cap,integer,odd_lots)

def unlock_quality_planner(planner):
    # Validation call has a 30-intent interface limit; its output is discarded.
    # Keep validation on its supported bound, remove the economic truncation in
    # the actual planner and its ticket splitting separately.
    original=planner.original
    source=textwrap.dedent(inspect.getsource(type(original).plan))
    source=source.replace("validation=dict(cfg,max_orders=budget,", "validation=dict(cfg,max_orders=min(budget,30),")
    source=source.replace("frozen_planner.plan_orders(qty,marks,cash,weights,fee,validation,budget)","frozen_planner.plan_orders(qty,marks,cash,weights,fee,validation,min(budget,30))")
    needle="errors=weights*nav-values;error=cfg.get('execution_min_error',.01)"
    assert source.count(needle)==1
    source=source.replace(needle,needle+'\n    errors=self._quality_owner.apply(errors,qty,day)')
    needle2="    # Funding is reserved BEFORE observing quotes or any same-day sell fill."
    assert source.count(needle2)==1
    source=source.replace(needle2, "    intents=self._entry_owner.apply(intents,qty,marks,nav,day)\n"+needle2)
    needle3="            parts=map_tickets([candidate],day,cap-len(tickets))"
    assert source.count(needle3)==1
    source=source.replace(needle3, "            candidate=self._entry_owner.apply_parking(candidate,primary,qty,marks,nav,day)\n"+needle3)
    needle4="    valid=np.isfinite(marks)&(marks>0)&(np.abs(errors)>EPS)"
    assert source.count(needle4)==1
    source=source.replace(needle4,"    self._entry_owner.observe_gate(errors,be,qty,marks,nav,confirmed,day)\n"+needle4)
    needle5="    if 'backfill' in self.modes:"
    assert source.count(needle5)==1
    source=source.replace(needle5,"    self._entry_owner.observe_funding(desired,intents,day)\n"+needle5)
    env=dict(type(original).plan.__globals__,map_tickets=map_unlimited)
    exec(compile(source,'<uncapped_quality_planner>','exec'),env)
    original.plan=types.MethodType(env['plan'],original)
    return planner

def limit_new_positions(orders,qty,limit):
    occupied={i for i,q in enumerate(qty) if q>1e-8};out=[]
    for order in orders:
        i=order['index']
        if order['side']=='BUY' and i not in occupied:
            if len(occupied)>=limit:continue
            occupied.add(i)
        out.append(order)
    return out

class SlotPlanner:
    def __init__(self,base,limit):
        self.base=base;self.limit=limit;self.policy=base.policy;self.blocked=[]
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        orders=self.base.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        allowed=limit_new_positions(orders,qty,self.limit)
        keep={id(o) for o in allowed}
        self.blocked.extend(dict(date=str(day),code=str(o['code']),side=o['side'],quantity=o['quantity'],reason='HOLDINGS_SLOT_PREOPEN') for o in orders if id(o) not in keep)
        return allowed

class TracePlanner:
    def __init__(self,base,codes):
        self.base=base;self.codes=codes;self.policy=base.policy;self.snapshots=[]
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        import numpy as np
        active=np.flatnonzero((np.asarray(qty)>1e-8)|(np.asarray(weights)>1e-12))
        self.snapshots.extend(dict(date=str(day),code=str(self.codes[i]),prior_units=float(qty[i]),prior_mark=float(marks[i]),target_weight=float(weights[i])) for i in active)
        return self.base.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)

def run(case,slots=None):
    import importlib.util
    p=R/'RESULTS/tw-193-executable-capacity-realistic-fills-20261112/replay_capacity.py'
    spec=importlib.util.spec_from_file_location('study_capacity_uncapped',p);mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    cost=mod.cost;src=inspect.getsource(cost.run)
    src=src.replace("def run(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):","def inner(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):",1)
    marker="\n if cost_type=='flat35_buffer':"
    insert="""
 cfg=dict(cfg,max_orders=2*len(codes)+2,action_budget=len(codes)+1)
 planner=unlock_quality_planner(planner)
 if slots is not None:planner=SlotPlanner(planner,slots)
 if case!='plain':planner=CapPlanner(planner,panel,SCENARIOS[case])
 planner=TracePlanner(planner,codes)
"""
    assert src.count(marker)==1;src=src.replace(marker,'\n'+insert+marker,1)
    needle=" tick=time.monotonic();result=simulate(panel,weights,fee,cfg,cal,path=path,funding='preopen'"
    assert src.count(needle)==1
    src=src.replace(needle," simulate.__globals__['map_tickets']=map_unlimited\n if case!='plain':simulate.__globals__['execute_batch']=patched_execution(simulate,SCENARIOS[case])\n"+needle,1)
    src=src.replace("result['order_count'].max()<=15","result['order_count'].max()<=2*len(codes)+2")
    old="key=f'{mode}_{path}_{rounding}'+(f'_cap{int(capacity*100)}' if capacity is not None else '')+('_flat35buffer' if cost_type=='flat35_buffer' else '')"
    assert src.count(old)==1;src=src.replace(old,"key='uncapped_'+case+('_slots'+str(slots) if slots is not None else '')+'_v2'",1)
    src=src.replace("'funding':'preopen'","'funding':'preopen','ticket_cap':'none_structural_2_per_symbol','case':case,'holdings_limit':slots")
    needle="tr.rt.save_result(result,folder,fingerprint,'historical');metric="
    after="""tr.rt.save_result(result,folder,fingerprint,'historical');
 pd.DataFrame(planner.snapshots).to_csv(folder/'preopen_state.csv.gz',index=False,compression={'method':'gzip','mtime':0})
 cp=planner.base if case!='plain' else None
 if cp is not None:pd.DataFrame(cp.rows).to_csv(folder/'preopen_capacity.csv.gz',index=False,compression={'method':'gzip','mtime':0})
 if slots is not None:
  sp=cp.base if cp is not None else planner.base
  pd.DataFrame(sp.blocked,columns=['date','code','side','quantity','reason']).to_csv(folder/'blocked_slots.csv.gz',index=False,compression={'method':'gzip','mtime':0})
 metric="""
    assert src.count(needle)==1;src=src.replace(needle,after)
    out=R/'RESULTS/tw-193-uncapped-actions-holdings-policy-20261112';local=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112';local.mkdir(parents=True,exist_ok=True)
    env=dict(cost.__dict__,O=out,L=local,case=case,slots=slots,TracePlanner=TracePlanner,SlotPlanner=SlotPlanner,unlock_quality_planner=unlock_quality_planner,map_unlimited=map_unlimited,CapPlanner=mod.CapPlanner,SCENARIOS=mod.SCENARIOS,patched_execution=mod.patched_execution)
    exec(compile(src,'<uncapped_study_account>','exec'),env);env['inner']('base')

if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('case',choices=['plain','L','M','H']);parser.add_argument('--slots',type=int,choices=[15,30,45,60]);args=parser.parse_args();run(args.case,args.slots)
