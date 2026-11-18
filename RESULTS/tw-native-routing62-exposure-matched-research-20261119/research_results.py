"""Audit new accounts and compare realized exposure, net returns and drawdowns."""
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from replay import LOCAL, OUT, PREV, ROOT, reference, sha

LAST = ROOT/'RESULTS/tw-routing-cash-execution-attribution-20261118'
PROFILES = ['000','001','011']
WINDOWS = {'full': ('2017','2025-12-31'), 'train': ('2017','2021-12-31'),
           '2022-23': ('2022','2023-12-31'), '2024-25': ('2024','2025-12-31')}


def attributed_logs(a, b):
    """Exact additive log bridge, with an explicit low-exposure residual."""
    ea, eb = a.exposure.shift(1).fillna(0), b.exposure.shift(1).fillna(0)
    na, nb = a.nav.shift(1).fillna(1e6), b.nav.shift(1).fillna(1e6)
    ra, rb = a.nav/na-1, b.nav/nb-1
    ca, cb = a.fees/na, b.fees/nb
    common = ea.ge(.05) & eb.ge(.05)
    ya, yb = (ra+ca)/ea.where(common), (rb+cb)/eb.where(common)
    exposure = ((eb-ea)*(ya+yb)/2).where(common,0)
    deployment = ((yb-ya)*(ea+eb)/2).where(common,0)
    residual = (rb+cb-ra-ca).where(~common,0)
    fee = ca-cb
    delta = np.log1p(rb)-np.log1p(ra)
    scale = (delta/(rb-ra).where((rb-ra).abs()>1e-14)).fillna(1/(1+ra))
    frame = pd.DataFrame(dict(exposure=exposure*scale,deployment_and_trading=deployment*scale,
                              fees=fee*scale,low_exposure_residual=residual*scale,total=delta,common=common))
    np.testing.assert_allclose(frame.iloc[:,:4].sum(axis=1),delta,atol=1e-11)
    return frame


def drawdown(d):
    trough = (d.nav/d.nav.cummax()-1).idxmin()
    peak = d.loc[:trough,'nav'].idxmax()
    rebound = d.index[(d.index>trough)&d.nav.ge(d.nav.loc[peak])]
    recovery = rebound[0] if len(rebound) else None
    return dict(peak=peak,trough=trough,recovered=recovery,
                days_to_recovery=(pd.Timestamp(recovery)-pd.Timestamp(peak)).days if recovery else None)


def slot_flows(d, wallet, holdings):
    """Compare names actually occupying a slot before and after the trading session."""
    snap=pd.read_csv(wallet/'preopen_state.csv.gz',dtype={'date':str,'code':str})
    fills=pd.read_csv(wallet/'fills.csv.gz',dtype={'date':str,'code':str})
    before=snap[snap.prior_units.ge(1)].groupby('date').code.agg(set).to_dict()
    after=holdings[holdings.quantity.ge(1)].groupby('date').code.agg(set).to_dict()
    by_side=fills.groupby(['date','side']).code.agg(set).to_dict()
    rows=[]
    for date,r in d.iterrows():
        start=before.get(date,set()); end=after.get(date,set())
        outgoing=start-end; incoming=end-start
        sold=outgoing&by_side.get((date,'SELL'),set()); bought=incoming&by_side.get((date,'BUY'),set())
        rows.append(dict(date=date,preopen_slots=len(start),closing_slots=len(end),
                         sell_fill_and_slot_released=len(sold),buy_fill_and_slot_added=len(bought),
                         other_slot_losses=len(outgoing-sold),other_slot_additions=len(incoming-bought),
                         exposure=r.exposure,fees=r.fees))
    return pd.DataFrame(rows)


