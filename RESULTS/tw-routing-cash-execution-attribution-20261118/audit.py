"""Reuse the prior independent ledger reconciler for the four new variants."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from replay import CASES, LOCAL, OUT, PREV, ROOT

PROFILES = ['000','001','011']


def result_hash(path):
    return hashlib.sha256((path/'result.pkl').read_bytes()).hexdigest()


def main():
    previous = json.loads((PREV/'account_identities.json').read_text(encoding='utf-8'))
    identities = {}
    for case in CASES:
        for profile in PROFILES:
            wallet = LOCAL/f'{case}_full_{profile}'
            meta = json.loads((OUT/f'{wallet.name}.json').read_text(encoding='utf-8'))
            assert meta['account_id'] == wallet.name
            fingerprint = meta['fingerprint']
            assert fingerprint['increment_profile']['source_sha256'] == hashlib.sha256((OUT/'replay.py').read_bytes()).hexdigest()
            assert fingerprint['execution_profile'] == profile and fingerprint['period'].endswith('2025-12-31')
            account = pd.read_csv(wallet/'daily_account.csv').set_index('date')
            fills = pd.read_csv(wallet/'fills.csv.gz')
            buys = fills[fills.side.eq('BUY')]
            debits = (buys.notional+buys.fee).groupby(buys.date).sum().reindex(account.index,fill_value=0)
            assert (debits <= account.confirmed_buying_power_preopen+1e-5).all()
            np.testing.assert_allclose(account.cash,account.bank_cash+account.receivables-account.payables,atol=1e-5,rtol=1e-12)
            identities[case+'_'+profile] = dict(path=wallet.relative_to(ROOT).as_posix(),result_sha256=result_hash(wallet))
        p = pd.read_csv(LOCAL/f'{case}_train_011'/'daily_account.csv')
        q = pd.read_csv(LOCAL/f'{case}_full_011'/'daily_account.csv').iloc[:len(p)]
        np.testing.assert_array_equal(p.date,q.date)
        np.testing.assert_allclose(p[['nav','cash','fees']],q[['nav','cash','fees']],rtol=1e-12,atol=1e-6)
    (OUT/'NEW_ACCOUNTS.json').write_text(json.dumps(identities,indent=2)+'\n',encoding='utf-8',newline='\n')

    path = PREV/'audit_full.py'
    source = path.read_text(encoding='utf-8')
    # Keep the previous independent calculations and source paths; audit only new wallets.
    start = source.index('    outer=json.loads(')
    stop = source.index('    for key,value in outer.items():',start)
    source = source[:start] + '    outer=NEW_IDENTITIES\n    paths={}\n' + source[stop:]
    start = source.index('    pairs=[]\n')
    stop = source.index('    tables=',start)
    source = source[:start]+'    pairs=[]\n    interactions=[]\n'+source[stop:]
    source = source.replace("'paired_comparisons.csv':pd.DataFrame(pairs),'INTERACTIONS.csv':pd.DataFrame(interactions),",'')
    sys.path.insert(0,str(PREV))
    spec=importlib.util.spec_from_file_location('previous_independent_audit',path)
    module=importlib.util.module_from_spec(spec)
    exec(compile(source,str(path),'exec'),module.__dict__)
    module.__dict__.update(O=OUT,L=LOCAL,NEW_IDENTITIES=identities)
    module.analyse()

    new = pd.read_csv(OUT/'KPI.csv',dtype={'profile':str})
    old = pd.read_csv(PREV/'KPI.csv',dtype={'profile':str})
    controls = {'R':'R','I':'R_T1_M0','B0':'B0','0050':'0050'}
    keep = old[old.mechanism.isin(controls.values())].copy()
    keep['mechanism']=keep.mechanism.map({v:k for k,v in controls.items()})
    kpi=pd.concat([keep,new],ignore_index=True)
    kpi['portfolio_selected_for_adoption']=False
    for label,original in controls.items():
        for profile in PROFILES:
            key=original+'_'+profile
            assert result_hash(ROOT/previous[key]['path'])==previous[key]['result_sha256']
    kpi.to_csv(OUT/'COMPARISON.csv',index=False,lineterminator='\n')
    dates=[]
    winners=[]
    for row in kpi.itertuples(index=False):
        key=row.mechanism+'_'+row.profile
        from_old=row.mechanism in controls
        item=previous[controls[row.mechanism]+'_'+row.profile] if from_old else identities[key]
        wallet=ROOT/item['path']
        d=pd.read_csv(wallet/'daily_account.csv')
        ep_root=ROOT/'DATA/local'/PREV.name if from_old else LOCAL
        epkey=controls[row.mechanism]+'_'+row.profile if from_old else key
        episodes=pd.read_csv(ep_root/'independent_episodes'/epkey/'position_episodes.csv.gz',dtype={'code':str})
        closed=episodes[episodes.status.eq('CLOSED')]; y=closed.end_date.fillna('').astype(str)
        for segment,start,end in [('train','2017-01-01','2021-12-31'),('diagnosis','2022-01-01','2023-12-31'),('sensitivity','2024-01-01','2025-12-31')]:
            window=d[d.date.between(start,end)];first=window.index[0];initial=1e6 if first==0 else d.nav.iloc[first-1]
            returns=closed.loc[y.between(start,end),'model_return']; gain=window.nav.iloc[-1]/initial
            dates.append(dict(account=key,segment=segment,multiple=gain,cagr=gain**(365.25/((pd.Timestamp(window.date.iloc[-1])-pd.Timestamp(window.date.iloc[0])).days+1))-1,closed=len(returns),win_rate=(returns>0).mean() if len(returns) else np.nan,mean_cash=(window.cash/window.nav).mean(),fees=window.fees.sum()))
        ref=pd.read_csv(ROOT/'DATA/local'/PREV.name/'independent_episodes'/('B0_'+row.profile)/'position_episodes.csv.gz',dtype={'code':str})
        ref=ref[ref.status.eq('CLOSED')&ref.model_return.ge(.2)]
        h=pd.read_csv(wallet/'holdings.csv.gz',dtype={'code':str}); h=h[h.weight.ge(.01)]
        h=h.groupby('code').date.apply(np.array).to_dict()
        captured=sum(bool(np.any((h.get(r.code,np.array([],dtype=str))>=r.start_date)&(h.get(r.code,np.array([],dtype=str))<=r.end_date))) for r in ref.itertuples(index=False))
        winners.append(dict(account=key,baseline_winners_ge20pct=len(ref),overlap_days_with_at_least_one_pct_nav=captured,uncovered=len(ref)-captured,own_closed_winners_ge20pct=int(closed.model_return.ge(.2).sum()),near_all_cash_days=int((d.cash/d.nav>=.99).sum()),zero_economic_exposure_days=int((d.exposure<=1e-12).sum())))
    pd.DataFrame(dates).to_csv(OUT/'TIME_WINDOWS.csv',index=False,lineterminator='\n')
    pd.DataFrame(winners).to_csv(OUT/'WINNER_COVERAGE.csv',index=False,lineterminator='\n')
    results=[]
    for profile,g in kpi.groupby('profile'):
        tab=g.set_index('mechanism')
        for field in ['cagr','mdd','win_rate','mean_cash','median_return','turnover_per_year','winners20','open_nav_fraction']:
            values=tab[field]
            results.append(dict(profile=profile,metric=field,limit_only=values.L-values.R,exit_slots_only=values.X-values.R,combined=values.LX-values.R,immediate_without_execution_change=values.I-values.R,immediate_with_execution_change=values.ILX-values.LX,difference_in_differences=values.ILX-values.LX-values.I+values.R))
    pd.DataFrame(results).to_csv(OUT/'FACTOR_EFFECTS.csv',index=False,lineterminator='\n')
    print('PASS: 12 new reconciled wallets, 12 matched immutable controls, four 011 training prefixes')


if __name__=='__main__':
    main()
