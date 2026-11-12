"""Position-slot control; subshare NAV retained, no sell credit."""
import math

def occupied_codes(qty):
 return {i for i,q in enumerate(qty) if q>=1.0}

def filter_orders(orders,qty,limit):
 occupied=occupied_codes(qty);projected={};out=[]
 for o in orders:
  i=int(o['index'])
  if o['side']=='BUY' and i not in occupied:
   new=projected.get(i,float(qty[i]))+math.floor(float(o['quantity'])+1e-9)
   if new>=1.0:
    if len(occupied)>=limit:continue
    occupied.add(i)
   projected[i]=new
  out.append(o)
 return out

def run(case,limit):
 from pathlib import Path
 import types,sys
 root=Path(__file__).resolve().parents[2];prev=root/'RESULTS/tw-193-uncapped-actions-holdings-policy-20261112/uncapped.py'
 src=prev.read_text(encoding='utf-8');start=src.index('def limit_new_positions(');end=src.index('\nclass SlotPlanner:',start)
 src=src[:start]+'''def limit_new_positions(orders,qty,limit):
    return subshare_filter(orders,qty,limit)
'''+src[end:]
 assert 'RESULTS/tw-193-uncapped-actions-holdings-policy-20261112' in src and 'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112' in src
 src=src.replace('RESULTS/tw-193-uncapped-actions-holdings-policy-20261112','RESULTS/tw-193-ignore-subshare-position-cap-20261112').replace('DATA/local/tw-193-uncapped-actions-holdings-policy-20261112','DATA/local/tw-193-ignore-subshare-position-cap-20261112')
 assert "key='uncapped_'+case" in src
 src=src.replace("key='uncapped_'+case", "key='subshare_'+case")
 module=types.ModuleType('subshare_replay');module.__file__=str(Path(__file__).resolve());module.subshare_filter=filter_orders;sys.modules[module.__name__]=module;exec(compile(src,str(prev),'exec'),module.__dict__);module.run(case,limit)

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('case',choices=['plain','M']);p.add_argument('limit',type=int,choices=[8,12,15,20]);a=p.parse_args();run(a.case,a.limit)
