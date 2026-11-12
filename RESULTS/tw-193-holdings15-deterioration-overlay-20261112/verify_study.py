"""Audit PIT signal against own pre-open holdings, slot reservations, NAV and fees."""
from pathlib import Path
from collections import defaultdict
import sys,pickle,unittest
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local/tw-193-holdings15-deterioration-overlay-20261112';sys.path.insert(0,str(O));import deterioration as model
class Audit(unittest.TestCase):
 def test_all_candidate_ledgers(self):
  with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z:panel={k:z[k].copy() for k in ['dates','codes','close','actions','high','low','volume']}
  dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)};feature=model.Features(panel);files=sorted(L.glob('recoveryv2_*_slots15_v2'));self.assertEqual(len(files),9)
  for path in files:
   name=path.name;mode=name.split('_')[1];mode='both_trim' if '_both_trim_' in name else 'both_adjacent' if '_both_adjacent_' in name else mode;case='M' if '_M_' in name else 'plain';r=pickle.loads((path/'result.pkl').read_bytes());snap=pd.read_csv(path/'preopen_state.csv.gz',dtype={'code':str});alerts=pd.read_csv(path/'alerts.csv.gz');orders=pd.DataFrame(r['orders']);fills=pd.DataFrame(r['fills']);holds=pd.DataFrame(r['holdings']);self.assertEqual(len(alerts),len(dates)-1);snaps={day:g for day,g in snap.groupby('date')};ordered={day:g for day,g in orders.groupby('date')};held={day:g for day,g in holds.groupby('date')};fs=defaultdict(list)
   for f in r['fills']:fs[str(f['date'])].append(f)
   logs={v.date:v for v in alerts.itertuples(index=False)};q=np.zeros(len(codes));alarm=model.Alarm()
   for t,day in enumerate(dates):
    positions=set(np.flatnonzero(q>=1));s=snaps.get(day);log=logs.get(day)
    if s is not None:
     present={str(codes[j]):float(q[j]) for j in np.flatnonzero(q>1e-8)};seen={v.code:float(v.prior_units) for v in s.itertuples(index=False) if v.prior_units>1e-8};self.assertEqual(present.keys(),seen.keys(),(name,day));self.assertTrue(all(abs(present[k]-seen[k])<max(1e-5,abs(present[k])*1e-10) for k in present),(name,day))
    if log is not None:
     marks=np.full(len(codes),np.nan)
     for v in (() if s is None else s.itertuples(index=False)):marks[ci[v.code]]=v.prior_mark
     z=feature.measure(t,q,marks,-.03 if mode=='both_adjacent' else -.04)
     for field in ['hold_trigger','market_trigger']:
      stored=getattr(log,field);stored=None if pd.isna(stored) else bool(stored);self.assertEqual(stored,z[field],(name,day,field))
     for field in ['basket5','basket5_prior','breadth','breadth_weighted','market5']:
      stored=getattr(log,field);expected=z[field];self.assertTrue((pd.isna(stored) and expected is None) or (expected is not None and np.isclose(stored,expected,atol=1e-10)),(name,day,field))
     effective=model.select_signal(mode,z['hold_trigger'],z['market_trigger'],alarm.on);self.assertEqual(bool(log.alert),alarm.step(effective),(name,day));og=ordered.get(day)
     if og is not None:
      if log.alert:self.assertFalse((og.side=='BUY').any(),(name,day))
      buy={int(j) for j in og.loc[og.side.eq('BUY'),'index']};self.assertLessEqual(len(positions|buy),max(15,len(positions)),(name,day))
    q*=panel['actions'][t]
    for f in fs[day]:q[int(f['index'])]+=(1 if f['side']=='BUY' else -1)*float(f['quantity'])
    hg=held.get(day);expected={} if hg is None else {str(v.code):float(v.quantity) for v in hg.itertuples(index=False)};actual={str(codes[j]):float(q[j]) for j in np.flatnonzero(q>1e-8)};self.assertEqual(expected.keys(),actual.keys(),(name,day));self.assertTrue(all(abs(expected[k]-actual[k])<max(1e-5,abs(expected[k])*1e-10) for k in expected),(name,day))
   daily=pd.DataFrame({'date':dates,'nav':r['nav'],'cash':r['cash']});assets=daily.date.map(holds.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(daily.nav,daily.cash+assets,rtol=1e-10,atol=1e-5);self.assertGreaterEqual(min(r['minimum_projected_balance']),-1e-5)
   tax=np.where(fills.side.eq('SELL'),fills.notional*np.where(fills.code.eq('0050'),.001,.003),0.);minimum=np.where(fills.venue.eq('BOARD'),20.,1.);np.testing.assert_allclose(fills.fee,np.maximum(minimum,fills.notional*.001425)+tax,rtol=1e-10,atol=1e-4)
   ix=fills.date.map(di).to_numpy();jx=fills.code.map(ci).to_numpy();self.assertTrue((fills.price.to_numpy()<=panel['high'][ix,jx]+1e-7).all());self.assertTrue((fills.price.to_numpy()>=panel['low'][ix,jx]-1e-7).all());self.assertTrue((((fills.side=='BUY')&(fills.price<=fills.limit_price+1e-7))|((fills.side=='SELL')&(fills.price>=fills.limit_price-1e-7))).all())
   if case=='M':
    for (day,code),v in fills.groupby(['date','code']).quantity.sum().items():self.assertLessEqual(v,panel['volume'][di[day],ci[code]]*.05+1e-5)
   print(name,'PASS',flush=True)
if __name__=='__main__':unittest.main()
