"""Boundary cases for P2 price-only signals and prior-close Controllers."""
from pathlib import Path
import sys,unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_p2_annual_20261015'))
from alpha import build_features,AlphaController,select_rows,declared_recipes

def panel(n=280):
    t=np.arange(n);close=np.column_stack([100+ t*.1,10*np.exp(t*.004),20*np.exp(t*.002)])
    return dict(close=close,actions=np.ones_like(close),volume=np.full_like(close,1e8),eligible=np.ones_like(close,dtype=bool),codes=np.array(['0050','1001','1002']),dates=np.array([str(x) for x in t]))

class AlphaTests(unittest.TestCase):
    def test_feature_and_target_prefix_ignores_future_prices(self):
        p=panel();w=np.tile([0,.7,.3],(280,1));a=build_features(p,w)
        changed={k:v.copy() for k,v in p.items()};changed['close'][250:]*=10
        changed['volume'][250:]*=10;changed['eligible'][250:]=False;changed['actions'][250:]=2.
        changed_weights=w.copy();changed_weights[250:]=[1.,0.,0.]
        b=build_features(changed,changed_weights)
        for key in a:
            np.testing.assert_allclose(a[key][:250],b[key][:250],equal_nan=True,err_msg=key)
    def test_controller_uses_t_minus_one(self):
        f=build_features(panel(),np.tile([0,.7,.3],(280,1)))
        f['index']=f['index'].copy()
        f['r60'][200,1]=-1.;f['index'][200,1]=0.
        c=AlphaController(f,['0050','1001','1002'],{'kind':'weak','threshold':0})
        w,_,_=c.decide(200,np.array([0.,.7,.3]),1e6,{})
        self.assertGreater(w[1],0.)
        w,_,_=c.decide(201,np.array([0.,.7,.3]),1e6,{})
        self.assertEqual(w[1],0.)
    def test_target_cap_excess_goes_to_etf_without_borrowing(self):
        f=build_features(panel(),np.tile([0,.7,.3],(280,1)))
        c=AlphaController(f,['0050','1001','1002'],{'kind':'cap','cap':.25})
        w,_,_=c.decide(250,np.array([0.,.7,.3]),1e6,{})
        np.testing.assert_allclose(w,[.5,.25,.25]);self.assertLessEqual(w.sum(),1.)
    def test_unknown_long_history_falls_back_to_original(self):
        f=build_features(panel(),np.tile([0,.7,.3],(280,1)))
        c=AlphaController(f,['0050','1001','1002'],{'kind':'slow','lookback':240,'n':6,'mix':1.})
        w,_,_=c.decide(50,np.array([0.,.7,.3]),1e6,{})
        np.testing.assert_array_equal(w,[0.,.7,.3])
    def test_annual_constraint_is_strict_and_all_nine_years(self):
        rows=[dict(id='equal',multiple=200,excess=[.1]*8+[0.]),dict(id='A',multiple=10,excess=[.01]*9),dict(id='B',multiple=500,excess=[.2]*8+[-.1])]
        picked=select_rows(rows)
        self.assertEqual(picked['A']['id'],'A');self.assertEqual(picked['B']['id'],'B')
        self.assertIsNone(select_rows([rows[0],rows[2]])['A'])
    def test_grid_is_finite_and_has_no_year_or_stock_exception(self):
        r=declared_recipes();self.assertEqual(len(r),20)
        self.assertTrue(all('year' not in str(x) and '1001' not in str(x) for x in r))
    def test_weak_exit_requires_three_known_recovery_confirmations(self):
        f=build_features(panel(),np.tile([0,.7,.3],(280,1)))
        f['index']=f['index'].copy();f['ma20']=f['ma20'].copy()
        f['r60'][240:244,1]=-.3;f['index'][240:244,1]=1.;f['ma20'][240,1]=2.
        f['ma20'][241:244,1]=.5;f['r20'][241:244,1]=1.
        c=AlphaController(f,['0050','1001','1002'],{'kind':'weak','threshold':-.1})
        values=[]
        for t in range(241,245):values.append(c.decide(t,np.array([0.,.7,.3]),1e6,{})[0][1])
        np.testing.assert_array_equal(values,[0.,0.,0.,.7])

