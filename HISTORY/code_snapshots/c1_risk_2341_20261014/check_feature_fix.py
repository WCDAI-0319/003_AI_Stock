from pathlib import Path
import sys,json,hashlib
import numpy as np
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(OUT))
from data import load_panel
from risk_rules import causal_features
import risk_rules
from run_research import read,write
p=load_panel(ROOT/'cache/history_ca_aligned.npz')
with np.load(read(ROOT/'c1_corrected_20261013/INPUT_IDENTITY.json')['target_source'],allow_pickle=False) as z:w=z['targets']
code=Path(risk_rules.__file__).read_text(encoding='utf-8')
old=code.replace("adj=pd.DataFrame(panel['close']*np.cumprod(panel['actions'],axis=0)).ffill().to_numpy()", "adj=pd.DataFrame(panel['close']).ffill().to_numpy()*np.cumprod(panel['actions'],axis=0)")
scope={};exec(compile(old,'pre_fix_readonly','exec'),scope)
a=scope['causal_features'](p,w);b=causal_features(p,w)
delta={k:int(np.count_nonzero(~np.isclose(a[k],b[k],rtol=1e-13,atol=1e-13,equal_nan=True))) for k in b}
active=(w>0)&~np.isclose(a['stock_vol20'],b['stock_vol20'],rtol=1e-13,atol=1e-13,equal_nan=True)
result=dict(changed_elements=delta,changed_volatility_on_active_targets=int(active.sum()),
   active_volatility_exact_equal=np.array_equal(a['stock_vol20'][w>0],b['stock_vol20'][w>0],equal_nan=True),
   missing_action_quotes=int(((~np.isclose(p['actions'],1))&~np.isfinite(p['close'])).sum()),
   all_non_vol_features_exact=all(np.array_equal(a[k],b[k],equal_nan=True) for k in b if k!='stock_vol20'),
   forward_loaded=False)
write(OUT/'FEATURE_FIX_IMPACT.json',result);print(json.dumps(result))
np.savez_compressed(OUT/'historical_features.npz',**b)
write(OUT/'FEATURE_CACHE.json',dict(version='v2-adjusted-before-carry',source_sha256=read(ROOT/'c1_corrected_20261013/INPUT_IDENTITY.json')['historical_panel_sha256'],
      target_sha256=read(ROOT/'c1_corrected_20261013/INPUT_IDENTITY.json')['target_sha256'],array_hashes={k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in b.items()}))
