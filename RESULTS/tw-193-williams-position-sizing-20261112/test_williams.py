import unittest,numpy as np
import williams as w
class Tests(unittest.TestCase):
 def test_warmup_and_asof_do_not_use_future_or_today_closes(self):
  t=w.Episodes(1);t.completed=[dict(day='2020-01-01',loss=.1)]*20
  self.assertEqual(t.stats('2020-01-01')['status'],'WARMUP');self.assertEqual(t.stats('2020-01-02')['closed'],20);self.assertAlmostEqual(t.stats('2020-01-02')['loss'],.1)
 def test_profit_or_missing_loss_cannot_divide(self):
  t=w.Episodes(1);t.completed=[dict(day='2020-01-01',loss=0.)]*25;self.assertEqual(t.stats('2020-01-02')['status'],'WARMUP')
 def test_partial_exit_and_synthetic_split_do_not_prematurely_close(self):
  t=w.Episodes(1);t.advance('2020-01-01',[1],[dict(index=0,side='BUY',quantity=10,notional=100,fee=1)]);t.advance('2020-01-02',[2],[dict(index=0,side='SELL',quantity=10,notional=40,fee=1)]);self.assertEqual(len(t.completed),0);t.advance('2020-01-03',[1],[dict(index=0,side='SELL',quantity=10,notional=40,fee=1)]);self.assertEqual(len(t.completed),1);self.assertAlmostEqual(t.completed[0]['loss'],23/101)
 def test_subshare_does_not_close_episode(self):
  t=w.Episodes(1);t.advance('2020-01-01',[1],[dict(index=0,side='BUY',quantity=1,notional=100,fee=1)]);t.advance('2020-01-02',[.5],[]);self.assertEqual(len(t.completed),0)
 def test_sizing_can_raise_one_target_and_preserves_total_and_ceiling(self):
  raw=np.array([.4,.1,0.]);marks=np.array([10.,10.,10.]);out,info=w.target_weights(raw,marks,100000.,.015,.05,1.);self.assertGreater(out[1],raw[1]);self.assertLessEqual(out.sum(),raw.sum()+1e-12);self.assertLessEqual(out.max(),raw.max()+1e-12)
 def test_bad_denominator_never_creates_unlimited_target(self):
  raw=np.array([.4,.1]);out,info=w.target_weights(raw,np.array([10.,20.]),100000.,.005,0.,1.);np.testing.assert_array_equal(out,raw);self.assertEqual(info['status'],'WARMUP')
 def test_independent_candidate_histories(self):
  a=w.Episodes(1);b=w.Episodes(1);a.completed=[dict(day='2020-01-01',loss=.25)]*20;b.completed=[dict(day='2020-01-01',loss=.1)]*20;self.assertNotEqual(a.stats('2020-01-02')['loss'],b.stats('2020-01-02')['loss'])
if __name__=='__main__':unittest.main()
