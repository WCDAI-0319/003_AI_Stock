"""Read persisted historical delivery only; never load a price panel or simulate."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def close(a,b):assert np.isclose(a,b,rtol=1e-11,atol=1e-6),(a,b)


def ledger(folder,cfg,bps,opening_cash=1e6,opening_nav=1e6):
    daily=pd.read_csv(folder/'daily_account.csv',float_precision='round_trip')
    orders=pd.read_csv(folder/'orders.csv.gz',dtype={'code':str},float_precision='round_trip')
    fills=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str},float_precision='round_trip')
    positions=pd.read_csv(folder/'holdings.csv.gz',dtype={'code':str},float_precision='round_trip')
    attr=pd.read_csv(folder/'stock_attribution.csv',dtype={'code':str},float_precision='round_trip')
    metrics=read(folder/'metrics.json');fingerprint=read(folder/'delivery_fingerprint.json')
    assert daily['date'].max()<'2026-01-01'
    assert fingerprint['max_orders']==cfg['max_orders']
    assert fingerprint['min_error']==cfg['execution_min_error']
    assert fingerprint['config']==cfg
    close(fingerprint['fee'],bps/10000)
    assert (daily['cash']>=-1e-7).all()
    assert int(daily['order_count'].max())<=cfg['max_orders']
    holding_value=positions.groupby('date')['value'].sum().reindex(daily['date'],fill_value=0).to_numpy()
    np.testing.assert_allclose(daily['nav'],daily['cash']+holding_value,rtol=1e-12,atol=1e-6)
    assert (orders['signal_date']<orders['date']).all()
    assert not orders.duplicated(['date','code']).any()
    previous_cash=np.r_[opening_cash,daily['cash'].to_numpy()[:-1]]
    reserve=orders.groupby('date')['reserved_cash'].sum().reindex(daily['date'],fill_value=0).to_numpy()
    assert np.all(reserve<=previous_cash+1e-6)
    merged=fills.merge(orders,on=['date','signal_date','code','side'],suffixes=('_fill','_order'),validate='one_to_one')
    assert len(merged)==len(fills)
    np.testing.assert_array_equal(merged['quantity_fill'],merged['quantity_order'])
    np.testing.assert_array_equal(merged['limit_price_fill'],merged['limit_price_order'])
    np.testing.assert_allclose(fills['fee'],fills['notional']*bps/10000,rtol=1e-12,atol=1e-7)
    buy=fills['side'].eq('BUY')
    assert (fills.loc[buy,'price']<=fills.loc[buy,'limit_price']+1e-10).all()
    assert (fills.loc[~buy,'price']>=fills.loc[~buy,'limit_price']-1e-10).all()
    cash_delta=np.where(buy,-fills['notional']-fills['fee'],fills['notional']-fills['fee'])
    changes=pd.Series(cash_delta,index=fills['date']).groupby(level=0).sum().reindex(daily['date'],fill_value=0).to_numpy()
    np.testing.assert_allclose(daily['cash'],previous_cash+changes,rtol=1e-12,atol=1e-6)
    residual=float(daily['nav'].iloc[-1]-opening_nav-attr['net_pnl'].sum())
    assert abs(residual)<1e-5,residual
    close(metrics['asset_multiple'],daily['nav'].iloc[-1]/opening_nav)
    close(metrics['fees_paid'],fills['fee'].sum())
    assert metrics['order_count']==len(orders) and metrics['trade_count']==len(fills)
    return dict(folder=str(folder.relative_to(OUT)),max_orders=int(daily['order_count'].max()),
        max_holdings=int(daily['holding_count'].max()),asset_multiple=metrics['asset_multiple'],
        attribution_residual=residual,rows=len(daily),status='PASS')


def main():
    freeze=read(OUT/'FREEZE.json');selected=read(OUT/'selected.json')
    assert freeze['selected']==selected
    for name,value in freeze['code_hashes'].items():assert sha(ROOT/name)==value,name
    rows=pd.read_csv(OUT/'trial_metrics.csv',float_precision='round_trip')
    assert len(rows)==576 and not rows['status'].eq('FAILED').any()
    design=read(OUT/'GRID.json');expected={c['id'] for c in design['candidates']}
    results=[]
    for label,cfg in selected.items():
        part=rows[rows['max_orders']==cfg['max_orders']]
        assert len(part)==144 and set(part['id'])==expected
        best=part.sort_values(['asset_multiple','id'],ascending=[False,True]).iloc[0]
        assert cfg['id']==best['id']
        for bps in [5,10,25]:
            folder=OUT/'history'/label/f'cost_{bps}bps'
            results.append(ledger(folder,cfg,bps))
            if bps==10:
                metrics=read(folder/'metrics.json')
                for key,value in metrics.items():
                    if key not in rows.columns:continue
                    if isinstance(value,(int,float)) and not isinstance(value,bool):close(value,best[key])
                    elif value is not None:assert value==best[key],key
    train=pd.read_csv(OUT/'history/rolling_training_pool.csv',float_precision='round_trip')
    assert len(train)==384
    for cap in [15,20,25,30]:
        previous=None
        for year in range(2020,2026):
            folder=OUT/'history/rolling'/f'Cap{cap}'/str(year)
            choice=read(folder/'selected_training.json');cfg=choice['config']
            pool=train[(train['max_orders']==cap)&(train['validation_year']==year)]
            best=pool.sort_values(['asset_multiple','id'],ascending=[False,True]).iloc[0]
            assert cfg['id']==best['id'] and best['training_end']<f'{year}-01-01'
            opening=dict(np.load(folder/'opening_state.npz'))
            if previous is None:
                close(opening['cash'],1e6);assert np.count_nonzero(opening['qty'])==0
            else:
                for key in ['cash','qty','marks']:np.testing.assert_array_equal(opening[key],previous[key])
            results.append(ledger(folder,cfg,10,choice['opening_cash'],choice['opening_nav']))
            previous=dict(np.load(folder/'state.npz'))
    assert read(OUT/'CONTROL_CHECK.json')['status']=='PASS'
    result=dict(status='PASS',scope='Persisted2017-2025records only,no panel read/no simulation/no2026',
        trial_cells=576,candidate_count_per_cap=144,signal_vectors=40,
        reused15=int(rows['status'].eq('REUSED_VERIFIED_15').sum()),failed=0,
        selected_cost_ledgers=12,chained_rolling_segments=24,prefix_training_rows=384,
        source_hashes_checked=len(freeze['code_hashes']),records=results)
    (OUT/'OWN_DELIVERY_VERIFICATION.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='records'}))


if __name__=='__main__':main()
