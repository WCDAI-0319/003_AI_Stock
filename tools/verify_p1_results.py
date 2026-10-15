"""Independent receipt, funding and NAV checks; never executes a stock backtest."""
from pathlib import Path
import json,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE'))
from repository_runtime import read,sha,verify_calculation_sources
TASK=ROOT/'RESULTS/c1-p1-capital-order-20261015'

def verify():
    verify_calculation_sources()
    index=read(TASK/'LEDGER_INDEX.json');full_count=0;days=0
    for item in index:
        folder=ROOT/item['folder']
        assert folder.resolve().is_relative_to(TASK.resolve())
        for name,h in item['files'].items():assert sha(folder/name)==h,(folder,name)
        receipt=read(folder/'receipt.json');fp=receipt['fingerprint']
        for name,h in fp['sources'].items():assert sha(ROOT/name.replace('\\','/'))==h,name
        d=pd.read_csv(folder/'daily_account.csv');days+=len(d)
        assert d.date.is_monotonic_increasing and d.date.is_unique
        assert np.isfinite(d.nav).all() and (d.nav>0).all()
        assert (d.order_count<=15).all() and d.minimum_projected_balance.min()>=-1e-5
        assert np.allclose(d.cash,d.bank_cash+d.receivables-d.payables,rtol=1e-10,atol=1e-5)
        assert np.allclose(d.planned_buy_commitment,d.primary_buy_reservation+d.parking_buy_reservation,rtol=1e-10,atol=1e-5)
        assert (d.planned_buy_commitment<=d.confirmed_buying_power_preopen+1e-5).all()
        assert np.isclose(d.nav.iloc[-1]/1e6,receipt['metrics']['asset_multiple'],rtol=1e-12)
        annual=read(folder/'annual_returns.json')
        assert np.isclose(np.prod([1+v for v in annual.values()]),d.nav.iloc[-1]/1e6,rtol=1e-12)
        if not item['full']:continue
        full_count+=1
        o=pd.read_csv(folder/'orders.csv.gz');h=pd.read_csv(folder/'holdings.csv.gz')
        assert (o.signal_date<o.date).all()
        assert o.groupby('date').size().max()<=15
        buy=o[o.side=='BUY'].groupby('date').reserved_cash.sum()
        avail=d.set_index('date').confirmed_buying_power_preopen
        assert (buy<=avail.reindex(buy.index)+1e-5).all()
        assert (h.quantity>=0).all()
        values=h.groupby('date').value.sum().reindex(d.date,fill_value=0).to_numpy()
        assert np.allclose(d.nav.to_numpy(),d.cash.to_numpy()+values,rtol=1e-10,atol=1e-5)
        attr=pd.read_csv(folder/'stock_attribution.csv')
        assert np.isclose(attr.net_pnl.sum(),d.nav.iloc[-1]-1e6,rtol=1e-10,atol=1e-5)
        settlements=pd.read_csv(folder/'settlements.csv')
        assert np.isclose(1e6+settlements.net_cash_flow.sum(),d.bank_cash.iloc[-1],rtol=1e-10,atol=1e-5)
        pending=read(folder/'pending_obligations.json')
        assert np.isclose(sum(v['receivable'] for v in pending.values()),d.receivables.iloc[-1],atol=1e-5)
        assert np.isclose(sum(v['payable'] for v in pending.values()),d.payables.iloc[-1],atol=1e-5)
    assert len(index)==24 and full_count==6
    # The fixed single-variable research family produces the identical schedule;
    # the subsequently built combination has no role in reported rolling choices.
    proof=read(TASK/'ROLLING_UNIVERSE_CHECK.json')
    for e in proof:
        assert int(e['training_end'][:4])<e['year']
        assert all('+' not in key for key in e['scores_predeclared_only'])
        scores=e['scores_predeclared_only']
        assert sorted(scores,key=lambda m:(-scores[m],bool(m),m))[0]==e['winner']
    for row in read(TASK/'VALIDATION.json'):
        if not row.get('full') or not row['fingerprint']['schedule']:continue
        d=pd.read_csv(ROOT/row['folder']/'daily_account.csv')
        s=read(ROOT/'MODEL/c1_execution_activation_20261014/strategies.json')['strategies'][row['funding']]
        old=pd.read_csv(ROOT/'RESULTS/c1_execution_activation_20261014/ledgers/published'/s['id']/'daily_account.csv')
        assert np.array_equal(d.loc[d.date<'2020-01-01','nav'],old.loc[old.date<'2020-01-01','nav'])
    return dict(status='PASS',wallets=len(index),full_wallets=full_count,compact_wallets=len(index)-full_count,daily_rows=days,
      checks=['source and exported bytes','actual tickets','prior signal date','preopen confirmed reservation',
      'nonnegative projected settlements','NAV holdings cash reconciliation','stock attribution','settled bank and pending gross flows',
      'annual compounded identity','rolling predeclared-universe equivalence and unchanged first3years'],
      simulations_run=0)

if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