def saved_audit(identities):
    path=PREV/'audit_full.py'
    source=path.read_text(encoding='utf-8')
    start=source.index('    outer=json.loads(');stop=source.index('    for key,value in outer.items():',start)
    source=source[:start]+'    outer=NEW_IDENTITIES\n    paths={}\n'+source[stop:]
    start=source.index('    pairs=[]\n');stop=source.index('    tables=',start)
    source=source[:start]+'    pairs=[]\n    interactions=[]\n'+source[stop:]
    source=source.replace("'paired_comparisons.csv':pd.DataFrame(pairs),'INTERACTIONS.csv':pd.DataFrame(interactions),",'')
    sys.path.insert(0,str(PREV))
    spec=importlib.util.spec_from_file_location('previous_independent_audit',path)
    module=importlib.util.module_from_spec(spec)
    exec(compile(source,str(path),'exec'),module.__dict__)
    module.__dict__.update(O=OUT,L=LOCAL,NEW_IDENTITIES=identities)
    module.analyse()


def main():
    cases=['RC','XC']
    if (OUT/'RC20_full_011.json').exists(): cases+=['RC20','XC20']
    if (OUT/'RF_full_011.json').exists(): cases+=['RF','XF']
    previous=json.loads((PREV/'account_identities.json').read_bytes())
    prior_x=json.loads((LAST/'NEW_ACCOUNTS.json').read_bytes())
    controls={name+'_'+profile:(prior_x if name=='X' else previous)[name+'_'+profile]
              for name in ['R','X','B0','0050'] for profile in PROFILES}
    for record in controls.values():
        assert sha(ROOT/record['path']/'result.pkl')==record['result_sha256']
    identities={}
    for mechanism in cases:
        for profile in PROFILES:
            folder=LOCAL/f'{mechanism}_full_{profile}'
            metadata=json.loads((OUT/(folder.name+'.json')).read_bytes())['fingerprint']
            factor=metadata['increment_profile']; lookback=20 if mechanism.endswith('20') else 1
            cap,reference_sha=reference(profile,lookback)
            assert metadata['grid_p1']=='0.8' and metadata['grid_p2']=='1' and metadata['execution_profile']==profile
            funding_only=mechanism in ('RF','XF')
            source=OUT/('replay_funding_only.py' if funding_only else 'replay.py')
            assert factor['lookback']==lookback and factor['exposure_reference']==reference_sha and factor['source_sha256']==sha(source)
            assert bool(factor.get('funding_only'))==funding_only
            transitions=pd.read_csv(folder/'sizing_daily.csv.gz',dtype={'date':str}).set_index('date')
            np.testing.assert_allclose(transitions.exposure_ceiling,transitions.index.map(cap),atol=1e-12)
            assert (transitions.confirmed_after_cap<=transitions.confirmed_before_cap+1e-8).all()
            if funding_only:
                np.testing.assert_array_equal(transitions.new_target,transitions.old_target)
            else:
                assert ((transitions.exposure_ceiling<=0)|(transitions.new_target<=transitions.exposure_ceiling+1e-10)).all()
            daily=pd.read_csv(folder/'daily_account.csv').set_index('date')
            orders=pd.read_csv(folder/'orders.csv.gz'); buys=orders[orders.side.eq('BUY')]
            committed=buys.groupby('date').reserved_cash.sum().reindex(transitions.index,fill_value=0)
            assert (committed<=transitions.confirmed_after_cap+1e-5).all()
            assert (daily.planned_buy_commitment<=daily.confirmed_buying_power_preopen+1e-5).all()
            if profile=='011':
                training=pd.read_csv(LOCAL/f'{mechanism}_train_011'/'daily_account.csv').set_index('date')
                assert daily.index[:len(training)].equals(training.index)
                np.testing.assert_allclose(daily.loc[training.index,['nav','cash','fees']],training[['nav','cash','fees']],atol=1e-6,rtol=1e-12)
            identities[mechanism+'_'+profile]=dict(path=folder.relative_to(ROOT).as_posix(),result_sha256=sha(folder/'result.pkl'))
    (OUT/'NEW_ACCOUNTS.json').write_text(json.dumps(identities,indent=2)+'\n',encoding='utf-8',newline='\n')
    saved_audit(identities)
    base=pd.read_csv(LAST/'COMPARISON.csv',dtype={'profile':str})
    total=pd.concat([base[base.mechanism.isin(['R','X','B0','0050'])],pd.read_csv(OUT/'KPI.csv',dtype={'profile':str})],ignore_index=True)
    total.to_csv(OUT/'COMPARISON.csv',index=False,lineterminator='\n')

    accounts={**controls,**identities}; banks={}; winner_rows=[]; annual=[]; tails=[]; matching=[]; decomposition=[]; bridge=[]; slots=[]; slot_summary=[]
    for key,record in accounts.items():
        wallet=ROOT/record['path']
        d=pd.read_csv(wallet/'daily_account.csv',dtype={'date':str}).set_index('date')
        banks[key]=d
        mechanism,profile=key.rsplit('_',1)
        p=LOCAL if key in identities else ROOT/'DATA/local'/(LAST.name if mechanism=='X' else PREV.name)
        episodes=pd.read_csv(p/'independent_episodes'/key/'position_episodes.csv.gz',dtype={'code':str})
        closed=episodes[episodes.status.eq('CLOSED')].copy()
        closed['end_date']=closed.end_date.fillna('').astype(str)
        baseline=pd.read_csv(ROOT/'DATA/local'/PREV.name/'independent_episodes'/('B0_'+profile)/'position_episodes.csv.gz',dtype={'code':str})
        baseline=baseline[baseline.status.eq('CLOSED')&baseline.model_return.ge(.20)]
        holdings=pd.read_csv(wallet/'holdings.csv.gz',dtype={'code':str})
        if mechanism not in ('B0','0050'):
            daily_slots=slot_flows(d,wallet,holdings).assign(account=key)
            slots.append(daily_slots)
            for label,(start,end) in WINDOWS.items():
                z=daily_slots[daily_slots.date.between(start,end)]
                slot_summary.append(dict(account=key,segment=label,mean_preopen_slots=z.preopen_slots.mean(),
                    sell_fill_and_slot_released=z.sell_fill_and_slot_released.sum(),buy_fill_and_slot_added=z.buy_fill_and_slot_added.sum(),
                    other_slot_changes=z.other_slot_losses.sum()+z.other_slot_additions.sum(),exposure=z.exposure.mean(),fees=z.fees.sum()))
        winner_days=holdings[holdings.weight.ge(.01)].groupby('code').date.apply(np.array).to_dict()
        overlap=0
        for r in baseline.itertuples(index=False):
            seen=winner_days.get(r.code,np.array([],dtype=str))
            overlap+=bool(((seen>=r.start_date)&(seen<=r.end_date)).any())
        winner_rows.append(dict(account=key,baseline_winners=len(baseline),covered=overlap,own_big_winners=int(closed.model_return.ge(.20).sum())))
        for year,z in d.groupby(d.index.str[:4]):
            start_nav=d.nav.shift(1).fillna(1e6).loc[z.index[0]]
            v=closed[closed.end_date.str.startswith(year)].model_return
            annual.append(dict(account=key,profile=profile,year=year,annual_return=z.nav.iloc[-1]/start_nav-1,
                mean_exposure=z.exposure.mean(),fees=z.fees.sum(),mean_cash=(z.cash/z.nav).mean(),closed=len(v),win_rate=v.gt(0).mean(),median_return=v.median()))
        for label,(start,end) in WINDOWS.items():
            window=d.loc[start:end];period_dd=(window.nav/window.nav.cummax()-1).min()
            tails.append(dict(account=key,segment=label,max_drawdown=period_dd,**drawdown(window)))

    for profile in PROFILES:
        all_pairs=[('R','X'),('RC','XC'),('R','RC'),('X','XC')]
        if 'RC20' in cases: all_pairs += [('RC20','XC20'),('R','RC20'),('X','XC20')]
        if 'RF' in cases: all_pairs += [('RF','XF'),('R','RF'),('X','XF')]
        for left,right in all_pairs:
            a,b=banks[left+'_'+profile],banks[right+'_'+profile]
            assert a.index.equals(b.index)
            logs=attributed_logs(a,b)
            gap=b.exposure-a.exposure
            for label,(start,end) in WINDOWS.items():
                mask=gap.index.to_series().between(start,end)
                ab=logs.loc[mask]
                matching.append(dict(profile=profile,left=left,right=right,segment=label,
                   left_mean_exposure=a.exposure[mask].mean(),right_mean_exposure=b.exposure[mask].mean(),
                   signed_gap=gap[mask].mean(),mean_abs_daily_gap=gap[mask].abs().mean(),
                   dates_within_5pp=gap[mask].abs().le(.05).mean(),p95_abs_gap=gap[mask].abs().quantile(.95)))
                decomposition.append(dict(profile=profile,left=left,right=right,segment=label,sessions=len(ab),
                   matched_invested_sessions=int(ab.common.sum()),**ab.iloc[:,:5].sum().to_dict()))
            bridge.append(logs.assign(profile=profile,left=left,right=right).reset_index())
    y=pd.DataFrame(annual);bench=y[y.account.str.startswith('0050_')][['profile','year','annual_return']].rename(columns={'annual_return':'0050_annual_return'})
    y=y.merge(bench,on=['profile','year'],validate='many_to_one');y['delta_vs_0050']=y.annual_return-y['0050_annual_return']
    outputs={'EXPOSURE_MATCH.csv':pd.DataFrame(matching),'RETURN_BRIDGE.csv':pd.DataFrame(decomposition),'ANNUAL_MATCHED.csv':y,
             'DRAWDOWN_RECOVERY.csv':pd.DataFrame(tails),'WINNER_COVERAGE.csv':pd.DataFrame(winner_rows),
             'SLOT_DEPLOYMENT.csv':pd.DataFrame(slot_summary)}
    for f,table in outputs.items():table.to_csv(OUT/f,index=False,lineterminator='\n')
    pd.concat(bridge,ignore_index=True).to_csv(LOCAL/'daily_return_bridge.csv',index=False,lineterminator='\n')
    pd.concat(slots,ignore_index=True).to_csv(LOCAL/'daily_slot_deployment.csv',index=False,lineterminator='\n')
    gate=[]
    for case in cases:
        wallet=LOCAL/f'{case}_full_011'
        dated=pd.read_csv(wallet/'sizing_daily.csv.gz').set_index('date')
        snap=pd.read_csv(wallet/'preopen_state.csv.gz')
        flat=snap[snap.date.ge('2024-01-01')&snap.prior_units.lt(1)&snap.target_weight.gt(0)].copy()
        flat['effective_target']=flat.target_weight*flat.date.map(dated.new_target/dated.old_target)
        orders=pd.read_csv(wallet/'orders.csv.gz')
        buy=orders[orders.side.eq('BUY')&orders.date.ge('2024-01-01')]
        gate.append(dict(case=case,flat_positive_target_stock_days=len(flat),max_effective_target=flat.effective_target.max(),
                         target_ge_buy_min_error=int(flat.effective_target.ge(.02).sum()),sent_buy_tickets=len(buy)))
    pd.DataFrame(gate).to_csv(OUT/'BUY_MINIMUM_DIAGNOSTIC.csv',index=False,lineterminator='\n')
    priority=[]
    comparisons=[('R','X'),('RC','XC'),('RC20','XC20'),('RF','XF')]
    comparisons += [('0050',case) for case in ['X',*cases]]
    for left,right in comparisons:
        if left+'_'+PROFILES[0] not in banks or right+'_'+PROFILES[0] not in banks:continue
        for label,(start,end) in {'full':WINDOWS['full'],'2024-25':WINDOWS['2024-25']}.items():
            def period_return(key):
                d=banks[key]; w=d.loc[start:end]; prior=d.nav.shift(1).fillna(1e6).loc[w.index[0]]
                return w.nav.iloc[-1]/prior-1
            delta={profile:period_return(right+'_'+profile)-period_return(left+'_'+profile) for profile in PROFILES}
            flipped=min(delta.values())<0<max(delta.values())
            priority.append(dict(left=left,right=right,segment=label,**{'delta_'+p:v for p,v in delta.items()},
                                 comparison_flips=flipped,next_evidence='order-level price and capacity differences; isolate corporate actions at shared tail events only' if flipped else 'no sign flip across tested execution assumptions; rights certification remains separate'))
    pd.DataFrame(priority).to_csv(OUT/'EVIDENCE_PRIORITY.csv',index=False,lineterminator='\n')
    print('PASS',len(identities),'new and',len(controls),'verified immutable accounts',flush=True)


if __name__=='__main__':
    main()
