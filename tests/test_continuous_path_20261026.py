import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from continuous_path_20261026 import information_discreteness,continuity_filter,path_targets


class ContinuousPathTests(unittest.TestCase):
    def paths(self):
        smooth=np.ones(6)*.02;discrete=np.r_[np.ones(5)*-.01,(1.02**6)/(.99**5)-1]
        return np.vstack([np.ones(2),np.cumprod(1+np.c_[smooth,discrete],axis=0)])
    def test_same_gain_different_sign_path_and_zero_day_convention(self):
        x=self.paths();np.testing.assert_allclose(x[-1,0],x[-1,1]);v=information_discreteness(x,np.ones_like(x,bool),6)
        np.testing.assert_allclose(v[-1],[-1,4/6]);z=np.array([[1.],[1.],[1.],[2.]])
        self.assertAlmostEqual(information_discreteness(z,np.ones_like(z,bool),3)[-1,0],-1/3)
    def test_missing_actual_observation_and_causal_prefix(self):
        x=self.paths();s=np.ones_like(x,bool);s[3,1]=False
        v=information_discreteness(x,s,6);self.assertTrue(np.isnan(v[-1,1]));self.assertEqual(v[-1,0],-1)
        np.testing.assert_allclose(information_discreteness(x,s,3)[:5],information_discreteness(x[:5],s[:5],3),equal_nan=True)
    def test_unknown_entire_eligible_set_bypass(self):
        w,a=continuity_filter([True,True,False],[-.2,np.nan,np.nan]);self.assertFalse(a);np.testing.assert_array_equal(w,[True,True,False])
        w,a=continuity_filter([True,True,False],[-.2,0,np.nan]);self.assertTrue(a);np.testing.assert_array_equal(w,[True,False,False])
    def test_actual_seam_filters_before_rank_and_bypasses_unknown_day(self):
        shape=(3,3);ones=np.ones(shape)
        panel=dict(close=ones*10,volume=ones*1e6,eligible=ones.astype(bool),codes=np.array(['0050','A','B']))
        f=dict(index=ones*10,vol=ones*.1,liquidity=ones*30e6,shock=np.zeros(shape,bool),coverage60=ones.astype(bool),ma60=ones*9,market_on_by_trend={60:np.ones(3,bool)})
        for k in [10,20,60]:f['mom'+str(k)]=np.tile([.1,.1,.2],(3,1))
        cfg=dict(family='mixture',mixture='m10_20_60',n=1,period=1,lookback=60,trend=60,market_trend=60,revenue='none',lifecycle='rerank',weighting='equal')
        ids=np.tile([np.nan,-.2,.2],(3,1));ids[1,2]=np.nan
        weights,active,removed=path_targets(panel,f,cfg,ids)
        np.testing.assert_array_equal(active,[True,False,True]);np.testing.assert_array_equal(removed,[1,0,1]);self.assertGreater(weights[0,1],0);self.assertGreater(weights[1,2],0)


if __name__=='__main__':unittest.main()
