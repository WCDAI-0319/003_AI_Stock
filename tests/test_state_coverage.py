"""Synthetic original-state boundaries, prior alignment and no-gap transitions."""
from pathlib import Path
import sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'CODE/state_coverage_20261019'))

class CoverageTests(unittest.TestCase):
    def setUp(self):
        import coverage_panel as m
        self.m=m
    def f(self,n=5):
        a=np.ones((n,3));return dict(index=a*10,ma20=a*10,ma60=a*10,r20=a*0,coverage20=a.astype(bool),coverage60=a.astype(bool))
    def run_panel(self,f,offset=0):
        dates=np.array(['2025-01-02','2025-01-03','2025-01-06','2025-01-07','2025-01-08'])[:len(f['index'])];return self.m.observe(dates,dates[offset:],['0050','1001','1002'],f,dates,offset)
    def test_original_boundaries_equalities_and_nonfinite_unknown(self):
        f=self.f();f['index'][0,1]=9;f['r20'][0,1]=-.1;f['index'][0,2]=9;f['r20'][0,2]=0
        a=self.run_panel(f);self.assertEqual(a['market_state'][1],1);np.testing.assert_equal(a['stock_state'][1],[1,2,3])
        f['index'][0,0]=9;f['r20'][0,0]=-.1;self.assertEqual(self.run_panel(f)['market_state'][1],2)
        f['index'][0,0]=10;self.assertEqual(self.run_panel(f)['market_state'][1],3)
        f['ma20'][0,1]=np.inf;self.assertEqual(self.run_panel(f)['stock_state'][1,1],0)
        f['coverage20'][0,0]=False;self.assertTrue((self.run_panel(f)['stock_state'][1]==0).all())
        f['coverage60'][0,0]=False;self.assertEqual(self.run_panel(f)['market_state'][1],0)
    def test_initial_prior_only_and_future_mutation(self):
        f=self.f();a=self.run_panel(f);self.assertEqual(a['signal_index'][0],-1);self.assertEqual(a['signal_date'][0],'');self.assertTrue((a['stock_state'][0]==0).all())
        self.assertEqual(a['signal_date'][1],'2025-01-02');self.assertFalse(a['market_allowed'][1]);self.assertTrue(a['market_allowed'][2])
        f['index'][1:]=-99;f['r20'][1:]=99;b=self.run_panel(f);np.testing.assert_equal(a['stock_state'][1],b['stock_state'][1]);self.assertEqual(a['market_state'][1],b['market_state'][1])
    def test_nonzero_offset_uses_prior_full_axis_and_rejects_misalignment(self):
        f=self.f();a=self.run_panel(f,2);self.assertEqual(a['signal_index'][0],1);self.assertEqual(a['signal_date'][0],'2025-01-03');self.assertTrue(a['market_allowed'][0])
        with self.assertRaises(ValueError):self.m.observe(np.array(['2025-01-02','2025-01-03']),np.array(['2025-01-02']),['0050','1001','1002'],self.f(2),['2025-01-02','2025-01-03'],1)
    def test_unknown_pairs_and_calendar_gaps_never_bridge(self):
        dates=np.array(['2025-01-02','2025-01-03','2025-01-07','2025-01-08']);states=np.array([[1,0],[0,0],[2,1],[2,0]],np.uint8);calendar=['2025-01-02','2025-01-03','2025-01-06','2025-01-07','2025-01-08']
        t=self.m.transitions(dates,['0050','1001'],states,calendar)
        np.testing.assert_equal(t['pair_reason'][0],[0,0]);np.testing.assert_equal(t['pair_reason'][1],[4,2]);np.testing.assert_equal(t['pair_reason'][2],[1,1]);np.testing.assert_equal(t['pair_reason'][3],[5,4])
        np.testing.assert_equal(t['from_state'][3],states[2]);np.testing.assert_equal(t['to_state'][3],states[3]);self.assertEqual(t['from_date'][2],'2025-01-03')
        u=self.m.transitions(calendar[:3],['0050'],np.array([[0],[0],[1]],np.uint8),calendar);self.assertEqual(u['pair_reason'][2,0],3)
    def test_dense_universe_and_historical_calendar_integrity(self):
        a=self.run_panel(self.f());self.assertEqual(a['stock_state'].shape,(5,3));self.assertEqual(a['codes'].tolist(),['0050','1001','1002'])
        with self.assertRaises(ValueError):self.m.transitions(['2025-01-02'],['0050'],np.zeros((1,1),np.uint8),['2025-01-03'])
        with self.assertRaises(ValueError):self.m.observe(['2026-01-02'],['2026-01-02'],['0050','1001','1002'],self.f(1),['2026-01-02'],0)

if __name__=='__main__':unittest.main()
