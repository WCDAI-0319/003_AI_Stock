"""Independent assertions on delivered FIFO outputs and frozen ledger."""
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
D=Path(__file__).resolve().parent
L=D.parent/'c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13'
class ReconciliationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.lots=pd.read_csv(D/'entry_lots.csv.gz',dtype={'code':str})
  cls.fills=pd.read_csv(L/'fills.csv.gz',dtype={'code':str})
  cls.annual=pd.read_csv(D/'annual_distribution.csv')
  cls.sells=pd.read_csv(D/'sell_allocation.csv.gz',dtype={'code':str})
 def test_denominators_and_returns(self):
  d=self.lots;c=d[d.status=='CLOSED'];self.assertEqual(len(d),int((self.fills.side=='BUY').sum()));self.assertEqual(len(d),len(c)+int((d.status=='OPEN').sum()))
  self.assertTrue(np.allclose(d.net_return,(d.proceeds+d.marked_value)/d.entry_cost-1))
  for _,r in self.annual.iterrows():
   g=c[c.entry_year==r['year']];self.assertEqual(r['closed'],len(g));self.assertEqual(r['buy_lots'],r['closed']+r['open']+r['unmatched_lots'])
   self.assertEqual(r['closed'],sum(r[n+'_count'] for n in ('negative','0_10','10_30','30_50','50_100','100_plus')))
 def test_fees_and_proceeds_conserved(self):
  buys=self.fills[self.fills.side=='BUY'];sells=self.fills[self.fills.side=='SELL'];d=self.lots
  self.assertAlmostEqual(d.entry_cost.sum(),(buys.notional+buys.fee).sum(),places=5)
  self.assertAlmostEqual(d.proceeds.sum(),(sells.notional-sells.fee).sum(),places=5)
  self.assertAlmostEqual(d.sell_fee.sum(),sells.fee.sum(),places=5)
  self.assertTrue(np.allclose(self.sells.quantity,self.sells.allocated,rtol=0,atol=1e-6))
  m=pd.read_csv(D/'fifo_matches.csv.gz',dtype={'code':str});self.assertAlmostEqual(m.quantity.sum(),sells.quantity.sum(),places=5);self.assertAlmostEqual(m.fee.sum(),sells.fee.sum(),places=5)
  lot_proceeds=(m.gross-m.fee).groupby(m.lot_id).sum();np.testing.assert_allclose(d.set_index('lot_id').proceeds,lot_proceeds.reindex(d.lot_id,fill_value=0),rtol=1e-10,atol=1e-5)
 def test_account_pnl_and_unsettled_mark(self):
  d=self.lots;attr=pd.read_csv(L/'stock_attribution.csv',dtype={'code':str}).set_index('code').net_pnl
  pnl=(d.proceeds+d.marked_value-d.entry_cost).groupby(d.code).sum();self.assertTrue(set(pnl.index).issubset(set(attr.index)));np.testing.assert_allclose(pnl.reindex(attr.index,fill_value=0),attr,rtol=1e-10,atol=1e-5)
  h=pd.read_csv(L/'holdings.csv.gz',dtype={'code':str});final=h[h.date=='2025-12-31'].set_index('code').value
  mark=d.groupby('code').marked_value.sum();np.testing.assert_allclose(mark.reindex(final.index,fill_value=0),final,rtol=1e-10,atol=1e-5)
 def test_corporate_actions_are_model_not_certified(self):
  d=self.lots;self.assertGreater((d.synthetic_action_days>0).sum(),0)
  self.assertEqual(int(d.loc[d.lot_id==55,'synthetic_action_days'].iloc[0]),1)
  self.assertAlmostEqual(float(d.loc[d.lot_id==55,'net_return'].iloc[0]),0.018997,places=5)
  self.assertEqual(self.annual.rights_certification_unknown.sum(),len(d))
if __name__=='__main__':unittest.main()
