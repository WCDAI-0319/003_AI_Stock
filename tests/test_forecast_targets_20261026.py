import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from forecast_targets_20261026 import forecast_targets


class ForecastTargetTests(unittest.TestCase):
    def fixture(self):
        import signals_cash
        shape=(4,6);one=np.ones(shape)
        p=dict(close=one*10,volume=one*1e6,eligible=one.astype(bool),codes=np.array(['0050','1','2','3','4','5']))
        f=dict(index=one*10,vol=one*.1,liquidity=one*np.arange(6,0,-1)[None,:]*30e6,
               shock=np.zeros(shape,bool),coverage60=one.astype(bool),ma60=one*9,
               market_on_by_trend={60:np.ones(4,bool)},revenue_available=np.zeros(shape,bool),revenue_confirmed=np.zeros(shape,bool))
        for k in (10,20,60):f['mom'+str(k)]=one*.1
        c=signals_cash.config(family='mixture',n=3,period=1,revenue='i1_i2',lookback=60,
             trend=60,market_trend=60,universe=3,lifecycle='buffer3_fixed',weighting='score',weight_power=.75)
        return p,f,c
    def test_financial_population_includes_below_liquidity_pool(self):
        p,f,c=self.fixture();scores=np.tile(np.arange(6,dtype=float),(4,1));scores[:,0]=np.nan
        w,used=forecast_targets(p,f,c,scores,np.ones(4,bool));self.assertTrue(used.all())
        pct=np.arange(1,4)/5;score=(.5+pct)**1.3*((1+1.5*(pct-.5))/(.5+pct))**1.2
        expected=np.exp(np.clip((score-score.mean())/score.std()*.75,-2,2));expected/=expected.sum()
        np.testing.assert_allclose(w[:,1:4],np.tile(expected,(4,1)));self.assertTrue((w[:,4:]==0).all())
        scores[:,5]=np.nan
        with self.assertRaises(ValueError):forecast_targets(p,f,c,scores,np.ones(4,bool))
    def test_no_model_own_carry_and_active_then_unavailable(self):
        import signals_cash
        p,f,c=self.fixture();c.update(n=1,revenue='none',weighting='equal');scores=np.zeros((4,6));scores[0,2]=10
        old=signals_cash.targets(p,f,c);same,used=forecast_targets(p,f,c,scores,np.zeros(4,bool));np.testing.assert_array_equal(old,same)
        w,used=forecast_targets(p,f,c,scores,np.array([True,False,False,False]))
        self.assertTrue((w[:,2]>0).all());self.assertTrue((old[:,1]>0).all());self.assertTrue((w[:,1]==0).all())


if __name__=='__main__':unittest.main()
