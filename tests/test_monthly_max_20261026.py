import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from monthly_max_20261026 import monthly_max_signal,price_eligibility,upper_decile_probe


class MonthlyMaxTests(unittest.TestCase):
    def fixture(self):
        dates=np.array(['2020-12-30','2020-12-31','2021-01-04','2021-01-05','2021-01-29','2021-02-01','2021-02-02','2021-02-26','2021-03-01'])
        calendar=list(dates)+['2021-03-02','2021-03-03']
        returns=np.array([[.01,.01],[.02,-.05],[.20,-.02],[.03,-.03],[.50,.01],[.01,.01],[.02,.01],[.01,.01]])
        index=np.vstack([np.ones(2),np.cumprod(1+returns,axis=0)])
        return dates,index,np.ones_like(index,bool),calendar
    def test_month_completed_at_last_known_session_and_no_current_month_spike(self):
        d,x,o,c=self.fixture();v,m,a=monthly_max_signal(d,x,o,c)
        self.assertEqual(m[4],'2021-01');self.assertEqual(m[5],'2021-01');self.assertEqual(m[7],'2021-02')
        np.testing.assert_allclose(v[4],[.20,-.02]);np.testing.assert_allclose(v[5],[.20,-.02]);self.assertAlmostEqual(v[7,0],.50)
    def test_missing_observation_or_global_session_is_unknown(self):
        d,x,o,c=self.fixture();o[3,1]=False;v,_,_=monthly_max_signal(d,x,o,c)
        self.assertAlmostEqual(v[4,0],.2);self.assertTrue(np.isnan(v[4,1]))
        keep=np.arange(len(d))!=3;v,_,a=monthly_max_signal(d[keep],x[keep],o[keep],c)
        self.assertTrue(np.isnan(v[3]).all());self.assertFalse(a['2021-01']['axis_complete'])
    def test_prefix_with_same_known_calendar_and_future_prices(self):
        d,x,o,c=self.fixture();a,ma,_=monthly_max_signal(d,x,o,c);b,mb,_=monthly_max_signal(d[:5],x[:5],o[:5],c)
        np.testing.assert_allclose(a[:5],b,equal_nan=True);np.testing.assert_array_equal(ma[:5],mb)
        y=x.copy();y[5:]*=100;a2,_,_=monthly_max_signal(d,y,o,c);np.testing.assert_allclose(a[:5],a2[:5],equal_nan=True)
    def test_zero_observed_return_is_valid_and_no_negative_floor(self):
        d,x,o,c=self.fixture();v,_,_=monthly_max_signal(d,x,o,c);self.assertAlmostEqual(v[4,1],-.02)
        x[3:,1]/=x[3,1]/x[2,1];v,_,_=monthly_max_signal(d,x,o,c);self.assertAlmostEqual(v[4,1],0)
    def test_missing_next_calendar_session_fails_closed(self):
        d,x,o,c=self.fixture()
        with self.assertRaises(ValueError):monthly_max_signal(d,x,o,list(d))
    def test_tied_cap_has_no_arbitrary_upper_names_and_unknown_not_zero(self):
        p=upper_decile_probe(np.ones(10)*.1,np.ones(10,bool));self.assertEqual(p['status'],'KNOWN');self.assertEqual(p['upper_mask'].sum(),0);self.assertTrue(p['boundary_tie_crosses_decile'])
        p=upper_decile_probe([.1,np.nan],[True,True]);self.assertEqual(p['status'],'UNKNOWN');self.assertFalse(p['upper_mask'].any())
    def test_eligible_support_matches_original_source_on_full_breadth_toy(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_independent_cash'));import signals_cash
        shape=(3,5);ones=np.ones(shape);codes=np.array(['0050','A','B','C','D'])
        p=dict(close=ones*10,volume=ones*1e6,eligible=ones.astype(bool),codes=codes)
        f=dict(index=ones*10,vol=ones*.1,liquidity=ones*30e6,shock=np.zeros(shape,bool),coverage60=ones.astype(bool),ma60=ones*9,market_on_by_trend={60:np.ones(3,bool)})
        for k in [10,20,60]:f['mom'+str(k)]=ones*.1
        f['shock'][:,2]=True;f['liquidity'][:,3]=1;f['mom60'][:,4]=-.1
        cfg=signals_cash.config(family='mixture',n=10,period=1,lookback=60,trend=60,market_trend=60,revenue='none',lifecycle='rerank',weighting='equal')
        mask,before=price_eligibility(p,f,cfg,signals_cash.MIXTURES[cfg['mixture']]);target=signals_cash.targets(p,f,cfg)
        np.testing.assert_array_equal(mask,target>0);self.assertTrue(before[:,2].all());self.assertFalse(mask[:,2].any());self.assertTrue(mask[:,1].all())


if __name__=='__main__':unittest.main()
