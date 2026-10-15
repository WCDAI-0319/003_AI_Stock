"""P3 financial, chronology and max-compound objective checks; no simulations."""
from pathlib import Path
import json,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha,verify_calculation_sources
TASK=ROOT/'RESULTS/c1-p3-max-compound-annual-20261015'

def verify():
    verify_calculation_sources();index=read(TASK/'LEDGER_INDEX.json');full=0;days=0
    for row in index:
        folder=ROOT/row['folder'];assert folder.resolve().is_relative_to(TASK.resolve())
        for name,h in row['files'].items():assert sha(folder/name)==h,(folder,name)
        r=read(folder/'receipt.json');fp=r['fingerprint']
        for name,h in fp['sources'].items():assert sha(ROOT/name)==h,name
        assert sha(ROOT/'CODE/c1_p1_capital_20261015/planner.py')==fp['p1_planner_sha']
        assert sha(ROOT/'CODE/c1_p2_annual_20261015/alpha.py')==fp['p2_alpha_sha']
        d=pd.read_csv(folder/'daily_account.csv');days+=len(d)
        assert d.date.is_monotonic_increasing and d.date.is_unique and np.isfinite(d.nav).all() and (d.nav>0).all()
        assert (d.order_count<=15).all() and d.minimum_projected_balance.min()>=-1e-5
        assert np.allclose(d.cash,d.bank_cash+d.receivables-d.payables,rtol=1e-10,atol=1e-5)
        assert (d.planned_buy_commitment<=d.confirmed_buying_power_preopen+1e-5).all()
        assert np.allclose(d.planned_buy_commitment,d.primary_buy_reservation+d.parking_buy_reservation,rtol=1e-10,atol=1e-5)
        assert np.isclose(d.nav.iloc[-1]/1e6,r['multiple'],rtol=1e-12)
        a=read(folder/'annual_returns.json');assert np.isclose(np.prod([1+x for x in a.values()]),r['multiple'],rtol=1e-12)
        path=np.r_[1e6,d.nav.to_numpy()];assert np.isclose((path/np.maximum.accumulate(path)-1).min(),r['metrics']['max_drawdown'],atol=1e-12)
        if row['period']=='historical':assert len(d)==2194 and d.date.max()=='2025-12-31'
        else:assert len(d)==186 and d.date.min()>='2026-01-01' and d.date.max()=='2026-10-12'
        if not row['full']:continue
        full+=1;o=pd.read_csv(folder/'orders.csv.gz');h=pd.read_csv(folder/'holdings.csv.gz')
        assert (o.signal_date<o.date).all() and o.groupby('date').size().max()<=15 and len(o)==int(d.order_count.sum())
        buy=o[o.side=='BUY'].groupby('date').reserved_cash.sum();available=d.set_index('date').confirmed_buying_power_preopen
        assert (buy<=available.reindex(buy.index)+1e-5).all()
        values=h.groupby('date').value.sum().reindex(d.date,fill_value=0).to_numpy()
        assert np.allclose(d.cash.to_numpy()+values,d.nav.to_numpy(),rtol=1e-10,atol=1e-5) and (h.quantity>=0).all()
        assert np.allclose(h.groupby('date').weight.max().reindex(d.date,fill_value=0).to_numpy(),d.concentration,atol=1e-12)
        assert np.isclose(pd.read_csv(folder/'stock_attribution.csv').net_pnl.sum(),d.nav.iloc[-1]-1e6,rtol=1e-10,atol=1e-5)
        settlements=pd.read_csv(folder/'settlements.csv');assert np.isclose(1e6+settlements.net_cash_flow.sum(),d.bank_cash.iloc[-1],rtol=1e-10,atol=1e-5)
        pending=read(folder/'pending_obligations.json')
        for k,c in [('receivable','receivables'),('payable','payables')]:assert np.isclose(sum(x[k] for x in pending.values()),d[c].iloc[-1],atol=1e-5)
    assert len(index)==90 and full==6
    selected=read(TASK/'HISTORICAL_SELECTION.json');search=read(TASK/'SEARCH.json');bm=selected['benchmark'];years=[str(y) for y in range(2017,2026)]
    for funding,roles in selected['selection'].items():
        rows=[r for r in search if r['funding']==funding];feasible=[]
        for r in rows:
            a=read(ROOT/r['folder']/'annual_returns.json');ex=[a[y]-bm[y] for y in years]
            assert np.allclose(ex,r['excess'],atol=1e-12) and sum(x>1e-12 for x in ex)==r['wins']
            if all(x>1e-12 for x in ex):feasible.append(r)
        assert roles['A']['id']==sorted(feasible,key=lambda r:(-r['multiple'],r['id']))[0]['id']
        assert roles['B']['id']==sorted(rows,key=lambda r:(-r['multiple'],r['id']))[0]['id']
        proof=read(TASK/(funding+'_ROLLING.json'));assert proof['excludes_adaptive_combinations_and_local'] and proof['no_MDD_selection']
        for p in proof['proof']:
            assert int(p['training_end'][:4])<p['year'];train=years[:p['year']-2017]
            for score in p['scores']:
                row=next(r for r in rows if r['id']==score['id']);a=row['annual']
                assert np.isclose(np.prod([1+a[y] for y in train]),score['multiple'],rtol=1e-12)
                assert sum(a[y]-bm[y]>1e-12 for y in train)==score['wins']
            q=[s for s in p['scores'] if s['wins']==len(train)]
            winner=sorted(q,key=lambda r:(-r['multiple'],r['id']))[0] if q else sorted(p['scores'],key=lambda r:(-r['wins'],-r['multiple'],r['id']))[0]
            assert winner['id']==p['chosen']
    return dict(status='PASS',new_wallets=len(index),full_wallets=full,compact_wallets=len(index)-full,daily_rows=days,simulations_run=0,
      checks=['sources and immutable P1/P2 identity','prior-close orders','15 actual tickets','confirmed cash reservations',
      'NAV bank gross pending cash holdings','stock attribution','actual concentration','annual compounding',
      'all nine feasibility then MAX multiple only; no MDD or margin rank','past-only single-family continuous rolling'])

if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
