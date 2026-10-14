import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


class ExtensionSignalTests(unittest.TestCase):
    def module(self):
        import signals70
        return signals70

    def panel(self):
        rows, cols = 280, 16
        close = np.exp(np.linspace(0, .6, rows)[:, None] *
                       np.linspace(.4, 1.6, cols)[None, :]) * 20
        return dict(dates=np.arange(np.datetime64('2018-01-01'),
                    np.datetime64('2018-01-01') + np.timedelta64(rows, 'D')).astype(str),
                    codes=np.array(['0050'] + [str(1100+i) for i in range(cols-1)]),
                    close=close, open=close, high=close*1.01, low=close*.99,
                    volume=np.ones_like(close)*2e6, actions=np.ones_like(close),
                    eligible=np.ones_like(close, dtype=bool))

    def config(self, s):
        return next(c for c in s.grid() if c['family']=='multiscale_mid'
                    and c['n']==12 and c['cadence']=='weekly' and c['variant']=='default')

    def test_grid_constant_unique_and_rolling_predeclared(self):
        s=self.module(); g=s.grid()
        self.assertEqual(len(g),252)
        self.assertEqual(len({c['id'] for c in g}),252)
        self.assertEqual(len(s.rolling_core(g)),24)
        self.assertEqual({c['lookback'] for c in g if c['family']=='momentum'},
                         {10,20,40,60,120,180,240})
        self.assertTrue(all(not ({'year','stock','blacklist'} & set(c)) for c in g))

    def test_revenue_asof_freshness_and_future_values(self):
        s=self.module(); p=self.panel()
        p['revenue_yoy_pct']=np.ones_like(p['close'])*20
        p['prior_revenue_yoy_pct']=np.ones_like(p['close'])*10
        p['revenue_age_days']=np.zeros_like(p['close'])
        cfg=next(c for c in s.grid() if c['family']=='rev_i1_i2' and c['n']==12
                 and c['cadence']=='daily' and c['weighting']=='equal')
        f=s.features(p); before=s.targets(p,f,cfg)
        p['revenue_yoy_pct'][220:]=999
        p['revenue_age_days'][220:]=130
        afterf=s.features(p); after=s.targets(p,afterf,cfg)
        np.testing.assert_array_equal(before[:220],after[:220])
        self.assertFalse(afterf['revenue_available'][220:].any())
        self.assertFalse(afterf['revenue_confirmed'][220:].any())

    def test_future_all_inputs_do_not_change_earlier_targets(self):
        s=self.module(); p=self.panel(); cfg=self.config(s)
        before=s.targets(p,s.features(p),cfg)
        cutoff=220
        p['close'][cutoff:]*=3
        p['actions'][cutoff:,2]=1.05
        p['volume'][cutoff:]*=.01
        p['eligible'][cutoff:,4:]=False
        after=s.targets(p,s.features(p),cfg)
        np.testing.assert_array_equal(before[:cutoff],after[:cutoff])

    def test_synthetic_split_index_is_neutral_not_retroactive(self):
        s=self.module(); p=self.panel(); before=s.features(p)['index'].copy()
        p['close'][190:,2]/=4
        p['actions'][190,2]=4
        after=s.features(p)['index']
        np.testing.assert_allclose(before,after,rtol=1e-12)

    def test_shock_missing_zero_volume_eligibility_guards(self):
        s=self.module(); p=self.panel(); cfg=self.config(s)
        p['close'][220,2]=np.nan
        p['volume'][221,3]=0
        p['eligible'][222,4]=False
        p['close'][223:,5]*=2
        w=s.targets(p,s.features(p),cfg)
        self.assertEqual(w[220,2],0)
        self.assertEqual(w[221,3],0)
        self.assertEqual(w[222,4],0)
        self.assertEqual(w[223,5],0)
        self.assertTrue(np.all(w>=0)); self.assertTrue(np.all(w.sum(axis=1)<=1+1e-7))
        self.assertLessEqual(w.max(),1/12+1e-7)

    def test_cadence_uses_known_current_and_previous_dates(self):
        s=self.module(); dates=np.array(['2020-01-02','2020-01-03','2020-01-06',
                                        '2020-01-07','2020-02-03'])
        np.testing.assert_array_equal(s.refresh_mask(dates,'weekly'),[True,False,True,False,True])
        np.testing.assert_array_equal(s.refresh_mask(dates,'monthly'),[True,False,False,False,True])
        self.assertTrue(s.refresh_mask(dates,'daily').all())


if __name__=='__main__': unittest.main()
