"""Independent fee, position, cash, data identity and capacity checks."""
from pathlib import Path
from decimal import Decimal,ROUND_FLOOR,ROUND_CEILING
import unittest,json,hashlib
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-validation-and-trade-quality-20261112'
class Verification(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:cls.dates=z['dates'].astype(str);cls.codes=z['codes'].astype(str);cls.volume=z['volume'].copy()
  cls.di={x:i for i,x in enumerate(cls.dates)};cls.ci={x:i for i,x in enumerate(cls.codes)}
 def test_sources_and_current_account_identity(self):
  ref=json.loads((R/'RESULTS/c1-target-research-20261026/HISTORICAL_RESULT_original_A_strong_recycle.json').read_bytes());self.assertEqual(hashlib.sha256((R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz').read_bytes()).hexdigest(),ref['fingerprint']['inputs']['historical_panel']);self.assertEqual(self.dates[-1],'2025-12-31')
  for name in ['base','A2','E1','benchmark']:
   x=json.loads((O/(name+'_OHLC_fractional.json')).read_bytes());self.assertEqual(x['fingerprint']['sources'],ref['fingerprint']['inputs']);self.assertEqual(x['fingerprint']['fee_rate'],.001425)
 def test_fee_recalculation_in_each_scenario(self):
  for name in ['base','A2','E1','benchmark']:
   for mode in ['fractional','floor','ceil']:
    p=L/(name+'_OHLC_'+mode);f=pd.read_csv(p/'fills.csv.gz',dtype={'code':str},float_precision='round_trip')
    def rounder(v):return float(v) if mode=='fractional' else float(v.to_integral_value(rounding=ROUND_FLOOR if mode=='floor' else ROUND_CEILING))
    for x in f.itertuples(index=False):
     gross=Decimal(str(x.notional));commission=max(20 if x.venue=='BOARD' else 1,rounder(gross*Decimal('0.001425')));tax=rounder(gross*(Decimal('0.001') if x.code=='0050' else Decimal('0.003'))) if x.side=='SELL' else 0
     self.assertAlmostEqual(x.fee,commission+tax,places=6)
 def test_account_cash_position_attribution(self):
  for name in ['base','A2','E1','benchmark']:
   p=L/(name+'_OHLC_fractional');d=pd.read_csv(p/'daily_account.csv');h=pd.read_csv(p/'holdings.csv.gz');s=h.groupby('date').value.sum();value=d.date.map(s).fillna(0).to_numpy();np.testing.assert_allclose(d.nav,value+d.cash,rtol=1e-10,atol=1e-5);self.assertGreaterEqual(d.minimum_projected_balance.min(),-1e-5);self.assertLessEqual(d.order_count.max(),15);r=json.loads((p/'episode_reconciliation.json').read_bytes());self.assertLess(r['max_daily_units_abs_diff'],1e-5);self.assertLess(r['max_stock_pnl_abs_diff'],1e-4)
 def test_capacity_all_fills_never_exceed_daily_limit(self):
  for name in ['base','A2','E1']:
   for cap in [5,10]:
    p=L/(name+'_OHLC_fractional_cap'+str(cap));f=pd.read_csv(p/'fills.csv.gz',dtype={'code':str},float_precision='round_trip');g=f.groupby(['date','code']).quantity.sum()
    for (date,code),qty in g.items():self.assertLessEqual(qty,self.volume[self.di[date],self.ci[code]]*cap/100+1e-6)
 def test_export_schema_and_annual_consistency(self):
  x=pd.read_csv(O/'standardized_nav.csv.gz');self.assertEqual(list(x.columns),['DATE','NAV','return','currency','cost_basis','account_id','source']);self.assertEqual(set(x.currency),{'TWD'});self.assertTrue(x.DATE.lt('2026-01-01').all());self.assertEqual(len(x),4*2194)
  for name in ['base','A2','E1','benchmark']:
   a=x[x.account_id.eq(name+'_OHLC_fractional')];m=json.loads((O/(name+'_OHLC_fractional.json')).read_bytes());self.assertAlmostEqual(a.NAV.iloc[-1]/1e6,m['metrics']['asset_multiple'],places=9)
if __name__=='__main__':unittest.main()
