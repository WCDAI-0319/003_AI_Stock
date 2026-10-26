"""B036: score saved prior forecasts only; no estimator/native/account replay."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
import numpy as np
import target_research_20261026 as t
from saved_forecast_score_20261026 import score_months


def run():
    declaration=t.read(t.D/'BATCH_036_DIAGNOSTIC_DECLARATION.json')
    for n,h in declaration['producer_sources'].items():assert t.sha(t.R/n)==h,n
    for n,h in declaration['saved_input_files'].items():assert t.sha(t.R/n)==h,n
    outpath=t.D/'BATCH_036_SAVED_FORECAST_SCORE.json'
    if outpath.exists():
        old=t.read(outpath);assert old['declaration_sha256']==t.sha(t.D/'BATCH_036_DIAGNOSTIC_DECLARATION.json');print('REUSE exact savedforecast scoring');return old
    exp=t.Experiment();panel,_,_,_=exp.context('historical');e=list(panel['codes']).index('0050')
    # Only original stored index/price observations; no estimator/features regenerated.
    features=t.R/'DATA/local/c1-data-integrity-repair-20261021/controller_features.npz'
    with np.load(features,allow_pickle=False) as z:index=z['index']
    seen=np.isfinite(panel['close'])&(panel['close']>0);dates=list(map(str,panel['dates']));at={d:i for i,d in enumerate(dates)}
    assert dates[-1]=='2025-12-31'
    rows={}
    for name,stem,censor in [('linear','historical_monthly_forecast','forecast_censored_labels.json'),('tree','historical_tree_forecast','tree_censored_labels.json')]:
        with np.load(t.L/'diagnosis'/(stem+'.npz'),allow_pickle=False) as z:
            assert np.array_equal(z['dates'],panel['dates']) and np.array_equal(z['codes'],panel['codes'])
            prediction=z['prediction'];active=z['active'];pool=z['training_pool']
        samples=t.read(t.L/'diagnosis'/censor);fits=t.read(t.D/('MONTHLY_FORECAST_FITS.json' if name=='linear' else 'TREE_FORECAST_FITS.json'))['fits']
        pp,yy,mm=[],[],[];unavailable_months=0;unavailable_rows=0
        for sample in samples:
            m,j=at[sample['formation_date']],at[sample['label_date']];assert m<j
            chosen=np.flatnonzero(pool[m]);chosen=chosen[~np.isin(chosen,sample['censored_indices'])]
            assert len(chosen)==sample['known_rows']
            if not active[m]:unavailable_months+=1;unavailable_rows+=len(chosen);continue
            prior=[f for f in fits if f['asof_signal_date']<=dates[m]];assert prior and prior[-1]['last_label_date']<=dates[m]
            if not len(chosen):continue
            assert seen[[m,j],e].all() and seen[np.ix_([m,j],chosen)].all()
            assert np.isfinite(prediction[m,chosen]).all()
            label=np.log(index[j,chosen]/index[m,chosen])-np.log(index[j,e]/index[m,e])
            pp.extend(prediction[m,chosen].tolist());yy.extend(label.tolist());mm.extend([dates[m][:7]]*len(chosen))
        score=score_months(pp,yy,mm);score.update(premodel_or_unavailable_months=unavailable_months,premodel_or_unavailable_known_rows=unavailable_rows)
        rows[name]=score
    result=dict(status='SAVED_PREQUENTIAL_HISTORY_SCORE_NOT_STRATEGY',declaration_sha256=t.sha(t.D/'BATCH_036_DIAGNOSTIC_DECLARATION.json'),models=rows,
                new_accounts=0,new_forward=0,old_model_refits=0,old_native_generation=0,old_account_replay=0,new_quotes=0,
                interpretation='Both existingstrategyidentities remainREJECTED regardless diagnostics. PositiveR2zero AND meanmonthlyrankIC is atmost input support for a separatelygrounded new economicpolicy; not automatic revival/alpha certification. No2026inputs/scoring.')
    t.put(outpath,result);t.note('DONE B036 saved-only forecastscoring,zero estimator/native/accountrefit or2026; diagnostics do not revive rejectedidentities.')
    print({k:{m:v[m] for m in ['rows','months','months_with_ic','r2_zero','mean_monthly_ic','diagnostic_support']} for k,v in rows.items()},flush=True)
    return result


if __name__=='__main__':
    def forbidden(*args,**kwargs):raise RuntimeError('Savedscore diagnosis forbids estimator/native/account replay')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden;run()
