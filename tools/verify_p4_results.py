"""Independent financial and prefix checks of P4 evidence. Never simulate."""
from pathlib import Path
import math,sys,json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha,verify_calculation_sources
D=ROOT/'RESULTS/c1-p4-walkforward-20261016'

def verify():
    verify_calculation_sources();index=read(D/'LEDGER_INDEX.json');freeze=read(D/'HISTORICAL_FREEZE.json');full=0;days=0
    model=read(ROOT/'MODEL/c1_p4_walkforward_20261016/strategies.json')
    assert sha(D/'HISTORICAL_FREEZE.json')==model['historical_freeze_sha256']
    assert sha(D/'DECLARATION.json')==model['declaration_sha256']==freeze['declaration_sha']
    assert freeze['forward_loaded_for_new_p4_simulation'] is False and freeze['existing_2026_exposed'] is True
    for n,h in freeze['sources'].items():assert sha(ROOT/n)==h,n
    main=read(D/'HISTORICAL.json');diagnostic=read(D/'DIAGNOSTIC.json')
    bm=read(ROOT/'RESULTS/c1-p3-max-compound-annual-20261015/HISTORICAL_SELECTION.json')['benchmark']
    for funding,family in freeze['families'].items():
        rows={r['id']:r for r in family}
        for method,plan in freeze['plans'][funding].items():
            incumbent=plan['selected']['2019']
            for proof in plan['proof']:
                year=proof['year'];end=year-(2 if method=='delayed' else 1);start=max(2017,end-2) if method=='recent3' else 2017
                train=[str(y) for y in range(start,end+1)];assert proof['train_years']==train and proof['training_end']==f'{end}-12-31'
                scores=[]
                for ident,r in rows.items():
                    a=r['annual'];score=dict(id=ident,wins=sum(a[y]-bm[y]>1e-12 for y in train),multiple=math.prod(1+a[y] for y in train));scores.append(score)
                    saved=next(s for s in proof['scores'] if s['id']==ident);assert saved['wins']==score['wins'] and np.isclose(saved['multiple'],score['multiple'],rtol=1e-13)
                feasible=[s for s in scores if s['wins']==len(train)];pool=feasible or scores
                winner=sorted(pool,key=lambda x:(-x['wins'],-x['multiple'],x['id']))[0]
                current=next((s for s in pool if s['id']==incumbent),None)
                if method=='stable' and current and current['wins']==winner['wins'] and winner['multiple']<=current['multiple']*1.1:winner=current
                assert proof['chosen']==winner['id']==plan['selected'][str(year)]
                assert plan['schedule'][str(year)]==rows[winner['id']]['recipe'];incumbent=winner['id']
        candidates=[r for r in main if r['funding']==funding]
        best=sorted(candidates,key=lambda r:(-r['wins'],-r['multiple'],r['id']))[0]
        assert best['id']==freeze['selection'][funding]['row']['id']
        next_plan=freeze['selection'][funding]['next_plan'];p=next_plan['proof'][-1]
        assert p['year']==2026 and max(p['train_years'])<='2025' and p['training_end']<='2025-12-31'
        # Re-evaluate the frozen next-year choice independently, including hysteresis.
        scores=[]
        for ident,r in rows.items():scores.append(dict(id=ident,wins=sum(r['annual'][y]-bm[y]>1e-12 for y in p['train_years']),multiple=math.prod(1+r['annual'][y] for y in p['train_years'])))
        feasible=[s for s in scores if s['wins']==len(p['train_years'])];pool=feasible or scores
        winner=sorted(pool,key=lambda x:(-x['wins'],-x['multiple'],x['id']))[0];current=next((s for s in pool if s['id']==next_plan['selected']['2025']),None)
        if next_plan['method']=='stable' and current and current['wins']==winner['wins'] and winner['multiple']<=current['multiple']*1.1:winner=current
        assert p['chosen']==winner['id']==next_plan['selected']['2026']
    for item in index:
        folder=ROOT/item['folder'];assert folder.resolve().is_relative_to(D.resolve())
        for n,h in item['files'].items():assert sha(folder/n)==h,(folder,n)
        r=read(folder/'receipt.json');fp=r['fingerprint'];assert fp['sources']==freeze['sources']
        assert sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py')==fp['p1_planner_sha']
        assert sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py')==fp['p2_alpha_sha']
        plan=fp['plan'];expected=freeze['plans'][r['funding']][r['method']] if r['period']=='historical' else freeze['selection'][r['funding']]['next_plan']
        assert plan==expected
        d=pd.read_csv(folder/'daily_account.csv');days+=len(d)
        assert d.date.is_monotonic_increasing and d.date.is_unique and (d.nav>0).all() and np.isfinite(d.nav).all()
        assert (d.order_count<=15).all() and d.minimum_projected_balance.min()>=-1e-5
        assert np.allclose(d.cash,d.bank_cash+d.receivables-d.payables,rtol=1e-10,atol=1e-5)
        assert (d.planned_buy_commitment<=d.confirmed_buying_power_preopen+1e-5).all()
        assert np.allclose(d.planned_buy_commitment,d.primary_buy_reservation+d.parking_buy_reservation,rtol=1e-10,atol=1e-5)
        assert np.isclose(d.nav.iloc[-1]/1e6,r['multiple'],rtol=1e-12)
        a=read(folder/'annual_returns.json');assert np.isclose(math.prod(1+v for v in a.values()),r['multiple'],rtol=1e-12)
        if r['period']=='historical':
            assert len(d)==2194 and d.date.max()=='2025-12-31'
            assert r['wins']==sum(a[y]>bm[y]+1e-12 for y in bm)
        else:assert len(d)==186 and d.date.min()=='2026-01-02' and d.date.max()=='2026-10-12'
        nav=np.r_[1e6,d.nav.to_numpy()];assert np.isclose((nav/np.maximum.accumulate(nav)-1).min(),r['metrics']['max_drawdown'],atol=1e-12)
        c=pd.read_csv(folder/'controller_daily.csv');assert (c[c.signal_date.notna()].signal_date<c[c.signal_date.notna()].date).all()
        assert all(ident==plan['selected'][date[:4]] for date,ident in zip(c.date,c.selected_id))
        if not r['full']:continue
        full+=1;o=pd.read_csv(folder/'orders.csv.gz');h=pd.read_csv(folder/'holdings.csv.gz')
        assert (o.signal_date<o.date).all() and o.groupby('date').size().max()<=15 and len(o)==int(d.order_count.sum())
        buy=o[o.side=='BUY'].groupby('date').reserved_cash.sum();available=d.set_index('date').confirmed_buying_power_preopen
        assert (buy<=available.reindex(buy.index)+1e-5).all()
        values=h.groupby('date').value.sum().reindex(d.date,fill_value=0).to_numpy();assert (h.quantity>=0).all()
        assert np.allclose(d.cash.to_numpy()+values,d.nav.to_numpy(),rtol=1e-10,atol=1e-5)
        assert np.allclose(h.groupby('date').weight.max().reindex(d.date,fill_value=0).to_numpy(),d.concentration,atol=1e-12)
        assert np.isclose(pd.read_csv(folder/'stock_attribution.csv').net_pnl.sum(),d.nav.iloc[-1]-1e6,rtol=1e-10,atol=1e-5)
        settlements=pd.read_csv(folder/'settlements.csv');assert np.isclose(1e6+settlements.net_cash_flow.sum(),d.bank_cash.iloc[-1],rtol=1e-10,atol=1e-5)
        pending=read(folder/'pending_obligations.json')
        for k,col in [('receivable','receivables'),('payable','payables')]:assert np.isclose(sum(x[k] for x in pending.values()),d[col].iloc[-1],atol=1e-5)
    assert len(index)==14 and full==10
    return dict(status='PASS',new_wallets=len(index),full_wallets=full,compact_wallets=len(index)-full,daily_rows=days,simulations_run=0,
      checks=['source hashes','historical freeze precedes P4 diagnostic','independent chronological prefix ranking and hysteresis','frozen 2026 choice through 2025 only','15 tickets and prior-close decisions','confirmed reservations without unfilled credit','NAV and gross receivables/payables','stock attribution and settlements','continuous annual compound and MDD report-only'])
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
