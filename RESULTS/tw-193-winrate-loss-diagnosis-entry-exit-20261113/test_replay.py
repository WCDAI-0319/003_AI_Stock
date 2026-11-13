import unittest
import numpy as np
from replay import Features,OverlayPlanner
class Fake:
 policy={}
 def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
  self.weights=np.asarray(weights);return [{'side':'BUY','index':1,'code':'2330','quantity':3},{'side':'SELL','index':1,'code':'2330','quantity':1}]
class T(unittest.TestCase):
 def test_causal_and_unknown(self):
  n=30;c=np.empty((n,2));c[:,0]=np.linspace(100,70,n);c[:,1]=np.linspace(100,130,n);v=np.ones_like(c);a=np.ones_like(c);p={'codes':['0050','2330'],'close':c,'volume':v,'actions':a};f=Features(p);self.assertTrue(f.entry[25,1]);c[25:,1]=1;g=Features(p);self.assertEqual(f.entry[25,1],g.entry[25,1]);a[10,1]=2;self.assertFalse(Features(p).known[25,1])
 def test_first_only_and_sell_preserved(self):
  f=object.__new__(Features);f.entry=np.array([[False,True]]);f.exit=np.array([[False,False]]);f.known=np.ones((1,2),bool);base=Fake();o=OverlayPlanner(base,f,'E');o.axis={'d':0};r=o.plan([0,0],[1,1],100,[0,.5],0,{},4,100,'d');self.assertEqual([x['side'] for x in r],['SELL']);r=o.plan([0,.5],[1,1],100,[0,.5],0,{},4,100,'d');self.assertEqual(len(r),2)
 def test_breakdown_exit_is_prior_close_only(self):
  c=np.full((30,2),100.);c[24,1]=90.;p={'codes':['0050','2330'],'close':c,'volume':np.ones_like(c),'actions':np.ones_like(c)};f=Features(p);self.assertTrue(f.exit[25,1]);self.assertFalse(f.exit[25,0]);c[25:,1]=200.;self.assertTrue(Features(p).exit[25,1])
  base=Fake();o=OverlayPlanner(base,f,'X');o.axis={'d':25};o.plan([0,10],[1,1],100,[0,.5],0,{},4,100,'d');self.assertEqual(base.weights[1],0.)
if __name__=='__main__':unittest.main()
