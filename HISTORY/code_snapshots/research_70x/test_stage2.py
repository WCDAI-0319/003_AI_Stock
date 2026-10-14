import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_signals70 as base_tests


class Stage2Tests(unittest.TestCase):
    def module(self):
        import signals70_stage2
        return signals70_stage2

    def test_fixed_grid_and_session_cadence(self):
        s=self.module(); g=s.grid()
        self.assertEqual(len(g),262)
        self.assertEqual(len({c['id'] for c in g}),262)
        self.assertEqual(len(s.rolling_core(g)),12)
        np.testing.assert_array_equal(s.session_refresh(9,3),[1,0,0,1,0,0,1,0,0])
        self.assertEqual({c['floor'] for c in g if c['variant'].startswith('risk')},{0.,.2,.4})

    def test_future_inputs_do_not_change_past_new_targets(self):
        s=self.module(); p=base_tests.ExtensionSignalTests().panel()
        cfg=next(c for c in s.grid() if c['mixture']=='m5_10_20' and c['n']==9
                 and c['period']==3 and c['variant']=='default')
        w=s.targets(p,s.features(p),cfg)
        p['close'][220:]*=4;p['actions'][220:,3]*=1.2
        p['volume'][220:]*=.001;p['eligible'][220:,4:]=False
        after=s.targets(p,s.features(p),cfg)
        np.testing.assert_array_equal(w[:220],after[:220])
        self.assertTrue((w>=0).all());self.assertTrue((w.sum(axis=1)<=1+1e-9).all())

    def test_previous_stage_routes_unchanged(self):
        s=self.module();p=base_tests.ExtensionSignalTests().panel()
        import signals70
        cfg=signals70.grid()[0]
        old=signals70.targets(p,signals70.features(p),cfg)
        routed=s.targets(p,s.features(p),cfg)
        np.testing.assert_array_equal(old,routed)


if __name__=='__main__':unittest.main()
