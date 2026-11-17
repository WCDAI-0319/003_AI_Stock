import unittest,numpy as np
from selection_core import Core
class Tracker:
 def __init__(self):self.open={}
class SelectionTests(unittest.TestCase):
 def build(self,entry='R'):
  n=100;index=np.full((n,2),100.);f=dict(index=index,ma20=np.full_like(index,95.),ma60=np.full_like(index,90.),r20=np.tile([.05,.1],(n,1)));p=dict(codes=np.array(['0050','2330']),dates=np.array(['2020-%03d'%x for x in range(n)]),eligible=np.ones_like(index,bool),close=index.copy());q=Tracker();score=np.tile([np.nan,.95],(n,1));market=np.ones(n,int);c=Core(p,f,q,entry,.9,1,score,market,np.full(n,.7),np.full(n,.1));return c,q
 def test_selection_requires_confirmation_and_actual_fill(self):
  c,q=self.build();self.assertEqual(c.decide(81,None,1e6,{})[0].sum(),0);self.assertEqual(c.state[1],1);self.assertGreater(c.decide(82,None,1e6,{})[0][1],0);self.assertEqual(c.state[1],2);c.decide(83,None,1e6,{});self.assertEqual(c.state[1],2)
 def test_market_recovery_changes_hold_targets_without_fake_new_cash(self):
  c,q=self.build('S');q.open[1]={'qty':100};c.state[1]=3;c.market[80]=0;a=c.decide(81,None,1e6,{})[0][1];c.market[81]=1;b=c.decide(82,None,1e6,{})[0][1];self.assertAlmostEqual(a,1/30);self.assertAlmostEqual(b,1/15)
 def test_undelivered_residue_is_not_a_closed_episode(self):
  c,q=self.build();c.state[1]=4;q.open[1]={'qty':.5};c.decide(81,None,1e6,{});self.assertEqual(c.state[1],4)
 def test_exit_confirmation_starts_with_new_actual_episode(self):
  c,q=self.build();c.state[1]=2;c.bad[1]=2;q.open[1]={'qty':100};c.f['ma60'][80,1]=110
  c.decide(81,None,1e6,{});self.assertEqual(c.state[1],3);self.assertEqual(c.bad[1],1)
  c.f['ma60'][81,1]=110;c.decide(82,None,1e6,{});self.assertEqual(c.state[1],4)
 def test_subshare_recovery_reserves_its_future_slot(self):
  n=100;index=np.full((n,17),100.);f=dict(index=index,ma20=index*.95,ma60=index*.9,r20=np.tile([.05]+[.1]*16,(n,1)));p=dict(codes=np.array(['0050']+[str(2000+i) for i in range(16)]),dates=np.array(['2020-%03d'%x for x in range(n)]),eligible=np.ones_like(index,bool),close=index.copy());q=Tracker();q.open={i:{'qty':10 if i<15 else .5} for i in range(1,16)};c=Core(p,f,q,'R',.9,1,np.full_like(index,.95),np.ones(n,int),np.full(n,.7),np.full(n,.1));c.state[1:16]=3;c.state[16]=2
  w=c.decide(81,None,1e6,{})[0];self.assertLessEqual(w.sum(),1+1e-9);self.assertGreater(w[15],0);self.assertEqual(w[16],0)
if __name__=='__main__':unittest.main()
