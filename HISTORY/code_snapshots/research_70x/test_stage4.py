import unittest
import numpy as np
import test_signals70 as base_tests


class Stage4Tests(unittest.TestCase):
    def module(self):
        import signals70_stage4
        return signals70_stage4

    def test_predeclared_grid_and_future_clock(self):
        s=self.module();g=s.grid();self.assertEqual(len(g),144)
        self.assertEqual(len({c['id'] for c in g}),144);self.assertEqual(len(s.rolling_core()),12)
        p=base_tests.ExtensionSignalTests().panel();cfg=g[-1]
        w=s.targets(p,s.features(p),cfg)
        p['close'][220:]*=3;p['volume'][220:]*=100;p['actions'][220:,2]*=2;p['eligible'][220:,3:]=False
        after=s.targets(p,s.features(p),cfg);np.testing.assert_array_equal(w[:220],after[:220])
        self.assertTrue((w>=0).all());self.assertTrue((w.sum(axis=1)<=1+1e-9).all())
        self.assertLessEqual(w.max(),.14+1e-9)

    def test_split_sensitive_volume_and_missing_ratio(self):
        s=self.module();p=base_tests.ExtensionSignalTests().panel();p['actions'][200,2]=2.
        p['volume'][190,3]=0.;f=s.features(p)
        self.assertFalse(f['raw_volume_clean'][200,2]);self.assertFalse(f['raw_volume_clean'][219,2])
        self.assertTrue(f['raw_volume_clean'][220,2]);self.assertFalse(np.isfinite(f['volume_ratio'][200,3]))

    def test_nine_control_target_aliases_exact_parity(self):
        s=self.module();import signals70_stage2 as prior
        p=base_tests.ExtensionSignalTests().panel();f=s.features(p)
        for cfg in s.grid():
            if cfg.get('signal_id'):
                old=prior.config(cfg['mixture'],cfg['n'],5)
                np.testing.assert_array_equal(s.targets(p,f,cfg),prior.targets(p,f,old))

    def test_rank_buffer_retains_and_drift_winner_grows(self):
        s=self.module();T,N=11,13
        p=dict(close=np.ones((T,N))*10,volume=np.ones((T,N))*10000000,
            eligible=np.ones((T,N),bool),codes=np.array(['0050']+[str(i) for i in range(1,N)]))
        f=dict(index=np.ones((T,N))*10,vol=np.ones((T,N))*.1,liquidity=np.ones((T,N))*100000000,
            shock=np.zeros((T,N),bool),coverage60=np.ones((T,N),bool),ma60=np.ones((T,N)),
            market_on=np.ones(T,bool),volume_ratio=np.ones((T,N))*2,turnover_ratio=np.ones((T,N))*2,
            raw_volume_clean=np.ones((T,N),bool))
        for k in [10,20,60]:f['mom'+str(k)]=np.tile(np.linspace(.2,.01,N),(T,1))
        # At day5 original last member slips below top8 but stays within top16.
        for k in [10,20,60]:f['mom'+str(k)][5:,8]=.001
        f['index'][1:,1]*=1.04
        fixed=s.config('m10_20_60',8,'none','rerank_fixed')
        buffered=s.config('m10_20_60',8,'none','buffer2_fixed')
        drift=s.config('m10_20_60',8,'none','buffer2_drift')
        a=s.targets(p,f,fixed);b=s.targets(p,f,buffered);c=s.targets(p,f,drift)
        self.assertEqual(a[5,8],0.);self.assertGreater(b[5,8],0.)
        self.assertGreater(c[1,1],c[0,1]);self.assertEqual(a[1,1],a[0,1])

if __name__=='__main__':unittest.main()
