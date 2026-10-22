"""Timing, cost and censoring boundaries for saved-target diagnosis."""
import sys
import unittest
import tempfile
from unittest.mock import patch
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from rotation_economics_20261022 import forward_returns, target_events, roundtrip_net, anchor_targets, core_shadow

class RotationEconomicsTest(unittest.TestCase):
    def test_forward_starts_at_prior_close_and_censors_tail(self):
        prices=np.array([[100.],[101.],[102.],[104.]])
        r=forward_returns(prices,2)
        self.assertTrue(np.isnan(r[0,0]))
        self.assertAlmostEqual(r[1,0],.02)
        self.assertAlmostEqual(r[2,0],104/101-1)
        self.assertTrue(np.isnan(r[3,0]))
    def test_missing_endpoints_remain_unknown(self):
        r=forward_returns(np.array([[100.],[np.nan],[102.],[103.]]),1)
        self.assertTrue(np.isnan(r[1,0]))
        self.assertTrue(np.isnan(r[2,0]))
    def test_exact_fee_break_even(self):
        self.assertLess(roundtrip_net(.007),0)
        self.assertAlmostEqual(roundtrip_net((1+.0035)/(1-.0035)-1),0)
    def test_event_classification_uses_current_and_previous_membership(self):
        w=np.array([[0.,.2,.2,.3],[.2,0.,.25,0.]])
        core=np.array([[0.,.2,.2,.3],[.2,0.,.2,.3]])
        long=np.zeros_like(w)
        out=target_events(w,core,long)
        self.assertEqual(out[1].tolist(),['POOL_ENTRY','POOL_EXIT','WEIGHT_UPDATE','POLICY_RISK_EXIT'])
    def test_no_first_row_fabricated_turnover(self):
        w=np.array([[.5,0.],[.5,0.]])
        self.assertTrue(np.all(target_events(w,w,w)[0]=='UNCHANGED'))
    def test_anchor_keeps_original_members_and_exposure_resets_on_change(self):
        w=np.array([[.2,.6,0],[.6,.3,0],[.4,0,.6],[.8,0,.1]])
        out=anchor_targets(w,np.ones_like(w),False)
        np.testing.assert_allclose(out[1],[.225,.675,0])
        np.testing.assert_allclose(out[2],w[2])
        np.testing.assert_allclose(out.sum(axis=1),w.sum(axis=1))
        np.testing.assert_array_equal(out>0,w>0)
    def test_drift_uses_completed_ratio_and_is_prefix_causal(self):
        w=np.array([[.5,.5],[.8,.2],[.4,.6]])
        p=np.array([[100.,100.],[200.,100.],[200.,300.]])
        out=anchor_targets(w,p,True)
        np.testing.assert_allclose(out[1],[2/3,1/3])
        np.testing.assert_array_equal(out[:2],anchor_targets(w[:2],p[:2],True))
    def test_drift_unknown_held_ratio_uses_native_reset(self):
        w=np.array([[.5,.5],[.8,.2]])
        p=np.array([[100.,100.],[np.nan,110.]])
        np.testing.assert_array_equal(anchor_targets(w,p,True)[1],w[1])
    def test_shadow_consumes_previous_targets(self):
        p=np.array([[100.,100.],[200.,100.],[200.,300.]])
        w=np.array([[1.,0.],[0.,1.],[1.,0.]])
        np.testing.assert_array_equal(core_shadow(p,w)['shadow'],[1.,2.,6.])
    def test_started_marker_blocks_source_change_from_reopening_case(self):
        import rotation_study_20261022 as study
        folder=Path(__file__).resolve().parents[1]/'DATA/local/tmp'
        folder.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as tmp,patch.object(study,'L',Path(tmp)),patch.object(study,'D',Path(tmp)/'published'):
            case=study.science_case('historical','F0','core_membership_drift')
            self.assertTrue(study.may_start(case))
            marker=Path(tmp)/'started'/(study.casekey(case)+'.json')
            marker.parent.mkdir();marker.write_text('{}')
            with self.assertRaisesRegex(RuntimeError,'no automatic retry'):study.may_start(case)
    def test_completed_receipt_reuses_without_final_verification_marker(self):
        import rotation_study_20261022 as study
        import json,hashlib
        folder=Path(__file__).resolve().parents[1]/'DATA/local/tmp'
        with tempfile.TemporaryDirectory(dir=folder) as tmp,patch.object(study,'L',Path(tmp)),patch.object(study,'D',Path(tmp)/'published'):
            case=study.science_case('historical','F0','core_membership_drift')
            wallet=Path(tmp)/'wallets'/study.casekey(case);wallet.mkdir(parents=True)
            economic=wallet/'metrics.json';economic.write_text('{}')
            (wallet/'receipt.json').write_text(json.dumps(dict(case=case,files={'metrics.json':hashlib.sha256(economic.read_bytes()).hexdigest()})))
            self.assertFalse(study.may_start(case))
    def test_published_completed_case_reuses_when_ignored_cache_missing(self):
        import rotation_study_20261022 as study
        import json
        folder=Path(__file__).resolve().parents[1]/'DATA/local/tmp'
        with tempfile.TemporaryDirectory(dir=folder) as tmp,patch.object(study,'L',Path(tmp)/'ignored'),patch.object(study,'D',Path(tmp)/'published'):
            case=study.science_case('historical','F0','core_membership_drift')
            wallet=study.D/'ledgers'/study.casekey(case);wallet.mkdir(parents=True)
            (wallet/'receipt.json').write_text(json.dumps(dict(case=case,files={})))
            self.assertFalse(study.may_start(case))
    def test_published_index_prevents_reopen_when_receipt_bytes_missing(self):
        import rotation_study_20261022 as study
        import json
        folder=Path(__file__).resolve().parents[1]/'DATA/local/tmp'
        with tempfile.TemporaryDirectory(dir=folder) as tmp,patch.object(study,'L',Path(tmp)/'ignored'),patch.object(study,'D',Path(tmp)/'published'):
            case=study.science_case('historical','F0','core_membership_drift');study.D.mkdir()
            (study.D/'LEDGER_INDEX.json').write_text(json.dumps(dict(accounts=[dict(id=study.casekey(case),reused=False)])))
            with self.assertRaisesRegex(RuntimeError,'published completed'):study.may_start(case)

if __name__=='__main__':unittest.main()
