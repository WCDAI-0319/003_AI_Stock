import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from monthly_forecast_20261026 import symmetric_ranks,ridge_fit,monthly_forecasts


class ForecastTests(unittest.TestCase):
    def fixture(self):
        dates=np.array(['2020-12-30','2020-12-31','2021-01-04','2021-01-29','2021-02-01','2021-02-26','2021-03-01','2021-03-31','2021-04-01'])
        calendar=list(dates)+['2021-04-02'];n=8
        index=np.exp(np.arange(len(dates))[:,None]*np.arange(1,n+1)[None,:]*.001)
        eligible=np.ones(index.shape,bool);eligible[:,0]=False
        pool=eligible.copy();pool[:,-1]=False
        features=np.zeros((*index.shape,5))
        for k in range(5):features[:,:,k]=np.arange(n)[None,:]*(k+1)
        return dates,index,np.ones_like(index,bool),features,eligible,pool,calendar
    def test_rank_ties_singletons_and_whole_set_unknown(self):
        values=np.array([[1,1,3],[1,1,1],[1,np.nan,3]],float);eligible=np.ones(values.shape,bool)
        out,known=symmetric_ranks(values,eligible)
        np.testing.assert_allclose(out[0],[-.5,-.5,1]);np.testing.assert_array_equal(out[1],0)
        self.assertFalse(known[2]);self.assertTrue(np.isnan(out[2]).all())
        a,k=symmetric_ranks([[4]],[ [True] ]);self.assertEqual(a[0,0],0)
    def test_ridge_fixed_prior_and_unpenalized_intercept(self):
        x=np.arange(30,dtype=float).reshape(6,5)/10;y=np.arange(6)/10
        beta,intercept=ridge_fit(x,y);xc=x-x.mean(0);yc=y-y.mean()
        np.testing.assert_allclose(beta,np.linalg.solve(xc.T@xc/6+np.eye(5),xc.T@yc/6))
        b,a=ridge_fit(x,y+5);np.testing.assert_allclose(b,beta);self.assertAlmostEqual(a,intercept+5)
        self.assertIsNone(ridge_fit(x[:5],y[:5]));self.assertIsNone(ridge_fit(np.ones((6,5)),y))
    def test_labels_mature_only_at_next_complete_month_close(self):
        d,x,o,f,e,p,c=self.fixture();score,active,fits,samples=monthly_forecasts(d,x,o,f,e,p,c,0)
        self.assertFalse(active[:3].any());self.assertTrue(active[3]);self.assertEqual(fits[0]['last_label_date'],'2021-01-29')
        self.assertEqual(fits[0]['n_rows'],6);self.assertTrue(np.isfinite(score[3,e[3]]).all())
        self.assertTrue(np.isfinite(score[3,-1])) # belowtop500 still in financepopulation
    def test_future_prices_cannot_change_past_model_or_score(self):
        d,x,o,f,e,p,c=self.fixture();a,act,_,_=monthly_forecasts(d,x,o,f,e,p,c,0)
        xx=x.copy();xx[4:]*=np.arange(1,9)[None,:]
        b,bct,_,_=monthly_forecasts(d,xx,o,f,e,p,c,0)
        np.testing.assert_allclose(a[:4],b[:4],equal_nan=True);np.testing.assert_array_equal(act[:4],bct[:4])
        z,zct,_,_=monthly_forecasts(d[:4],x[:4],o[:4],f[:4],e[:4],p[:4],c,0)
        np.testing.assert_allclose(a[:4],z,equal_nan=True);np.testing.assert_array_equal(act[:4],zct)
    def test_benchmark_observation_and_rank_before_label_censor(self):
        d,x,o,f,e,p,c=self.fixture();o[3,0]=False
        _,a,fit,s=monthly_forecasts(d,x,o,f,e,p,c,0);self.assertFalse(a[:5].any());self.assertEqual(s[0]['known_rows'],0)
        d,x,o,f,e,p,c=self.fixture();o[3,2]=False
        _,a,fit,s=monthly_forecasts(d,x,o,f,e,p,c,0)
        self.assertEqual(s[0]['known_rows'],5);self.assertFalse(a[3]);self.assertTrue(a[5])
        # Pool membership/feature ranks never depend on availability of that futurelabel.
        expected,_=symmetric_ranks(f[1,:,0][None,:],e[1][None,:])
        self.assertAlmostEqual(s[0]['kept_feature_sum'][0],float(expected[0,[1,3,4,5,6]].sum()))
    def test_missing_raw_predictor_skips_whole_formation_or_daily_prediction(self):
        d,x,o,f,e,p,c=self.fixture();f[1,2,3]=np.nan;f[5,3,1]=np.nan
        score,active,fits,samples=monthly_forecasts(d,x,o,f,e,p,c,0)
        self.assertEqual(samples[0]['known_rows'],0);self.assertFalse(samples[0]['features_known'])
        self.assertFalse(active[5]);self.assertTrue(fits[-1]['available']);self.assertTrue(active[6])


if __name__=='__main__':unittest.main()
