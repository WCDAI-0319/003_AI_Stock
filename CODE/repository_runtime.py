"""Portable paths/exports around unchanged frozen calculation code."""
from pathlib import Path
import hashlib,json,os,re,sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
CODE=ROOT/'CODE'
for folder in ['src','c1_independent_cash','c1_corrected_20261013','c1_risk_2341_20261014','c1_execution_activation_20261014']:
    sys.path.insert(0,str(CODE/folder))
from engine_activation import simulate
from execution_policy import Planner,LocalRisk
from engine_cash import performance
import run_c1 as ledger_storage
ledger_storage.OUT=ROOT/'DATA/local/outputs'

def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def write(path,value):
    path=Path(path).resolve()
    if not path.is_relative_to((ROOT/'DATA/local').resolve()):raise ValueError('new runtime outputs must remain under DATA/local')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+'\n',encoding='utf-8')

def verify_calculation_sources():
    entries=read(ROOT/'DATA/CODE_SOURCE_IDENTITY.json')['files']
    for x in entries:
        if sha(ROOT/x['destination'])!=x['sha256']:raise ValueError('frozen calculation changed: '+x['destination'])
    catalog=read(ROOT/'MODEL/c1_execution_activation_20261014/strategies.json')
    if sha(ROOT/'DATA/SOURCE_MANIFEST.json')!=catalog['source_input_manifest_sha256']:
        raise ValueError('original input registry changed; use a separate --input-manifest for new data')
    if sha(ROOT/'MODEL/c1_execution_activation_20261014/FREEZE.json')!=catalog['source_freeze_sha256']:raise ValueError('original freeze changed')
    frozen=read(ROOT/'MODEL/c1_execution_activation_20261014/FREEZE.json')
    for key,x in catalog['strategies'].items():
        group='risk_references' if key.endswith('_risk') else 'selected'
        old=next(y for y in frozen[group] if y['name']==x['id'])
        if x['settings']!=old['settings']:raise ValueError('strategy parameters changed: '+key)
    return catalog

def anchor_index(dates,requested_start):
    dates=np.asarray(dates).astype(str)
    if not len(dates) or np.any(dates[1:]<=dates[:-1]):raise ValueError('strictly increasing nonempty dates required')
    if requested_start is None:return 0
    index=int(np.searchsorted(dates,str(np.datetime64(requested_start,'D'))))
    if index>=len(dates):raise ValueError('requested start is after actual data cutoff')
    if index==0:raise ValueError('explicit start requires a previous quote anchor')
    return index-1

