"""Read existing historical panel axes/cache; save derived states, zero accounts."""
from pathlib import Path
import argparse,hashlib,json,os,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.pycache_prefix=str(ROOT/'DATA/local/pycache')
from coverage_panel import observe,transitions
TASK='c1-state-coverage-20261019';D=ROOT/'RESULTS'/TASK;OUT=ROOT/'DATA/local/outputs'/TASK
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,x):Path(p).write_bytes((json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8'))
def sources():
    paths=[Path(__file__),Path(__file__).with_name('coverage_panel.py'),ROOT/'CODE/run_state_coverage.py',ROOT/'CODE/state_entry_exit_20261017/state_execution.py',ROOT/'CODE/c1_p2_annual_20261015/alpha.py']
    return {p.relative_to(ROOT).as_posix():sha(p) for p in paths}
def asset_root():
    x=os.environ.get('AI_STOCK_EXTERNAL_ROOT')
    return Path(x or read(ROOT/'DATA/local/paths.json')['external_root']).resolve()
def check():
    d=read(D/'DECLARATION.json');assert d['sources']==sources() and d['strategy_simulations']==d['new_wallets']==d['new_2026_observations']==0
    m=read(ROOT/'DATA/SOURCE_MANIFEST.json');assert sha(ROOT/'DATA/SOURCE_MANIFEST.json')==d['source_manifest_sha256']
    for key in ['historical_panel','historical_targets']:assert sha(asset_root()/m['assets'][key]['relative_path'])==d['input_identity'][key]==m['assets'][key]['sha256']
    c=ROOT/d['calendar']['path'];assert sha(c)==d['calendar']['sha256']==d['input_identity']['calendar']
    fp=ROOT/d['feature_cache']['identity_path'];info=read(fp);assert sha(fp)==d['feature_cache']['identity_sha256'] and info==d['feature_cache']['identity'] and sha(fp.parent/'features.npz')==info['sha256']
    assert info['fingerprint']==dict(inputs=d['input_identity'],alpha_sha=d['sources']['CODE/c1_p2_annual_20261015/alpha.py'])
    for x in d['reused_artifacts']:assert sha(ROOT/x['path'])==x['sha256']
    return d
def main():
    ap=argparse.ArgumentParser();ap.parse_args();d=check();OUT.mkdir(parents=True,exist_ok=True)
    identity=dict(task=TASK,declaration_sha256=sha(D/'DECLARATION.json'),sources=sources(),input_identity=d['input_identity'],feature_cache_sha256=d['feature_cache']['identity']['sha256'])
    key=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:24];folder=OUT/key
    if (folder/'receipt.json').exists():
        r=read(folder/'receipt.json');assert r['identity']==identity
        for n,h in r['files'].items():assert sha(folder/n)==h
        put(OUT/'DIAGNOSTIC_INDEX.json',r);print('REUSE exact diagnostic',key,flush=True);return
    if folder.exists() and any(folder.iterdir()):raise ValueError('preserve incomplete diagnostic; diagnose without overwrite')
    m=read(ROOT/'DATA/SOURCE_MANIFEST.json')
    with np.load(asset_root()/m['assets']['historical_panel']['relative_path'],allow_pickle=False) as z:dates=z['dates'].astype(str);codes=z['codes'].astype(str)
    assert len(dates)==d['panel_dates'] and len(codes)==d['panel_codes'] and sha_bytes(dates)==d['dates_array_sha256'] and sha_bytes(codes)==d['codes_array_sha256']
    with np.load(ROOT/d['feature_cache']['identity_path'].replace('IDENTITY.json','features.npz'),allow_pickle=False) as z:f={k:z[k] for k in ['index','ma20','ma60','r20','coverage20','coverage60']}
    calendar=read(ROOT/d['calendar']['path'])['dates'];a=observe(dates,dates,codes,f,calendar,d['offset']);b=transitions(dates,codes,a['stock_state'],calendar)
    folder.mkdir(parents=True);np.savez_compressed(folder/'classifications.npz',**a);np.savez_compressed(folder/'transitions.npz',**b)
    put(folder/'SCHEMA.json',dict(stock_states=['UNKNOWN','STRONG','WEAK','MIXED'],market_states=['UNKNOWN','UP','DOWN','MIXED'],stock_bits={'coverage20_stock':1,'coverage20_0050':2,'finite_index':4,'finite_ma20':8,'finite_relative20':16,'index_ge_ma20':32,'relative20_ge0':64},market_bits={'coverage60_0050':1,'finite_index':2,'finite_ma60':4,'finite_r20':8,'index_ge_ma60':16,'r20_ge0':32},pair_reasons=['INITIAL_NO_PREVIOUS','CALENDAR_GAP','UNKNOWN_BOTH','UNKNOWN_PREVIOUS','UNKNOWN_CURRENT','KNOWN_ADJACENT'],axes='all arrays date-major/code-minor; from/to share identical code column; every original panel code/day retained',predicates='derived boolean conditions only, no raw prices or target/account data published',offset=d['offset']))
    r=dict(id=key,identity=identity,folder=folder.relative_to(ROOT).as_posix(),observations=len(dates)*len(codes),panel_dates=len(dates),panel_codes=len(codes),strategy_simulations=0,account_replays=0,new_wallets=0,new_2026_observations=0,files={p.name:sha(p) for p in folder.iterdir() if p.is_file()})
    put(folder/'receipt.json',r);put(OUT/'DIAGNOSTIC_INDEX.json',r);print('DONE panel diagnostic',r['observations'],'observations; zero accounts/sim/replay/2026',flush=True)
def sha_bytes(a):return hashlib.sha256(np.asarray(a).tobytes()).hexdigest()
if __name__=='__main__':main()
