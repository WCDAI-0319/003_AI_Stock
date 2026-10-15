"""P2 published receipt and independent account/annual checks; no simulations."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.pycache_prefix=str(ROOT/'DATA/local/pycache');sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha,verify_calculation_sources
TASK=ROOT/'RESULTS/c1-p2-annual-alpha-20261015'

def verify():
    verify_calculation_sources();index=read(TASK/'LEDGER_INDEX.json');full=0;days=0
    for row in index:
        folder=ROOT/row['folder'];assert folder.resolve().is_relative_to(TASK.resolve())
        for name,value in row['files'].items():assert sha(folder/name)==value,(folder,name)
        receipt=read(folder/'receipt.json');fp=receipt['fingerprint']
        for name,value in fp['sources'].items():assert sha(ROOT/name)==value,name
        d=pd.read_csv(folder/'daily_account.csv');days+=len(d)
        assert d.date.is_monotonic_increasing and d.date.is_unique
        assert np.isfinite(d.nav).all() and (d.nav>0).all()
        assert (d.order_count<=15).all() and d.minimum_projected_balance.min()>=-1e-5
        assert np.allclose(d.cash,d.bank_cash+d.receivables-d.payables,rtol=1e-10,atol=1e-5)
        assert (d.planned_buy_commitment<=d.confirmed_buying_power_preopen+1e-5).all()
        assert np.allclose(d.planned_buy_commitment,d.primary_buy_reservation+d.parking_buy_reservation,rtol=1e-10,atol=1e-5)
        assert np.isclose(d.nav.iloc[-1]/1e6,receipt['multiple'],rtol=1e-12)
        a=read(folder/'annual_returns.json');assert np.isclose(np.prod([1+v for v in a.values()]),receipt['multiple'],rtol=1e-12)
        nav=np.r_[1e6,d.nav.to_numpy()];mdd=float((nav/np.maximum.accumulate(nav)-1).min())
        assert np.isclose(mdd,receipt['metrics']['max_drawdown'],atol=1e-12)
        if row['period']=='historical':assert d.date.max()<'2026-01-01' and len(d)==2194
        else:assert d.date.min()>='2026-01-01' and d.date.max()=='2026-10-12' and len(d)==186
        if not row['full']:continue
        full+=1;o=pd.read_csv(folder/'orders.csv.gz');h=pd.read_csv(folder/'holdings.csv.gz')
        assert (o.signal_date<o.date).all() and o.groupby('date').size().max()<=15
        assert len(o)==int(d.order_count.sum())
        buy=o[o.side=='BUY'].groupby('date').reserved_cash.sum();available=d.set_index('date').confirmed_buying_power_preopen
        assert (buy<=available.reindex(buy.index)+1e-5).all()
        held=h.groupby('date').value.sum().reindex(d.date,fill_value=0).to_numpy()
        assert np.allclose(d.cash.to_numpy()+held,d.nav.to_numpy(),rtol=1e-10,atol=1e-5)
        assert (h.quantity>=0).all()
        peak=h.groupby('date').weight.max().reindex(d.date,fill_value=0).to_numpy()
        assert np.allclose(peak,d.concentration.to_numpy(),atol=1e-12)
        pnl=pd.read_csv(folder/'stock_attribution.csv').net_pnl.sum()
        assert np.isclose(pnl,d.nav.iloc[-1]-1e6,rtol=1e-10,atol=1e-5)
        settled=pd.read_csv(folder/'settlements.csv');assert np.isclose(1e6+settled.net_cash_flow.sum(),d.bank_cash.iloc[-1],rtol=1e-10,atol=1e-5)
        pending=read(folder/'pending_obligations.json')
        for k,column in [('receivable','receivables'),('payable','payables')]:assert np.isclose(sum(x[k] for x in pending.values()),d[column].iloc[-1],atol=1e-5)
    assert len(index)==89 and full==14
    selection=read(TASK/'HISTORICAL_SELECTION.json');search=read(TASK/'SEARCH.json');benchmark=selection['benchmark'];years=[str(y) for y in range(2017,2026)]
    for funding,s in selection['selection'].items():
        candidates=[r for r in search if r['funding']==funding]
        feasible=[]
        for r in candidates:
            annual=read(ROOT/r['folder']/'annual_returns.json')
            ex=[annual[y]-benchmark[y] for y in years]
            assert np.allclose(ex,r['excess'],atol=1e-12)
            assert sum(x>1e-12 for x in ex)==r['wins']
            if all(x>1e-12 for x in ex):feasible.append(r)
        assert s['A']['id']==max(feasible,key=lambda r:r['multiple'])['id']
        assert s['B']['id']==max(candidates,key=lambda r:r['multiple'])['id']
    coarse=read(TASK/'COARSE_ONLY_ROLLING.json')
    for funding,evidence in coarse['evidence'].items():
        assert evidence['excludes_adaptive_refinement'] and evidence['excludes_adaptive_combinations']
        for p in evidence['proof']:assert int(p['training_end'][:4])<p['year']
    return dict(status='PASS',new_wallets=len(index),full_wallets=full,compact_wallets=len(index)-full,daily_rows=days,simulations_run=0,
      checks=['source hashes','prior-close orders','15 actual tickets','confirmed reservations without planned sale funding',
      'NAV cash holdings','gross settlement/pending balances','stock attribution','actual concentration','annual compounding',
      'independent nine-year feasibility and A/B maxima','coarse-only rolling chronology'])

if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
