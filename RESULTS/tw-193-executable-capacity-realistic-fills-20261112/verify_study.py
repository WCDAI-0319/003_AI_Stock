"""Independent tests on available-input clock, orders, prices, volume and cash."""
from pathlib import Path
import sys,unittest,json
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112';sys.path.insert(0,str(O));import replay_capacity as m
class Verification(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:cls.panel={k:z[k].copy() for k in ['dates','codes','volume','close','high','low']}
  cls.dates=cls.panel['dates'].astype(str);cls.codes=cls.panel['codes'].astype(str);cls.di={v:i for i,v in enumerate(cls.dates)};cls.ci={v:i for i,v in enumerate(cls.codes)}
 def test_volume_features_are_causal(self):
  volume=self.panel['volume'][:80,:5].copy();close=self.panel['close'][:80,:5].copy();p={'volume':volume,'close':close};old=m.past_volume(p);other={'volume':volume.copy(),'close':close.copy()};other['volume'][45:]=1e12;other['close'][45:]=1e8;new=m.past_volume(other);np.testing.assert_allclose(old[:46],new[:46],equal_nan=True)
 def test_official_original_raw_comparison(self):
  x=pd.read_csv(O/'official_five_case_check.csv',dtype={'code':str});self.assertEqual(len(x),5);self.assertTrue(x.volume_equal.all());self.assertTrue(x.ohlc_equal.all())
 def test_each_account_timing_prices_capacity_cash(self):
  files=sorted(L.glob('*_v2'))
  self.assertGreaterEqual(len(files),12)
  for p in files:
   if not (p/'COMPLETE.json').exists():continue
   f=pd.read_csv(p/'fills.csv.gz',dtype={'code':str},float_precision='round_trip');a=pd.read_csv(p/'daily_account.csv');z=pd.read_csv(p/'preopen_capacity.csv.gz',dtype={'code':str});case=p.name.split('_')[1];cap=m.SCENARIOS[case]
   self.assertTrue((z.preopen_submitted.fillna(0)<=z.preopen_limit.fillna(0)+1e-6).all(),p.name);g=z.groupby(['date','code']).agg(sent=('preopen_submitted','sum'),limit=('preopen_limit','max'));self.assertTrue((g.sent<=g.limit.fillna(0)+1e-6).all(),p.name)
   ix=f.date.map(self.di).to_numpy();jx=f.code.map(self.ci).to_numpy();self.assertTrue(np.all(f.price.to_numpy()<=self.panel['high'][ix,jx]+1e-7),p.name);self.assertTrue(np.all(f.price.to_numpy()>=self.panel['low'][ix,jx]-1e-7),p.name);self.assertTrue(np.all(f.quantity.to_numpy()<=f.submitted_quantity.fillna(f.quantity).to_numpy()+1e-7),p.name)
   totals=f.groupby(['date','code']).quantity.sum()
   for (day,code),q in totals.items():self.assertLessEqual(q,self.panel['volume'][self.di[day],self.ci[code]]*cap['fill']+1e-5,p.name)
   self.assertTrue(((f.side.eq('BUY') & (f.price<=f.limit_price+1e-7)) | (f.side.eq('SELL') & (f.price>=f.limit_price-1e-7))).all(),p.name);tax=np.where(f.side.eq('SELL'),f.notional*np.where(f.code.eq('0050'),.001,.003),0.);minimum=np.where(f.venue.eq('BOARD'),20.,1.);np.testing.assert_allclose(f.fee,np.maximum(minimum,f.notional*.001425)+tax,rtol=1e-10,atol=1e-5)
   if not cap['odd']:self.assertTrue(f.venue.eq('BOARD').all(),p.name)
   self.assertTrue(((f.date<'2020-10-26')&f.venue.eq('ODD_INTRADAY')).sum()==0,p.name);self.assertLessEqual(a.order_count.max(),15);self.assertGreaterEqual(a.minimum_projected_balance.min(),-1e-5);self.assertEqual(a.date.iloc[-1],'2025-12-31')
   h=pd.read_csv(p/'holdings.csv.gz',dtype={'code':str});assets=a.date.map(h.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(a.nav,assets+a.cash,rtol=1e-10,atol=1e-5)
 def test_original_receipt_preserved(self):
  d=json.loads((R/'RESULTS/c1-target-research-20261026/HISTORICAL_RESULT_original_A_strong_recycle.json').read_bytes());self.assertAlmostEqual(d['metrics']['asset_multiple'],193.0909225697817);self.assertEqual(d['id'],'c7c57a57e07f1034009d8d13')
if __name__=='__main__':unittest.main()
