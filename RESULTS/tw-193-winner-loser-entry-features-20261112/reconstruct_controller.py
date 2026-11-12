"""Recover daily decision targets from saved prior NAV and exact archived controller, without resimulating ledger."""
import hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;LOCAL=R/'DATA/local/tw-193-winner-loser-entry-features-20261112';L=R/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13';D=R/'DATA/local/c1-data-integrity-repair-20261021'
sys.path[:0]=[str(R/'CODE/c1_p3_annual_20261015'),str(R/'CODE/c1_frcs_20261016'),str(R/'CODE/state_entry_exit_20261017')]
from alpha_p3 import Controller as P3
from rules import Controller as Probe
from state_execution import classify,market_allowed
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
 with np.load(p,allow_pickle=False) as z:return dict(z)
def main():
 receipt=json.loads((L/'receipt.json').read_bytes());dep=json.loads((R/'RESULTS/c1-data-integrity-repair-20261021/DEPENDENCY_IDENTITY.json').read_bytes())
 for n in ['CODE/c1_p3_annual_20261015/alpha_p3.py','CODE/c1_frcs_20261016/rules.py','CODE/state_entry_exit_20261017/state_execution.py']:
  if sha(R/n)!=receipt['fingerprint']['producer_sources'][n]:raise ValueError('controller source mismatch '+n)
 for n in ['controller_features.npz','long_targets.npz']:
  p=D/n
  if sha(p)!=dep['local_files'][p.relative_to(R).as_posix()]:raise ValueError('feature dependency mismatch '+n)
 h=receipt['fingerprint']['producer_sources']['CODE/strong_recycle_20261026.py'];source=R/('RESULTS/c1-target-research-20261026/PRODUCER_SOURCE/strong_recycle_20261026_'+h[:12]+'.py')
 if sha(source)!=h:raise ValueError('archived recycle mismatch')
 spec=importlib.util.spec_from_file_location('frozen_recycle_original',source);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 z=load(D/'controller_features.npz');drift=load(R/'DATA/local/c1-autonomous-roadmap-20261021/contexts/historical_core_membership_drift.npz');long=load(D/'long_targets.npz');codes=drift['codes'].astype(str);dates=drift['dates'].astype(str);raw=drift['targets'];f={k:v for k,v in z.items() if k not in ['dates','codes']};f.update({k:drift[k] for k in ['shadow','shadow_r20','shadow_r60','core_ma20']});f.update({k:long[k] for k in ['slow_r20','slow_r60']});e=list(codes).index('0050');mapping={'UNKNOWN':0,'STRONG':1,'WEAK':2,'MIXED':3};stock=np.zeros(raw.shape,dtype=np.uint8)
 for t in range(len(dates)):
  _,labels=classify(f,t-1,e);stock[t]=np.array([mapping[x] for x in labels],dtype=np.uint8)
 confirmed=np.array([market_allowed(f,t-1,e) for t in range(len(dates))],dtype=bool);recipe=receipt['fingerprint']['recipe'];cfg=receipt['fingerprint']['settings']['cfg'];base=P3(f,codes,recipe,long['targets'],long['ready']);controller=mod.StrongRecycleController(Probe(base,dict(kind='probe',destination='cash')),stock,confirmed,e)
 accounts=pd.read_csv(L/'daily_account.csv');risk=pd.read_csv(L/'risk_daily.csv')
 if not np.array_equal(accounts.date.astype(str),dates) or not np.array_equal(risk.date.astype(str),dates):raise ValueError('ledger dates mismatch')
 targets=np.zeros_like(raw);diagnostics=[];fields=['target_exposure','long_fraction','probe_source_exposure','strong_recycled_exposure'];maxdiff={x:0. for x in fields}
 for t in range(len(dates)):
  nav=float(accounts.nav.iloc[t-1]) if t else 1000000.;w,c,diag=controller.decide(t,raw[t-1] if t else np.zeros(len(codes)),nav,cfg.copy());targets[t]=w;diagnostics.append(diag)
  for name in fields:
   diff=abs(float(diag[name])-float(risk[name].iloc[t]));maxdiff[name]=max(maxdiff[name],diff)
 if max(maxdiff.values())>1e-9:raise ValueError('controller diagnostics do not match saved ledger '+str(maxdiff))
 np.savez_compressed(LOCAL/'controller_targets.npz',dates=dates,codes=codes,targets=targets,stock=stock,confirmed=confirmed)
 result={'status':'PASS','days':len(dates),'max_diagnostic_abs_diff':maxdiff,'baseline_nav':'saved prior session NAV only','data_end':dates[-1],'recycle_sha256':h,'output_sha256':sha(LOCAL/'controller_targets.npz'),'caveat':'four diagnostic scalar paths match; full vector not independently stored in original receipt'}
 (OUT/'controller_reconstruction.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
