import json
from pathlib import Path
import numpy as np
import pandas as pd


def example(folder, rows=260):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    codes=np.array(['0050','1101','1102','1103','1104','1105','1106','1107'])
    dates=pd.bdate_range('2023-01-02',periods=rows).strftime('%Y-%m-%d').to_numpy(dtype=str)
    t=np.arange(rows)[:,None];slopes=np.array([.0005,.0012,.0014,.0016,.0018,.0020,.0022,.0024])
    close=(30+np.arange(len(codes))*5)[None,:]*np.exp(t*slopes[None,:])
    shape=close.shape
    eligible=np.ones(shape,bool);eligible[:,0]=False
    fields=dict(dates=dates,codes=codes,close=close,open=close,high=close*1.01,low=close*.99,
        volume=np.full(shape,2e6),actions=np.ones(shape),eligible=eligible,
        revenue_yoy_pct=np.full(shape,20.),prior_revenue_yoy_pct=np.full(shape,10.),
        revenue_age_days=np.full(shape,20.),revenue_available_at=np.repeat((pd.to_datetime(dates)-pd.Timedelta(days=20)).strftime('%Y-%m-%d').to_numpy(dtype=str)[:,None],len(codes),axis=1))
    market=folder/'market.npz';np.savez_compressed(market,**fields)
    future=pd.bdate_range(pd.Timestamp(str(dates[-1]))+pd.Timedelta(days=1),periods=3).strftime('%Y-%m-%d').tolist()
    account=dict(schema='strategy160.account.v1',dataset_type='SYNTHETIC',signal_date=dates[-1],order_date=future[0],
        price_basis='RAW_UNADJUSTED',volume_unit='SHARES',bank_cash='1000000',positions={},
        trade_obligations=[],dividend_claims=[],pending_positions={},calendar=list(dates)+future,actions_today=[])
    (folder/'account.json').write_text(json.dumps(account,ensure_ascii=False,indent=2)+'\n')
    return fields,account
