import unittest,numpy as np
from independent_core import Core
class Tracker:
 def __init__(self):self.open={}
class CoreTests(unittest.TestCase):
 def build(self):
  x=np.full((30,2),100.);x[:20,1]=110.;x[21:,1]=101.
  f=dict(index=x,ma20=np.full_like(x,98.),ma60=np.full_like(x,95.),r20=np.tile([.05,.1],(30,1)))
  q=Tracker();c=Core(dict(codes=np.array(['0050','2330']),eligible=np.ones_like(x,bool)),f,q,'A',.05,3);return c,q,f
 def test_confirmation_requires_a_later_close_and_real_hold(self):
  c,q,f=self.build();w,_,_=c.decide(21,None,1e6,{});self.assertEqual(w.sum(),0);self.assertEqual(c.state[1],1)
  w,_,_=c.decide(22,None,1e6,{});self.assertGreater(w[1],0);self.assertEqual(c.state[1],2)
  c.decide(23,None,1e6,{});self.assertEqual(c.state[1],2)
  q.open[1]={'qty':100};c.decide(24,None,1e6,{});self.assertEqual(c.state[1],3)
 def test_future_values_do_not_change_decision(self):
  c,q,f=self.build();a=c.decide(21,None,1e6,{})[0];d,_,ff=self.build();ff['index'][21:]=999;np.testing.assert_array_equal(a,d.decide(21,None,1e6,{})[0])
 def test_failed_exit_keeps_exiting_and_does_not_fake_cooldown(self):
  c,q,f=self.build();q.open[1]={'qty':.5};c.state[1]=4;c.decide(24,None,1e6,{});self.assertEqual(c.state[1],4)
  q.open.clear();c.decide(24,None,1e6,{});self.assertEqual(c.state[1],5);self.assertEqual(c.until[1],27)
if __name__=='__main__':unittest.main()
