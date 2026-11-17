from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
from case_utils import basename
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
plan=json.loads((O/'INTERACTION_TRAINING_PLAN.json').read_text(encoding='utf-8'));cases=[]
for base in plan['base_cases']:
 cases.append(dict(base));row=dict(base);row.update(label=base['label']+'_SIMPLE',extras=['--score-kind','simple']);cases.append(row)
for row in plan['cases']:
 row=dict(row);row['parent']=basename(row)+'_train_v2';cases.append(row)
assert len(cases)>=4
source={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in O.glob('*.py')}
score=np.load(L/'causal_multi_score.npy',mmap_mode='r');simple=np.load(L/'fallback_score.npy',mmap_mode='r');dates=np.load(L/'dates.npy');decision=np.r_[dates[1:],np.array(['2026-01-01'],dtype=dates.dtype)];mask=decision<='2021-12-31';np.testing.assert_array_equal(score[mask],simple[mask])
for row in cases:
 meta=json.loads((O/(row['parent']+'.json')).read_text(encoding='utf-8'));fp=meta['fingerprint'];assert fp['runner_sha256']==source['run_selection.py'];assert fp['policy_sha256']==source['policy.py'];assert fp['model_inputs']['selection_core.py']==source['selection_core.py']
 for name,digest in fp['model_inputs'].items():
  if name.endswith('.npy'):assert hashlib.sha256((L/name).read_bytes()).hexdigest()==digest
 row['training_result_sha256']=hashlib.sha256((L/row['parent']/'result.pkl').read_bytes()).hexdigest()
record=dict(training_cutoff='2021-12-31',diagnostic='2022-2023',sensitivity='2024-2025',no_outer_seen=False,corrected_outer_seen_before_freeze=False,v1_outer_previously_seen=True,selection='fixed training win-led R/S; required overlays retained regardless of training sign; no re-selection after outer',profiles=['000','001','011'],cases=cases,source_hashes=source,training_reuse='exact source/model hashes checked; SIMPLE prefix proved identical before 2022; full000 prefix independently compared to saved training NAV and fees')
(O/'FROZEN_OUTER_REGISTRY.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n');print('FROZEN',len(cases),'x3; exact corrected training reused')
