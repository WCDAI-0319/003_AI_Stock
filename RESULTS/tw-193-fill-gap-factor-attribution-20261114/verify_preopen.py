from pathlib import Path
import numpy as np,pandas as pd
R=Path('.'); L=R/'DATA/local/tw-193-fill-gap-factor-attribution-20261114'; B=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112'
with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z:
 dates=z['dates'].astype(str); codes=z['codes'].astype(str); volume=z['volume'].copy(); close=z['close'].copy()
di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)}
valid=np.isfinite(volume)&(volume>0)&np.isfinite(close)&(close>0);avg=pd.DataFrame(np.where(valid,volume,np.nan)).rolling(20,min_periods=15).mean().shift(1).to_numpy().copy();avg[1:]=np.where(valid[:-1],avg[1:],np.nan);avg[0]=np.nan
paths=[L/'factor_010_slots15_v2',L/'factor_011_slots15_v2',L/'factor_110_slots15_v2',B/'subshare_M_slots15_v2']
for p in paths:
 a=pd.read_csv(p/'preopen_capacity.csv.gz',dtype={'code':str});ix=a.date.map(di).to_numpy();jx=a.code.map(ci).to_numpy();np.testing.assert_allclose(a.prior20_avg_volume,avg[ix,jx],equal_nan=True,rtol=1e-12);assert (a.preopen_submitted<=np.floor(a.prior20_avg_volume.fillna(0)*.05)+1e-8).all();print(p.name,'preopen prior-only PASS',len(a))
a=pd.read_csv(B/'subshare_plain_slots15_v2/fills.csv.gz');b=pd.read_csv(L/'factor_000_slots15_v2/fills.csv.gz');cols=['date','code','side','venue','quantity','price','fee'];pd.testing.assert_frame_equal(a[cols],b[cols],check_dtype=False);pd.testing.assert_frame_equal(pd.read_csv(B/'subshare_plain_slots15_v2/daily_account.csv'),pd.read_csv(L/'factor_000_slots15_v2/daily_account.csv'),check_dtype=False);print('000 independent engine equivalence PASS')
