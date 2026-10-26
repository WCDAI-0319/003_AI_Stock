import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from observed_source_20261026 import append_observed,validate_authority,resume_targets,resume_anchor
class ObservedSourceTests(unittest.TestCase):
    def test_observed_snapshot_never_backfills_or_invents_prior_yoy(self):
        dates=np.array(['2026-09-14','2026-09-15','2026-09-16']);shape=(3,2)
        old=dict(revenue_yoy_pct=np.ones(shape),prior_revenue_yoy_pct=np.ones(shape)*2,revenue_age_days=np.ones(shape)*200,revenue_available_at=np.full(shape,'2025-12-11'))
        out,count=append_observed(old,dates,['A','B'],[dict(company_code='A',revenue_yoy_pct=20),dict(company_code='B',revenue_yoy_pct=None)],'2026-09-15')
        self.assertEqual(count,1);np.testing.assert_array_equal(out['revenue_yoy_pct'][0],old['revenue_yoy_pct'][0])
        np.testing.assert_array_equal(out['revenue_yoy_pct'][1:,0],[20,20]);self.assertTrue(np.isnan(out['prior_revenue_yoy_pct'][1:,0]).all())
        np.testing.assert_array_equal(out['revenue_age_days'][1:,0],[0,1]);np.testing.assert_array_equal(out['revenue_yoy_pct'][:,1],old['revenue_yoy_pct'][:,1])
        self.assertTrue((old['prior_revenue_yoy_pct']==2).all())
    def test_no_implicit_replay_authority(self):
        with self.assertRaises(PermissionError):validate_authority({'status':'PENDING'})
    def test_resume_anchor_preserves_exact_unaffected_prefix(self):
        from rotation_economics_20261022 import anchor_targets
        w=np.array([[.5,.5,0],[.2,.4,.4],[.3,.3,.4]])
        p=np.array([[10.,10,10],[20,10,10],[20,20,10]])
        old=anchor_targets(w,p,True)
        np.testing.assert_array_equal(resume_anchor(w,p,old,2),old)
    def test_resume_real_frozen_signal_matches_full_synthetic_signal(self):
        import target_research_20261026 as t
        sys.path.insert(0,str(t.R/'CODE/c1_independent_cash'));import signals_cash
        shape=(4,3);ones=np.ones(shape)
        p=dict(close=ones*10,volume=ones*1e6,eligible=ones.astype(bool),codes=np.array(['0050','A','B']))
        f=dict(index=ones*10,vol=ones*.1,liquidity=ones*30e6,shock=np.zeros(shape,bool),coverage60=ones.astype(bool),ma60=ones*9,market_on_by_trend={60:np.ones(4,bool)})
        for k in [10,20,60]:f['mom'+str(k)]=np.tile([.1,.1,.2],(4,1))
        cfg=dict(family='mixture',mixture='m10_20_60',n=1,period=1,lookback=60,trend=60,market_trend=60,revenue='none',lifecycle='buffer3_fixed',weighting='equal')
        old=signals_cash.targets(p,f,cfg)
        np.testing.assert_array_equal(resume_targets(p,f,cfg,old,2),old)
if __name__=='__main__':unittest.main()
