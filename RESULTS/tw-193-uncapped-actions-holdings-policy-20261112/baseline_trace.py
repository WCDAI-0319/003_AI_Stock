"""Trace the exact listed-cost 15-ticket baseline without altering its rule."""
from pathlib import Path
import inspect,importlib.util,sys
import uncapped
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112'
p=R/'RESULTS/tw-193-validation-and-trade-quality-20261112/replay_cost.py';spec=importlib.util.spec_from_file_location('baseline_cost_trace',p);cost=importlib.util.module_from_spec(spec);sys.modules[spec.name]=cost;spec.loader.exec_module(cost)
src=inspect.getsource(cost.run).replace("def run(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):","def inner(mode,rounding='fractional',path='OHLC',capacity=None,cost_type='listed'):",1)
marker="\n if cost_type=='flat35_buffer':";assert src.count(marker)==1;src=src.replace(marker,"\n planner=TracePlanner(planner,codes)\n"+marker,1)
old="key=f'{mode}_{path}_{rounding}'+(f'_cap{int(capacity*100)}' if capacity is not None else '')+('_flat35buffer' if cost_type=='flat35_buffer' else '')";assert src.count(old)==1;src=src.replace(old,"key='baseline15_trace'",1)
needle="tr.rt.save_result(result,folder,fingerprint,'historical');metric=";assert src.count(needle)==1;src=src.replace(needle,"tr.rt.save_result(result,folder,fingerprint,'historical');pd.DataFrame(planner.snapshots).to_csv(folder/'preopen_state.csv.gz',index=False,compression={'method':'gzip','mtime':0});metric=",1)
env=dict(cost.__dict__,O=O,L=L,TracePlanner=uncapped.TracePlanner);exec(compile(src,'<baseline15_trace>','exec'),env);env['inner']('base')
