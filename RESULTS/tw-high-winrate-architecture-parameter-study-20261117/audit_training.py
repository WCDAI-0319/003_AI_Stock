from pathlib import Path
import json,hashlib
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local'/O.name
manifest=json.loads((O/'training_accounts.json').read_text(encoding='utf-8'));out=[]
for name,identity in manifest.items():
 p=L/name;assert hashlib.sha256((p/'result.pkl').read_bytes()).hexdigest()==identity['result_sha256']
 d=pd.read_csv(p/'daily_account.csv');h=pd.read_csv(p/'holdings.csv.gz',dtype={'code':str});f=pd.read_csv(p/'fills.csv.gz',dtype={'code':str});orders=pd.read_csv(p/'orders.csv.gz')
 assert len(d)==1224 and d.date.iloc[-1]<='2021-12-31';assert (orders.signal_date<orders.date).all()
 assets=d.date.map(h.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(d.nav,d.cash+assets,rtol=1e-10,atol=1e-4)
 fees=np.maximum(np.where(f.venue.eq('BOARD'),20.,1.),f.notional*.001425)+np.where(f.side.eq('SELL'),f.notional*np.where(f.code.eq('0050'),.001,.003),0)
 np.testing.assert_allclose(f.fee,fees,rtol=1e-10,atol=1e-4)
 signed=np.where(f.side.eq('BUY'),-f.notional-f.fee,f.notional-f.fee);flow=pd.Series(signed,index=f.date).groupby(level=0).sum();cash=1e6+d.date.map(flow).fillna(0).cumsum();np.testing.assert_allclose(d.cash,cash,rtol=1e-10,atol=1e-4)
 assert d.minimum_projected_balance.min()>=-1e-5
 sizing=pd.read_csv(p/'sizing_daily.csv.gz');ep=pd.read_csv(p/'own_completed_episodes.csv.gz')
 for row in sizing.itertuples(index=False):
  known=ep[ep.day<row.date];assert len(known)==row.closed
  loss=known.loss.max() if len(known) and known.loss.max()>0 else None
  if loss is not None:assert abs(row.loss-loss)<1e-12
  assert row.status==('READY' if len(known)>=20 and loss is not None else 'WARMUP')
 out.append(dict(account=name,rows=len(d),NAV_FEES_CASH_SIGNAL_T2=True,own_prior_completed_loss_verified=True,result_sha256=identity['result_sha256']))
(O/'TRAINING_ACCOUNT_AUDIT.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n');print('TRAIN ACCOUNT AUDIT PASS',len(out))
