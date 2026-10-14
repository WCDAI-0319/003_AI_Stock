import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

class SignalTests(unittest.TestCase):
    def module(self):
        try:
            import signals
            return signals
        except ModuleNotFoundError:
            self.fail('Causal shared signal generator missing')

    def panel(self):
        c = np.tile(np.linspace(20,40,180)[:,None], (1,5))
        return dict(close=c, volume=np.ones_like(c)*1e7, actions=np.ones_like(c),
                    eligible=np.ones_like(c,dtype=bool), codes=np.array(['0050','1101','1102','1103','1104']))

    def test_future_quotes_do_not_change_earlier_targets(self):
        s=self.module(); p=self.panel(); f=s.features(p)
        cfg=dict(lookback=60,n=20,kind='momentum',floor=.4,exposure=.95)
        w=s.targets(p,f,cfg)
        p['close'][160:]*=4
        w2=s.targets(p,s.features(p),cfg)
        np.testing.assert_equal(w[:160],w2[:160])

    def test_event_adjustment_not_retroactive(self):
        s=self.module(); p=self.panel(); f=s.features(p)
        p['close'][150:,2]/=2; p['actions'][150,2]=2
        f2=s.features(p)
        np.testing.assert_allclose(f['index'][:,2], f2['index'][:,2])

    def test_causal_universe_and_target_cap(self):
        s=self.module(); p=self.panel(); p['eligible'][:,2]=False
        w=s.targets(p,s.features(p),dict(lookback=60,n=20,kind='momentum',floor=.4,exposure=.95))
        self.assertEqual(w[:,2].sum(),0)
        self.assertLessEqual(w.max(),.05+1e-9)

    def test_long_suspension_cannot_gain_low_volatility_rank(self):
        s=self.module(); p=self.panel(); p['close'][70:150,2]=np.nan
        w=s.targets(p,s.features(p),dict(lookback=120,n=20,kind='lowvol',floor=.4,exposure=.95))
        self.assertEqual(w[150:180,2].sum(),0)

if __name__=='__main__': unittest.main()
