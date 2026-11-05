"""Load unchanged calculation definitions without legacy runner side effects."""
import ast
import hashlib
import inspect
import json
import sys
import textwrap
import types
from bisect import bisect_right
from datetime import date
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING
from pathlib import Path
from types import MethodType, SimpleNamespace

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def source_path(name):
    bundled=ROOT/'strategy160/vendor'/name
    if bundled.is_file():return bundled
    manifest=json.loads((ROOT/'strategy160/vendor_manifest.json').read_text())
    return ROOT.parents[1]/manifest[name]['source_path']


def source_identity():
    manifest=json.loads((ROOT/'strategy160/vendor_manifest.json').read_text())
    for name,entry in manifest.items():
        data=source_path(name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=entry['sha256']:
            raise ValueError('source hash mismatch: '+name)
    paths=[ROOT/'settings.json',ROOT/'strategy160/vendor_manifest.json',
           ROOT/'strategy160/loader.py',ROOT/'strategy160/runtime.py',ROOT/'run_strategy.py']
    return hashlib.sha256(b''.join(p.name.encode()+b'\0'+p.read_bytes() for p in paths)).hexdigest()


def definition(name,filename,names,**bindings):
    path=source_path(filename)
    tree=ast.parse(path.read_text(),filename=str(path));selected=[]
    for node in tree.body:
        key=node.name if isinstance(node,(ast.ClassDef,ast.FunctionDef)) else None
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            key=node.targets[0].id
        if key in names:selected.append(node)
    found={n.name if isinstance(n,(ast.ClassDef,ast.FunctionDef)) else n.targets[0].id for n in selected}
    if found!=set(names):raise ValueError('source definition mismatch: '+filename)
    module=types.ModuleType('_strategy160_'+name);module.__file__=str(path)
    module.__dict__.update(np=np,pd=pd,inspect=inspect,textwrap=textwrap,MethodType=MethodType,
        Decimal=Decimal,ROUND_FLOOR=ROUND_FLOOR,ROUND_CEILING=ROUND_CEILING,
        bisect_right=bisect_right,date=date,EPS=1e-8)
    module.__dict__.update(bindings);sys.modules[module.__name__]=module
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(path),'exec'),module.__dict__)
    return module


def calculations():
    identity=source_identity()
    baseline=definition('baseline','signals.py',['features'])
    s1=definition('s1','signals70.py',['features','refresh_mask'],baseline_features=baseline.features)
    s2=definition('s2','signals70_stage2.py',['features','MIXTURES'],signals70=s1)
    s4=definition('s4','signals70_stage4.py',['features'],prior=s2)
    signal=definition('signal','signals_cash.py',['SIGNAL_FIELDS','config','features','targets'],legacy=s4,MIXTURES=s2.MIXTURES)
    alpha=definition('alpha','alpha.py',['build_features'])
    p3=definition('p3','alpha_p3.py',['DEFAULT','long_targets','shadow_returns','Controller'])
    anchor=definition('anchor','rotation_economics_20261022.py',['anchor_targets','core_shadow'])
    allocation=definition('allocation','core_shrinkage_20261026.py',['symmetric_shrink','confirmed_allocation'])
    state=definition('state','state_execution.py',['market_state','market_allowed','classify'])
    probe=definition('probe','rules.py',['Controller'])
    recycle=definition('recycle','strong_recycle_20261026.py',['recycle','StrongRecycleController'])
    ec=definition('cash','engine_cash.py',['_values','plan_orders'])
    prior=definition('execution','execution_cash.py',['cap_value','plan_orders'],engine_cash=ec,_BASE=ec.plan_orders)
    ce=definition('contingent','engine_contingent.py',['_values'])
    validation=definition('validation','contingent_cash.py',['plan_orders'],engine=ce,prior=prior)
    kernel=definition('kernel','engine_activation.py',['SettlementBook','tick','round_price','map_tickets'])
    planner=definition('planner','integration_planner.py',['IntegrationPlanner'],frozen_planner=validation,
        map_tickets=kernel.map_tickets,round_price=kernel.round_price,EPS=1e-10)
    quality=definition('quality','select_quality_planner_20261023_a02c7858f97c.py',['qualify_errors','QualityPlanner'])
    return SimpleNamespace(identity=identity,signal=signal,alpha=alpha,p3=p3,anchor=anchor,
        allocation=allocation,state=state,probe=probe,recycle=recycle,kernel=kernel,planner=planner,quality=quality)
