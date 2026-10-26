import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from monthly_component_20261026 import monthly_component_signal,component_availability


class ComponentTests(unittest.TestCase):
    def fixture(self):
        d=np.array(['2020-12-30','2020-12-31','2021-01-04','2021-01-05','2021-01-29','2021-02-01','2021-02-26','2021-03-01'])
        c=list(d)+['2021-03-02'];o=np.ones((len(d),2))*10;close=o.copy()
        close[2]=[9,11];close[3]=[10,10.2];close[4]=[10.5,10];close[5]=[20,10]
        return d,o,close,np.ones(o.shape,bool),c
    def test_negative_prior_completed_month_and_no_current_spike(self):
        d,o,p,seen,c=self.fixture();s,m,a=monthly_component_signal(d,o,p,seen,c)
        self.assertEqual(m[4],'2021-01');self.assertEqual(m[5],'2021-01')
        np.testing.assert_allclose(s[4],-np.log([.9*1.05,1.1*1.02]));np.testing.assert_allclose(s[4],s[5])
        self.assertAlmostEqual(s[6,0],-np.log(2))
    def test_observed_zero_valid_negative_score_not_floored(self):
        d,o,p,seen,c=self.fixture();p[:]=o;s,_,_=monthly_component_signal(d,o,p,seen,c)
        np.testing.assert_array_equal(s[4],0);p[2:5]*=1.1;s,_,_=monthly_component_signal(d,o,p,seen,c)
        np.testing.assert_allclose(s[4],-3*np.log(1.1));self.assertTrue((s[4]<0).all())
    def test_no_trade_missing_open_or_global_session_unknown(self):
        d,o,p,seen,c=self.fixture();seen[3,0]=False;s,_,_=monthly_component_signal(d,o,p,seen,c);self.assertTrue(np.isnan(s[4,0]));self.assertTrue(np.isfinite(s[4,1]))
        o[3,1]=0;s,_,_=monthly_component_signal(d,o,p,seen,c);self.assertTrue(np.isnan(s[4]).all())
        keep=np.arange(len(d))!=3;s,_,a=monthly_component_signal(d[keep],o[keep],p[keep],seen[keep],c);self.assertFalse(a['2021-01']['axis_complete']);self.assertTrue(np.isnan(s[3]).all())
    def test_same_calendar_prefix_and_future_prices(self):
        d,o,p,seen,c=self.fixture();full,m,_=monthly_component_signal(d,o,p,seen,c);short,sm,_=monthly_component_signal(d[:5],o[:5],p[:5],seen[:5],c)
        np.testing.assert_allclose(full[:5],short,equal_nan=True);np.testing.assert_array_equal(m[:5],sm)
        p[5:]*=99;changed,_,_=monthly_component_signal(d,o,p,seen,c);np.testing.assert_allclose(full[:5],changed[:5],equal_nan=True)
        with self.assertRaises(ValueError):monthly_component_signal(d,o,p,seen,list(d))
    def test_whole_original_pool_availability_reasons(self):
        score=np.array([[1,2],[1,np.nan],[0,0],[1,2]],float);ok=np.array([[1,1],[1,1],[1,1],[0,0]],bool)
        active,reasons=component_availability(score,ok);np.testing.assert_array_equal(active,[True,False,False,False]);np.testing.assert_array_equal(reasons,['USED','UNKNOWN','FLAT','EMPTY'])


if __name__=='__main__':unittest.main()
