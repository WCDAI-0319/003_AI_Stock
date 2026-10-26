"""Incremental one-share resource test; reuse saved historical eligibility."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(R/'CODE'))
import target_research_20261026 as t
from engine_activation import round_price

def main():
    out=t.D/'BATCH_003_CASH_EXTENSION.json'
    if out.exists():
        print('REUSE',t.read(out)['conclusion']);return
    assert (t.D/'BATCH_003_CASH_EXTENSION_DECLARATION.json').exists()
    def forbidden(*a,**kw):raise RuntimeError('No Controller/Planner/account replay')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden;t.TargetController.decide=forbidden
    folder=t.D/'ledgers/ff2d1986795f1180c0eb3374'
    receipt=t.read(folder/'receipt.json')
    with np.load(t.L/'diagnosis/historical_resource_evidence.npz',allow_pickle=False) as z:c=dict(z)
    panel,*_=t.Experiment().data('historical')
    assert np.array_equal(panel['dates'].astype(str),c['dates']) and np.array_equal(panel['codes'].astype(str),c['codes'])
    day=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
    residual=day.confirmed_buying_power_preopen.to_numpy()-day.primary_buy_reservation.to_numpy()
    old=t.read(t.D/'BATCH_003_RESOURCE_DIAGNOSIS.json')
    cfg=receipt['fingerprint']['settings']['cfg'];carried=np.full(len(c['codes']),np.nan)
    cash_excluded=np.zeros(c['eligible'].shape,bool)
    for j in range(len(panel['dates'])):
        for i in np.flatnonzero(c['eligible'][j]&~c['submitted'][j]):
            one_share=round_price(carried[i]*cfg['execution_buy_band'],'BUY',c['codes'][i])*1.0035
            cash_excluded[j,i]=residual[j]+1e-8<one_share
        carried=carried/panel['actions'][j]
        good=np.isfinite(panel['close'][j])&(panel['close'][j]>0)
        carried[good]=panel['close'][j,good]
    excluded=c['excluded']|cash_excluded
    age=np.zeros(excluded.shape[1],int);maximum=age.copy();repeated=np.zeros_like(excluded)
    for j in range(len(excluded)):
        age=np.where(excluded[j],age+1,0);maximum=np.maximum(maximum,age);repeated[j]=age>=2
    result=dict(wallet_id=folder.name,new_accounts=0,new_forward=0,prior_diagnosis_sha256=t.sha(t.D/'BATCH_003_RESOURCE_DIAGNOSIS.json'),
                producer_sha256=t.sha(__file__),prior_cap_excluded_stock_days=old['proven_excluded_stock_days'],
                additional_cash_excluded_stock_days=int((cash_excluded&~c['excluded']).sum()),
                total_excluded_stock_days=int(excluded.sum()),repeated_excluded_stock_days=int(repeated.sum()),
                names_with_repeated_exclusion=int((maximum>=2).sum()),max_consecutive_exclusion=int(maximum.max()),
                conclusion='RECURRENT_RESOURCE_EXCLUSION_PROVEN' if repeated.any() else 'DECLINE_WAIT_HYPOTHESIS_NO_RECURRENT_PROOF',
                limits='Actual resource exclusion only, no profitability claim. No same-day price/fills used; submitted unfilled orders excluded from waiting. Earlier conservative result preserved.')
    np.savez_compressed(t.L/'diagnosis/historical_cash_resource_extension.npz',cash_excluded=cash_excluded,excluded=excluded,repeated=repeated)
    t.put(out,result);t.note('BATCH003 one-share extension '+result['conclusion']+'; repeatedstockdays'+str(result['repeated_excluded_stock_days'])+';0newaccounts/forward.');print(result)
if __name__=='__main__':main()
