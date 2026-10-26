"""New historical target-level reset diagnosis; zero portfolio executions."""
from pathlib import Path
import sys
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(R/'CODE'))
import target_research_20261026 as t
from persistent_core_drift_20261026 import persistent_drift
from rotation_economics_20261022 import anchor_targets


def main():
    out=t.D/'BATCH_014_RESET_DIAGNOSIS.json'
    if out.exists():print('REUSE reset diagnosis');return
    assert (t.D/'BATCH_014_DIAGNOSTIC_DECLARATION.json').exists()
    def forbidden(*a,**kw):raise RuntimeError('Input-only diagnosis: no portfolio/planner')
    t.rt.simulate=forbidden;t.IntegrationPlanner.plan=forbidden
    exp=t.Experiment();panel,native,_,cal,off,ids,_=exp.data('historical')
    _,oldselected,_,_,full,f,long,_=t.context(exp,'confirmed_regime_first_quality_strong_recycle','historical')
    old=anchor_targets(native,f['index'],drift=True)
    new=persistent_drift(native,f['index']);e=list(panel['codes']).index('0050')
    confirmed=np.asarray([t.market_allowed(f,j,e) for j in range(len(native))],bool)
    selected=t.confirmed_allocation(native,new,confirmed)
    changed=[];old_reset=[];new_difference=[]
    for j in range(1,len(native)):
        common=(native[j]>0)&(native[j-1]>0)
        if np.array_equal(native[j]>0,native[j-1]>0) or common.sum()<2:continue
        x=f['index'];valid=np.isfinite(x[j,common])&np.isfinite(x[j-1,common])&(x[j,common]>0)&(x[j-1,common]>0)
        if not valid.all():continue
        difference=float(np.abs(new[j,common]-native[j,common]).sum())
        grown=old[j-1,common]*x[j,common]/x[j-1,common]
        if grown.sum()<=0:continue
        counterfactual=grown/grown.sum()*native[j,common].sum()
        reset=float(np.abs(counterfactual-native[j,common]).sum())
        if difference>1e-12:
            changed.append(j);old_reset.append(reset);new_difference.append(difference)
    entrants=(native>0)&~np.vstack([np.zeros(native.shape[1],bool),native[:-1]>0])
    np.testing.assert_array_equal(new[entrants],native[entrants])
    active=[j for j in changed if confirmed[j] and np.max(np.abs(selected[j]-oldselected[j]))>1e-12]
    # Save this new candidate's prepared context once, not an old input rebuild.
    shadow=t.core_shadow(f['index'],selected)
    p=t.L/'contexts/historical_persistent_drift.npz'
    assert not p.exists()
    np.savez_compressed(p,dates=full['dates'],codes=full['codes'],targets=selected,**shadow)
    result=dict(period='historical',new_accounts=0,new_forward=0,source_inputs=ids,producer_sha256=t.sha(__file__),module_sha256=t.sha(R/'CODE/persistent_core_drift_20261026.py'),context_sha256=t.sha(p),partial_change_events_with_nonzero_common_weight_difference=len(changed),events_with_difference_reaching_original_confirmed_branch=len(active),old_common_target_reset_L1_sum=float(sum(old_reset)),candidate_common_target_difference_L1_sum=float(sum(new_difference)),same_native_membership=True,same_native_exposure=True,entrant_native_weights_exact=True,signal_clock='rowj uses nativej andadjustedprices<=j; enginepreopen t consumes targett-1, noactualholdings orqualityfeedback',conclusion='IDENTIFIABLE_RESET_MECHANISM' if active else 'DECLINE_NO_EFFECTIVE_DIFFERENCE',limits='L1 sums are target-weight changes only, not saved trade/fee/return/annualalpha. Whole downstreamshadow/probe path can change; no finalportfolio membershipidentity claim.')
    t.put(out,result);t.note('BATCH014 input-onlyreset diagnosis '+result['conclusion']+';'+str(len(active))+'eventsthroughmarketbranch; noaccounts/forward.');print(result)
if __name__=='__main__':main()