def output_path(base,name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',name):raise ValueError('use one simple output name')
    path=(Path(base)/name).resolve()
    if not path.is_relative_to(Path(base).resolve()):raise ValueError('output outside local root')
    if path.exists():raise FileExistsError('preserve existing wallet; use a new name')
    return path

def validate_targets(panel,w):
    if w.shape!=panel['close'].shape or np.any(~np.isfinite(w)) or np.any(w<0) or np.any(w.sum(axis=1)>1+1e-8):
        raise ValueError('finite long-only targets matching panel with total<=1 required')

def load_inputs(period,input_root=None,manifest_path=None,risk=False):
    manifest=read(manifest_path or ROOT/'DATA/SOURCE_MANIFEST.json')
    if input_root is None:
        input_root=os.environ.get('AI_STOCK_EXTERNAL_ROOT')
        local=ROOT/'DATA/local/paths.json'
        if not input_root and local.exists():input_root=read(local)['external_root']
    if not input_root:raise ValueError('set AI_STOCK_EXTERNAL_ROOT or --input-root; raw data are local-only')
    input_root=Path(os.path.expandvars(str(input_root))).expanduser().resolve();identities={}
    original_registry=read(ROOT/'DATA/SOURCE_MANIFEST.json')
    legacy_byte_bound=manifest==original_registry
    def load_asset(name):
        spec=manifest['assets'][name];path=(input_root/spec['relative_path']).resolve()
        if not path.is_relative_to(input_root):raise ValueError('asset path outside selected external input root')
        h=sha(path)
        if h!=spec['sha256']:raise ValueError('input SHA mismatch: '+name)
        identities[name]=h
        with np.load(path,allow_pickle=False) as z:data=dict(z)
        if 'targets' in data and spec.get('targets_values_sha256'):
            if hashlib.sha256(data['targets'].tobytes()).hexdigest()!=spec['targets_values_sha256']:raise ValueError('target values mismatch')
        return data
    def target_values(data,panel):
        if not legacy_byte_bound and not {'dates','codes'}.issubset(data):
            raise ValueError('new target caches require explicit dates/codes binding')
        if 'dates' in data and not np.array_equal(data['dates'],panel['dates']):raise ValueError('target dates mismatch')
        if 'codes' in data and not np.array_equal(data['codes'],panel['codes']):raise ValueError('target codes mismatch')
        return data['targets']
    if period=='historical':
        p=load_asset('historical_panel');w=target_values(load_asset('historical_targets'),p);offset=0
        f=load_asset('historical_features') if risk else None
        if str(p['dates'][-1])!=manifest['historical_cutoff'] or np.any(p['dates']>='2026-01-01'):raise ValueError('historical period must remain before2026')
    else:
        p=load_asset('combined_panel');w=target_values(load_asset('combined_targets'),p)
        validate_targets(p,w);offset=anchor_index(p['dates'],'2026-01-01')
        frozen=read(ROOT/'MODEL/c1_execution_activation_20261014/FREEZE.json')
        if hashlib.sha256(w[:offset+1].tobytes()).hexdigest()!=frozen['input_identity']['target_sha']:raise ValueError('historical target prefix changed')
        p={k:v if k=='codes' else v[offset:] for k,v in p.items()};w=w[offset:]
        f=load_asset('forward_features') if risk else None
        if str(p['dates'][-1])!=manifest['actual_forward_cutoff']:raise ValueError('declared cutoff mismatch')
    validate_targets(p,w);anchor_index(p['dates'],None)
    spec=manifest['calendars'][period]
    if 'external_relative_path' in spec:
        path=(input_root/spec['external_relative_path']).resolve();base=input_root
    else:path=(ROOT/spec['repository_path']).resolve();base=ROOT.resolve()
    if not path.is_relative_to(base):raise ValueError('calendar path outside declared root')
    if sha(path)!=spec['sha256']:raise ValueError('calendar SHA mismatch')
    identities['calendar']=spec['sha256'];cal=read(path)['dates']
    if f is not None and (len(f['market'])!=len(p['dates']) or f['stock_vol20'].shape!=w.shape):raise ValueError('causal feature dimensions mismatch')
    return p,w,f,cal,offset,identities,manifest

def trim_year(r):
    mask=r['dates']>='2026-01-01'
    out={k:v[mask] if isinstance(v,np.ndarray) and v.ndim==1 and len(v)==len(mask) else v for k,v in r.items()}
    if r['risk']:out['risk']=[x for x in r['risk'] if x['date']>='2026-01-01']
    out['metrics']=performance(out['dates'],out['nav'],1e6,initial_date=str(r['dates'][0]))
    return out

def reuse_result(s,period,manifest):
    # Only reuse under the original byte-bound input registry and frozen math.
    known=read(ROOT/'DATA/SOURCE_MANIFEST.json')
    catalog=read(ROOT/'MODEL/c1_execution_activation_20261014/strategies.json')
    if sha(ROOT/'DATA/SOURCE_MANIFEST.json')!=catalog['source_input_manifest_sha256']:raise ValueError('original input registry changed')
    if manifest!=known:return None
    key=hashlib.sha256(json.dumps(s,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()[:24]
    groups=['published','sensitivity'] if period=='historical' else ['forward']
    for group in groups:
        folder=ROOT/'RESULTS/c1_execution_activation_20261014/ledgers'/group/key
        if (folder/'COMPLETE.json').exists():
            c=read(folder/'COMPLETE.json')
            if c.get('settings')!=s:raise ValueError('existing result setting mismatch')
            for n,h in c['files'].items():
                if sha(folder/n)!=h:raise ValueError('existing result altered: '+n)
            return folder
    return None

def save_result(r,folder,fp,period):
    ledger_storage.save(r,folder,fp)
    pd.DataFrame(r['risk']).to_csv(folder/'risk_daily.csv',index=False)
    if period=='2026':write(folder/'metrics_2026.json',ledger_storage.metric(trim_year(r)))
    write(folder/'EXECUTION.json',fp)
    c=read(folder/'COMPLETE.json');c['files']={x.name:sha(x) for x in folder.iterdir() if x.is_file() and x.name!='COMPLETE.json'}
    write(folder/'COMPLETE.json',c)
