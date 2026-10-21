import sys,unittest,tempfile,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from repaired_baseline_20261021 import extend_financial, historical_rank, research_policy, cash_bridge, buy_commitment, validate_cached_files

class RepairedResearchTests(unittest.TestCase):
    def test_financial_extension_ages_last_known_value_without_future_backfill(self):
        p=dict(dates=np.array(['2025-12-31','2026-01-02']),codes=np.array(['1234','5678']))
        c=dict(dates=p['dates'][:1],codes=p['codes'],revenue_yoy_pct=np.array([[7.,np.nan]]),prior_revenue_yoy_pct=np.array([[6.,np.nan]]),revenue_age_days=np.array([[30.,np.nan]]),revenue_available_at=np.array([['2025-12-01','']],dtype='<U10'))
        z=extend_financial(p,c)
        self.assertEqual(z['revenue_age_days'][1,0],32)
        self.assertEqual(z['revenue_yoy_pct'][1,0],7)
        self.assertEqual(z['revenue_available_at'][1,1],'')
        self.assertTrue(np.isnan(z['revenue_yoy_pct'][1,1]))
        c['revenue_available_at'][0,0]='2026-01-01'
        with self.assertRaises(AssertionError):extend_financial(p,c)

    def test_selection_is_historical_wins_before_wealth_and_rejects_forward(self):
        bm={'2017':.1,'2018':.1}
        a=dict(id='a',period='historical',annual={'2017':.2,'2018':.2},multiple=1.44)
        b=dict(id='b',period='historical',annual={'2017':2.,'2018':0.},multiple=3.)
        self.assertEqual(historical_rank([a,b],bm)[0]['id'],'a')
        with self.assertRaises(ValueError):historical_rank([dict(a,period='2026')],bm)

    def test_policy_changes_rebalance_tolerance_only(self):
        original={'stable_gate':.03,'exit_band':1.,'parking_max':.2}
        got=research_policy(original,'deadband')
        self.assertEqual(got,dict(original,stable_gate=.05))
        self.assertEqual(original['stable_gate'],.03)
        with self.assertRaises(ValueError):research_policy(original,'unknown')

    def test_cash_bridge_requires_confirmed_market_and_preserves_stock_risk_weights(self):
        w=np.array([.2,.4,0.])
        np.testing.assert_equal(cash_bridge(w,2,False),w)
        np.testing.assert_equal(cash_bridge(w,2,True),[.2,.4,.2])
        self.assertAlmostEqual(w.sum(),.6)
        full=np.array([.4,.5,0.]);np.testing.assert_equal(cash_bridge(full,2,True),full)

    def test_buy_commitment_excludes_small_adjustments_and_unknown_marks(self):
        q=np.array([1.,0.,0.]);m=np.array([10.,10.,np.nan]);w=np.array([.12,.3,.5]);cfg=dict(buy_min_error=.02,execution_buy_band=.99,quantity_reference='mark')
        commitment=buy_commitment(q,m,90.,w,.0035,cfg,{'stable_gate':.05})
        self.assertAlmostEqual(commitment,30*.99*1.0035)

    def test_completed_science_requires_reuse_even_when_final_proof_is_missing(self):
        from repaired_baseline_20261021 import completed_science
        parent=Path(__file__).resolve().parents[1]/'DATA/local/tmp';parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            root=Path(tmp)
            self.assertFalse(completed_science(root))
            (root/'HISTORICAL_FREEZE.json').write_text('{}')
            (root/'FORWARD_RESULTS.json').write_text('[]')
            self.assertTrue(completed_science(root))
            self.assertFalse((root/'VERIFIED.json').exists())

    def test_changed_cache_is_rejected_before_it_can_keep_old_identity(self):
        parent=Path(__file__).resolve().parents[1]/'DATA/local/tmp';parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            root=Path(tmp);(root/'cache').write_bytes(b'old')
            hashes={'cache':hashlib.sha256(b'old').hexdigest()}
            validate_cached_files(root,hashes)
            (root/'cache').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'cache identity'):validate_cached_files(root,hashes)

if __name__=='__main__':unittest.main()
