import unittest,numpy as np
import deterioration as d
class Tests(unittest.TestCase):
 def panel(self):
  a=np.tile(np.arange(100.,40.,-1)[:,None],(1,4));return dict(close=a,actions=np.ones_like(a),codes=np.array(['0050','A','B','C']))
 def test_future_prices_cannot_change_preopen_signal(self):
  p=self.panel();s=d.Features(p);one=s.measure(35,np.array([0,5,4,2]),np.array([1,2,3,4]),-.04);p2=self.panel();p2['close'][35:]=1e8;p2['actions'][35:]=1e4;two=d.Features(p2).measure(35,np.array([0,5,4,2]),np.array([1,2,3,4]),-.04);self.assertEqual(one,two)
 def test_insufficient_holdings_is_unknown(self):
  z=d.Features(self.panel()).measure(35,np.array([0,5,0,0]),np.array([1,2,3,4]),-.04);self.assertIsNone(z['hold_trigger'])
 def test_adj_prices_do_not_make_split_look_like_crash(self):
  p=self.panel();p['close'][:]=100.;p['close'][20:,1:]=50.;p['actions'][20,1:]=2.;z=d.Features(p).measure(25,np.array([0,2,2,2]),np.array([1,50,50,50]),-.04);self.assertAlmostEqual(z['basket5'],0.)
 def test_two_valid_calm_days_required_and_unknown_is_not_calm(self):
  state=d.Alarm();self.assertTrue(state.step(True));self.assertTrue(state.step(None));self.assertTrue(state.step(False));self.assertFalse(state.step(False))
 def test_alarm_filters_only_buys(self):
  rows=[{'side':'BUY'},{'side':'SELL'}];self.assertEqual(d.filter_buys(rows,True),[rows[1]]);self.assertEqual(d.filter_buys(rows,False),rows)
 def test_small_basket_recovers_only_with_two_market_calm_days(self):
  state=d.Alarm();self.assertTrue(state.step(True));self.assertIsNone(d.select_signal('hold',None,None,True));self.assertTrue(state.step(d.select_signal('hold',None,False,True)));self.assertFalse(state.step(d.select_signal('hold',None,False,True)))
 def test_unknown_without_prior_alarm_remains_unknown(self):
  self.assertIsNone(d.select_signal('hold',None,False,False))
if __name__=='__main__':unittest.main()
