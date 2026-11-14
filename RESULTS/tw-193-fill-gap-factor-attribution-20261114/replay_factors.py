"""Eight predeclared execution-assumption combinations; historical research only."""
from pathlib import Path
import types,sys
R=Path(__file__).resolve().parents[2]
S=Path(__file__).resolve().parent
p=R/'RESULTS/tw-193-uncapped-actions-holdings-policy-20261112/uncapped.py'
s=p.read_text(encoding='utf-8')
a=s.index('def limit_new_positions(');b=s.index('\nclass SlotPlanner:',a)
s=s[:a]+'''def limit_new_positions(orders,qty,limit):
    return subshare_filter(orders,qty,limit)
'''+s[b:]
s=s.replace('RESULTS/tw-193-uncapped-actions-holdings-policy-20261112','RESULTS/tw-193-fill-gap-factor-attribution-20261114').replace('DATA/local/tw-193-uncapped-actions-holdings-policy-20261112','DATA/local/tw-193-fill-gap-factor-attribution-20261114')
s=s.replace("if case!='plain':planner=CapPlanner(planner,panel,SCENARIOS[case])", "if CAP:planner=CapPlanner(planner,panel,SCENARIOS[case])")
s=s.replace("if case!='plain':simulate.__globals__['execute_batch']=patched_execution(simulate,SCENARIOS[case])", "simulate.__globals__['execute_batch']=patched_execution(simulate,SCENARIOS[case])")
s=s.replace("cp=planner.base if case!='plain' else None", "cp=planner.base if CAP else None")
s=s.replace("key='uncapped_'+case", "key='factor_'+case")
s=s.replace("env=dict(cost.__dict__,O=out", "env=dict(cost.__dict__,CAP=CAP,O=out")
import importlib.util
sp=importlib.util.spec_from_file_location('subshare_fixed',R/'RESULTS/tw-193-ignore-subshare-position-cap-20261112/subshare.py');sm=importlib.util.module_from_spec(sp);sys.modules[sp.name]=sm;sp.loader.exec_module(sm)
case=sys.argv[1];assert len(case)==3 and set(case)<={'0','1'} and case != '111'
odd_no,cap,slip=map(int,case)
m=types.ModuleType('factor_replay');m.__file__=str(S/'replay.py');m.subshare_filter=sm.filter_orders;m.CAP=bool(cap);sys.modules[m.__name__]=m;exec(compile(s,str(p),'exec'),m.__dict__)
# A very large ex-post allowance is used solely when capacity is disabled; all
# order sizes remain bounded by the original planner and no clipping may occur.
# The same patched engine otherwise supplies odd-lot and price factors.
orig=m.run.__globals__['run']
# SCENARIOS is created inside run from the capacity module; add case via a
# wrapper around module loader so no existing scenario is overwritten.
oldspec=m.importlib.util.spec_from_file_location if hasattr(m,'importlib') else None
# Adapt run source to install its scenario immediately after module loading.
import inspect
source=s[s.index('def run(case,slots=None):'):s.index("\nif __name__=='__main__':")].replace('def run(case,slots=None):','def custom_run(case,slots=None):',1)
needle='    cost=mod.cost;src=inspect.getsource(cost.run)'
assert source.count(needle)==1
source=source.replace(needle,"    mod.SCENARIOS[case]=dict(send=.05,fill=.05 if CAP else 1e9,odd=not ODD_NO,slip=.001 if SLIP else 0.)\n"+needle)
m.__dict__.update(ODD_NO=odd_no,SLIP=slip)
exec(compile(source,str(S/'factor_generated.py'),'exec'),m.__dict__)
m.custom_run(case,15)
