"""Small new benchmark seams; no historic wallet or shared input reads."""
import copy
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest import mock

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE'))


class RealShareBenchmarkTests(unittest.TestCase):
    def setUp(self):
        path=ROOT/'CODE/real_share_benchmark_20261027.py'
        self.assertTrue(path.exists(),'new benchmark runner missing')
        spec=importlib.util.spec_from_file_location('new_share_benchmark_tests',path)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)

    def test_planner_does_not_spend_unpaid_economic_cash(self):
        order=dict(index=0,side='BUY',quantity=100.,qty=100.,limit_price=10.,limit=10.,reserved_cash=1003.5)
        p=self.m.BenchmarkPlanner()
        with mock.patch.object(self.m.kernel.frozen_planner,'plan_orders',return_value=[order]):
            result=p.plan(np.array([0.]),np.array([10.]),1003.5,np.array([1.]),.0035,{},1,100.,'2025-01-17')
        self.assertEqual(result[0]['quantity'],9)
        self.assertEqual(result[0]['code'],'0050')

    def test_first_day_without_previous_mark_submits_no_order(self):
        p=self.m.BenchmarkPlanner()
        with mock.patch.object(self.m.kernel.frozen_planner,'plan_orders',side_effect=AssertionError('no prior mark')):
            self.assertEqual(p.plan(np.array([0.]),np.array([np.nan]),1000.,np.array([0.]),.0035,{},1,1000.,'2025-01-17'),[])

    def fixture(self):
        calendar=['2025-01-15','2025-01-16','2025-01-17','2025-01-20','2025-01-21','2025-01-22']
        events=[dict(kind='cash',event_id='cash',date='2025-01-17',capture_date='2025-01-16',rate='2',pay_date='2025-01-21'),dict(kind='split',event_id='split',date='2025-01-20',ratio='4')]
        rows=[dict(date='2025-01-15',raw_close='10',mark='10',bank_cash='1000',trade_cash='-100.35',cash_receivable='0',tradable_shares='10',nav='999.65',fills=[dict(code='0050',side='BUY',quantity=10,price=10.,fee='0.35',settlement_date='2025-01-17')]),dict(date='2025-01-16',raw_close='10',mark='10',bank_cash='1000',trade_cash='-100.35',cash_receivable='0',tradable_shares='10',nav='999.65',fills=[]),dict(date='2025-01-17',raw_close='8',mark='8',bank_cash='899.65',trade_cash='0',cash_receivable='20',tradable_shares='10',nav='999.65',fills=[]),dict(date='2025-01-20',raw_close='2',mark='2',bank_cash='899.65',trade_cash='0',cash_receivable='20',tradable_shares='40',nav='999.65',fills=[]),dict(date='2025-01-21',raw_close='2',mark='2',bank_cash='919.65',trade_cash='0',cash_receivable='0',tradable_shares='40',nav='999.65',fills=[])]
        return rows,events,calendar

    def test_independent_reduction_tracks_trade_cash_dividend_claim_and_integer_split(self):
        rows,events,calendar=self.fixture()
        proof=self.m.verify_ledger(rows,events,calendar,initial_cash='1000')
        self.assertEqual(proof['status'],'PASS_INDEPENDENT_DECIMAL_SAVED_LEDGER')
        self.assertEqual(proof['rows'],5)

    def test_independent_reduction_rejects_dividend_double_count(self):
        rows,events,calendar=self.fixture();rows[-1]['cash_receivable']='20';rows[-1]['nav']='1019.65'
        with self.assertRaisesRegex(ValueError,'cash_receivable'):self.m.verify_ledger(rows,events,calendar,initial_cash='1000')

    def test_independent_reduction_rejects_wrong_t_plus_two_or_fee(self):
        for field,value in [('settlement_date','2025-01-20'),('fee','0')]:
            rows,events,calendar=self.fixture();rows[0]['fills'][0][field]=value
            with self.assertRaises(ValueError):self.m.verify_ledger(rows,events,calendar,initial_cash='1000')

    def test_component_event_not_inside_executed_period_cannot_silently_disappear(self):
        rows,events,calendar=self.fixture();events[0]['date']='2025-01-18'
        with self.assertRaisesRegex(ValueError,'event.*session'):self.m.verify_ledger(rows,events,calendar,initial_cash='1000')

    def test_actual_default_planner_bridge_fill_and_snapshot_are_serializable(self):
        m=self.m
        calendar=('2025-01-16','2025-01-17','2025-01-20','2025-01-21')
        identity=dict(strategy_id='toy0050',capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',signal_input_sha256='1'*64,raw_prices_sha256='2'*64,event_terms_sha256='3'*64,cutoff='2026-10-12',single_side_fee='0.0035')
        runtime=m.ResearchRuntime('1000',{},calendar,identity);runtime.frame(('2025-01-16','CLOSE'))
        cfg=dict(max_orders=15,action_budget=1,execution_buy_band=1.1,execution_sell_band=.9,execution_min_error=.005)
        b=m.OwnAccountBridge(runtime,('0050',),cfg,m.BenchmarkPlanner(),marks={'0050':'100'},last_seen={'0050':'2025-01-16'},last_date='2025-01-16')
        result=b.step(day='2025-01-17',signal_date='2025-01-16',prior_weights=np.array([1.]),raw_ohlc=np.array([[100.,101.,99.,100.]]),volume_shares=np.array([100000.]),price_basis='RAW_UNADJUSTED',volume_unit='SHARES')
        self.assertTrue(result['fills'])
        self.assertTrue(m.canonical(result))
        capsule=b.snapshot();b.restore(capsule);self.assertEqual(b.snapshot(),capsule)

    def test_modified_in_memory_execution_payload_cannot_keep_original_fingerprint(self):
        b=dict(id='toy',case=dict(version='toy'),events=[],cfg={},calendar=['2025-01-15'],dates=np.array(['2025-01-15']),arrays={k:np.array([[10.]]) for k in ['open','high','low','close','volume']})
        b['fingerprint']=dict(execution_payload_sha256=self.m.payload_digest(b))
        for component in ['events','cfg','calendar','case','dates','arrays','id']:
            c=copy.deepcopy(b)
            if component=='events':c[component].append(dict(kind='cash'))
            elif component in ['cfg','case']:c[component]['changed']=True
            elif component=='calendar':c[component].append('2025-01-16')
            elif component=='dates':c[component][0]='2025-01-16'
            elif component=='arrays':c[component]['close'][0,0]=11.
            else:c[component]='changed'
            with self.assertRaisesRegex(ValueError,'payload'):self.m.validate_payload(c)

    def test_direct_planner_dependency_drift_is_rejected_before_start(self):
        paths=self.m.producer_paths()
        self.assertTrue(any(p.endswith('engine_contingent.py') for p in paths))
        self.assertTrue(any(p.endswith('execution_cash.py') for p in paths))
        fingerprint=dict(producer_sources={p:'a'*64 for p in paths})
        with mock.patch.object(self.m,'sha',return_value='b'*64):
            with self.assertRaisesRegex(ValueError,'source'):self.m.check_sources(fingerprint)

    def test_eligibility_uses_priced_sessions_not_settlement_only_holiday(self):
        sessions=['2023-01-17','2023-01-30']
        self.assertEqual(self.m.capture_date('2023-01-30',sessions),'2023-01-17')
        with self.assertRaises(ValueError):self.m.capture_date('2023-01-19',sessions)

    def test_recovery_only_changes_future_capture_and_never_old_rates(self):
        old=[dict(kind='cash',date='2023-01-30',capture_date='2023-01-19',rate='2.6')]
        new=copy.deepcopy(old);new[0]['capture_date']='2023-01-17'
        self.assertEqual(len(self.m.validate_capture_repair(old,new,'2023-01-17')),1)
        with self.assertRaisesRegex(ValueError,'processed'):self.m.validate_capture_repair(old,new,'2023-01-30')
        new[0]['rate']='3'
        with self.assertRaisesRegex(ValueError,'capture'):self.m.validate_capture_repair(old,new,'2023-01-17')

    def test_metadata_rebind_preserves_own_book_and_decision_state(self):
        m=self.m;calendar=('2023-01-17','2023-01-30','2023-01-31','2023-02-01')
        identity=dict(strategy_id='toy0050',capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',signal_input_sha256='1'*64,raw_prices_sha256='2'*64,event_terms_sha256='3'*64,cutoff='2026-10-12',single_side_fee='0.0035')
        cfg=dict(max_orders=15,action_budget=1)
        def fresh(ident):
            runtime=m.ResearchRuntime('1000',{'0050':'10'},calendar,ident);runtime.frame(('2023-01-17','CLOSE'))
            return m.OwnAccountBridge(runtime,('0050',),cfg,m.BenchmarkPlanner(),marks={'0050':'100'},last_seen={'0050':'2023-01-17'},last_date='2023-01-17')
        before=fresh(identity).snapshot();new_identity=dict(identity,event_terms_sha256='4'*64);target=fresh(new_identity)
        capsule=m.rebind_schedule_capsule(before,target,identity['event_terms_sha256'])
        self.assertEqual(capsule['payload']['state'],before['payload']['state'])
        self.assertEqual(capsule['payload']['book']['payload']['book_state'],before['payload']['book']['payload']['book_state'])
        target.restore(capsule);self.assertEqual(target.runtime.book.tradable('0050'),m.base.number('10'))

    def test_recovery_exclusivity_ignores_advisory_certificate_fields(self):
        certificate=dict(initial_started_sha256='a'*64,prefix_sha256='b'*64,state_sha256='c'*64)
        annotated=dict(certificate,note='new annotation')
        self.assertEqual(self.m.recovery_marker_name(certificate),self.m.recovery_marker_name(annotated))
        self.assertNotEqual(self.m.recovery_marker_name(certificate),self.m.recovery_marker_name(dict(certificate,prefix_sha256='d'*64)))


if __name__=='__main__':unittest.main()
