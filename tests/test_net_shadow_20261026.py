import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from net_shadow_20261026 import retained_nav,net_core_shadow
from rotation_economics_20261022 import core_shadow


class NetShadowTests(unittest.TestCase):
    def test_self_financed_entry_sell_and_no_trade(self):
        fee=.0035
        self.assertAlmostEqual(retained_nav(np.array([0.,0.]),np.array([.4,.6]),fee),1/(1+fee))
        self.assertAlmostEqual(retained_nav(np.array([.4,.6]),np.array([0.,0.]),fee),1-fee)
        self.assertAlmostEqual(retained_nav(np.array([.4,.6]),np.array([.4,.6]),fee),1)
        with self.assertRaises(ValueError):retained_nav(np.array([0.]),np.array([1.1]),fee)

    def test_zero_fee_matches_original_and_one_entry_not_daily_fullfee(self):
        x=np.tile(np.arange(1.,81.)[:,None],(1,2));w=np.tile([.4,.6],(80,1))
        old=core_shadow(x,w);zero=net_core_shadow(x,w,0)
        for k in old:np.testing.assert_allclose(zero[k],old[k],rtol=1e-13,atol=1e-13,equal_nan=True)
        net=net_core_shadow(x,w,.0035);np.testing.assert_allclose(net['shadow'][1:],old['shadow'][1:]/1.0035,rtol=1e-13)

    def test_known_cash_rotation_and_future_prefix(self):
        x=np.ones((80,2));w=np.zeros((80,2));w[:10,0]=1;w[20:30,1]=1
        a=net_core_shadow(x,w,.0035)
        self.assertAlmostEqual(a['shadow'][10],1/1.0035);self.assertAlmostEqual(a['shadow'][11],.9965/1.0035)
        self.assertAlmostEqual(a['shadow'][31],(.9965/1.0035)**2)
        y=x.copy();y[50:]*=10;v=w.copy();v[50:]=[.5,.5]
        b=net_core_shadow(y,v,.0035)
        for k in ['shadow','core_ma20','shadow_r20','shadow_r60']:np.testing.assert_allclose(a[k][:50],b[k][:50],equal_nan=True)


if __name__=='__main__':unittest.main()
