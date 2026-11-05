"""Synthetic own-account controller/planner/execution seam, never old wallets."""
import copy
import importlib.util
import inspect
from decimal import Decimal as D
from pathlib import Path
import sys
import unittest
from unittest import mock

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE'))
from real_share_runtime_20261027 import ResearchRuntime, base


class SpyPlanner:
    def __init__(self,orders=()):self.orders=copy.deepcopy(list(orders));self.calls=[]
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        self.calls.append(dict(qty=qty.copy(),marks=marks.copy(),cash=cash,weights=weights.copy(),confirmed=confirmed,day=day))
        return copy.deepcopy(self.orders)


class SpyController:
    def __init__(self):self.nav=[]
    def decide(self,t,weights,prior_nav,cfg):
        self.nav.append(prior_nav)
        return weights,dict(cfg),dict(own_nav=prior_nav)


def decision_save(controller,planner):
    return copy.deepcopy((controller.__dict__ if controller else None,planner.__dict__))


def decision_restore(controller,planner,state):
    if controller:controller.__dict__=copy.deepcopy(state[0])
    planner.__dict__=copy.deepcopy(state[1])


class OwnAccountBridgeTests(unittest.TestCase):
    def setUp(self):
        path=ROOT/'CODE/real_share_bridge_20261027.py'
        self.assertTrue(path.exists(),'own-account planning/execution bridge not implemented')
        spec=importlib.util.spec_from_file_location('share_bridge_tests',path)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.calendar=('2025-01-15','2025-01-16','2025-01-17','2025-01-20','2025-01-21','2025-01-22','2025-01-23')
        self.identity=dict(strategy_id='confirmed_regime_first_quality_strong_recycle',capital_policy='B_UNLIMITED_FULL_COMPOUNDING_NO_CAP_NO_WITHDRAWALS',signal_input_sha256='1'*64,raw_prices_sha256='2'*64,event_terms_sha256='3'*64,cutoff='2026-10-12',single_side_fee='0.0035')
        self.cfg=dict(max_orders=15,action_budget=15,execution_buy_band=1.,execution_sell_band=1.,execution_min_error=.01)

    def bridge(self,cash='10000',inventory=None,orders=()):
        runtime=ResearchRuntime(cash,{'0050':'1000'} if inventory is None else inventory,self.calendar,self.identity)
        runtime.frame(('2025-01-16','CLOSE'))
        planner=SpyPlanner(orders);controller=SpyController()
        return self.m.OwnAccountBridge(runtime,('0050','2421'),self.cfg,planner,controller,
            marks={'0050':'100','2421':'100'},last_seen={'0050':'2025-01-16','2421':'2025-01-16'},last_date='2025-01-16',
            decision_codec=(decision_save,decision_restore,'SYNTHETIC_SPY_V1'))

    def intent(self,side='BUY',quantity=1,index=1):
        return dict(index=index,code=('0050','2421')[index],side=side,quantity=quantity,qty=quantity,
            limit_price=100.,limit=100.,lower_limit=90.,upper_limit=110.,reserved_cash=100.35*quantity if side=='BUY' else 0.,fee_rate=.0035)

    def step(self,b,**kw):
        args=dict(day='2025-01-17',signal_date='2025-01-16',prior_weights=np.array([0.,1.]),raw_ohlc=np.array([[100,101,99,100],[100,101,99,100]],float),volume_shares=np.array([100000,100000],float),price_basis='RAW_UNADJUSTED',volume_unit='SHARES')
        args.update(kw);return b.step(**args)

    def test_own_nav_includes_dividend_claim_but_confirmed_cash_does_not(self):
        b=self.bridge();eligible=base.Eligibility('old','0050','1000',('2025-01-15','CLOSE'),('fixture',))
        b.runtime.frame(('2025-01-16','CLOSE'),actions=((base.CashTerms('old','0050',('2025-01-16','CLOSE'),('2025-01-22','CLOSE'),'2',('fixture',)),eligible),))
        self.step(b)
        self.assertEqual(b.controller.nav,[112000.])
        self.assertEqual(b.planner.calls[-1]['cash'],12000.)
        self.assertEqual(b.planner.calls[-1]['confirmed'],10000.)

    def test_pending_bonus_exposure_is_seen_but_sell_ticket_is_clipped_to_tradable(self):
        b=self.bridge(orders=(self.intent('SELL',1050,0),));e=base.Eligibility('old','0050','1000',('2025-01-15','CLOSE'),('fixture',))
        b.runtime.frame(('2025-01-16','CLOSE'),actions=((base.BonusTerms('old','0050',('2025-01-16','CLOSE'),('2025-01-22','CLOSE'),('2025-01-23','PREOPEN'),'0.05',('fixture',)),e),))
        out=self.step(b)
        self.assertEqual(b.planner.calls[-1]['qty'][0],1050.)
        self.assertEqual(sum(x['quantity'] for x in out['orders']),1000)
        self.assertEqual(b.runtime.book.pending_shares('0050'),D('50'))

    def test_prefunded_integer_fill_updates_exact_book_at_tplus2(self):
        b=self.bridge(inventory={},orders=(self.intent(),));out=self.step(b)
        self.assertEqual(len(out['fills']),1)
        self.assertEqual(b.runtime.book.tradable('2421'),D('1'))
        self.assertEqual(b.runtime.book.bank_cash,D('10000'))
        self.assertEqual(b.runtime.book.trade_cash_total,D('-100.3500'))
        self.assertEqual(out['fills'][0]['settlement_date'],'2025-01-21')

    def test_raw_action_day_blocks_buy_when_own_eligibility_is_zero(self):
        b=self.bridge(inventory={},orders=(self.intent(),))
        self.assertIn('raw_action_codes',inspect.signature(b.step).parameters)
        out=self.step(b,raw_action_codes=('2421',))
        self.assertEqual(out['orders'][0]['status'],'STALE_ACTION')
        self.assertEqual(out['fills'],[])
        self.assertEqual(b.runtime.book.economic_shares('2421'),D('0'))
        self.assertEqual(b.runtime.book.cash_claims_total,D('0'))

    def test_raw_action_quarantine_does_not_block_other_stocks(self):
        b=self.bridge(inventory={},orders=(self.intent(),))
        self.assertIn('raw_action_codes',inspect.signature(b.step).parameters)
        out=self.step(b,raw_action_codes=('0050',))
        self.assertEqual(len(out['fills']),1)
        self.assertEqual(b.runtime.book.tradable('2421'),D('1'))

    def test_invalid_raw_action_code_rejects_before_book_or_decision_mutation(self):
        b=self.bridge(inventory={},orders=(self.intent(),));before=b.snapshot()
        self.assertIn('raw_action_codes',inspect.signature(b.step).parameters)
        with self.assertRaisesRegex(ValueError,'raw action'):
            self.step(b,raw_action_codes=('UNKNOWN',))
        self.assertEqual(b.snapshot(),before)

    def test_raw_only_held_code_requires_fresh_close_and_rolls_back(self):
        b=self.bridge();before=b.snapshot()
        with self.assertRaisesRegex(ValueError,'close|unit|mark'):
            self.step(b,raw_action_codes=('0050',),
                raw_ohlc=np.array([[100,101,99,np.nan],[100,101,99,100]],float))
        self.assertEqual(b.snapshot(),before)
        empty=self.bridge(inventory={})
        self.step(empty,raw_action_codes=('0050',),
            raw_ohlc=np.array([[100,101,99,np.nan],[100,101,99,100]],float))
        self.assertEqual(empty.runtime.book.economic_shares('0050'),D('0'))

    def test_raw_quarantine_and_qualified_cash_entitlement_coexist(self):
        b=self.bridge(orders=(self.intent(),))
        eligible=b.capture_eligibility('cash','0050',('2025-01-16','CLOSE'),('fixture',))
        cash=base.CashTerms('cash','0050',('2025-01-17','PREOPEN'),
            ('2025-01-22','CLOSE'),'2',('fixture',))
        out=self.step(b,actions=((cash,eligible),),raw_action_codes=('2421',))
        self.assertEqual(out['fills'],[])
        self.assertEqual(b.runtime.book.cash_claims_total,D('2000'))
        self.assertEqual(b.runtime.book.tradable('0050'),D('1000'))

    def test_unfunded_plan_rolls_back_book_and_decision_state(self):
        b=self.bridge(cash='0',orders=(self.intent(quantity=100),));before=b.snapshot()
        with self.assertRaisesRegex(ValueError,'reservation|fund'):
            self.step(b)
        self.assertEqual(b.snapshot(),before)

    def test_signal_date_and_raw_price_volume_guards_are_before_mutation(self):
        for changes in [dict(signal_date='2025-01-17'),dict(price_basis='ADJUSTED'),dict(volume_unit='LOTS')]:
            b=self.bridge();before=b.snapshot()
            with self.assertRaises(ValueError):self.step(b,**changes)
            self.assertEqual(b.snapshot(),before)

    def test_today_bar_changes_execution_but_not_prior_planning_inputs(self):
        a=self.bridge();b=self.bridge()
        self.step(a);self.step(b,raw_ohlc=np.array([[150,151,149,150],[200,201,199,200]],float))
        for key in ('qty','marks','weights'):np.testing.assert_array_equal(a.planner.calls[0][key],b.planner.calls[0][key])
        self.assertEqual(a.controller.nav,b.controller.nav)

    def test_own_close_eligibility_and_cash_ex_day_preserve_nav_without_share_factor(self):
        b=self.bridge();e=b.capture_eligibility('cash','0050',('2025-01-16','CLOSE'),('fixture-last-eligible-date',))
        cash=base.CashTerms('cash','0050',('2025-01-17','PREOPEN'),('2025-01-22','CLOSE'),'2.7',('fixture',))
        out=self.step(b,actions=((cash,e),),raw_ohlc=np.array([[97.3,98,97,97.3],[100,101,99,100]],float))
        self.assertEqual(out['nav'],'110000.0')
        self.assertEqual(b.runtime.book.tradable('0050'),D('1000'))
        self.assertEqual(b.runtime.book.cash_claims_total,D('2700'))

    def test_unrecorded_eligibility_or_unsupported_rights_does_not_commit_planner(self):
        b=self.bridge();before=b.snapshot();e=base.Eligibility('cash','0050','1000',('2025-01-16','CLOSE'),('fixture',))
        cash=base.CashTerms('cash','0050',('2025-01-17','PREOPEN'),('2025-01-22','CLOSE'),'2.7',('fixture',))
        with self.assertRaisesRegex(ValueError,'captured|eligibility'):self.step(b,actions=((cash,e),))
        self.assertEqual(b.snapshot(),before)

    def test_snapshot_restores_book_marks_eligibility_and_decision_feedback(self):
        b=self.bridge(inventory={},orders=(self.intent(),));self.step(b);cap=b.snapshot()
        restored=self.bridge(inventory={},orders=(self.intent(),));restored.restore(cap)
        self.assertEqual(restored.snapshot(),cap)
        next_args=dict(day='2025-01-20',signal_date='2025-01-17')
        self.step(b,**next_args);self.step(restored,**next_args)
        self.assertEqual(restored.snapshot(),b.snapshot())

    def test_returned_snapshot_cannot_mutate_live_dependency_bindings(self):
        b=self.bridge();before=b.snapshot();capsule=b.snapshot()
        capsule['payload']['code_identity']['real_share_bridge_20261027.py']='bad'
        self.assertEqual(b.snapshot(),before)

    def test_actual_frozen_planner_is_wired_to_own_account(self):
        from execution_policy import Planner
        initial=self.bridge(inventory={})
        b=self.m.OwnAccountBridge(initial.runtime,initial.codes,self.cfg,Planner(initial.codes,{'parking_max':0}),initial.controller,
            marks=initial.marks,last_seen=initial.last_seen,last_date=initial.last_date,
            decision_codec=(decision_save,decision_restore,'SYNTHETIC_SPY_V1'))
        out=self.step(b)
        self.assertGreater(len(out['orders']),0)
        self.assertGreater(b.runtime.book.tradable('2421'),0)
        self.assertLessEqual(D(out['reserved_preopen']),D(out['confirmed_preopen']))

    def test_ticket_cap_counts_board_and_odd_children(self):
        b=self.bridge(cash='1000000',inventory={},orders=tuple(self.intent(quantity=1001) for _ in range(8)))
        out=self.step(b)
        self.assertEqual(len(out['orders']),15)
        self.assertEqual(sum(o['venue']=='BOARD' for o in out['orders']),8)
        self.assertEqual(sum(o['venue']=='ODD_INTRADAY' for o in out['orders']),7)

    def test_capacity_proxy_counts_actual_filled_whole_shares_without_changing_fills(self):
        b=self.bridge(inventory={},orders=(self.intent(quantity=10),))
        out=self.step(b,volume_shares=np.array([1,1],float))
        self.assertEqual(D(out['capacity'][0]['filled_shares']),D('10'))
        self.assertEqual(D(out['capacity'][0]['daily_volume_ratio']),D('10'))
        self.assertTrue(out['capacity'][0]['above_recorded_daily_volume'])

    def test_default_benchmark_codec_removes_attributes_created_by_failed_plan(self):
        class FailingPlanner(SpyPlanner):
            def plan(self,*args,**kw):
                self.transient='must be removed'
                raise ValueError('failed plan fixture')
        runtime=ResearchRuntime('10000',{},self.calendar,self.identity);runtime.frame(('2025-01-16','CLOSE'))
        b=self.m.OwnAccountBridge(runtime,('0050','2421'),self.cfg,FailingPlanner(),None,
            marks={'0050':'100','2421':'100'},last_seen={'0050':'2025-01-16','2421':'2025-01-16'},last_date='2025-01-16')
        before=b.snapshot()
        with self.assertRaisesRegex(ValueError,'failed plan'):self.step(b)
        self.assertEqual(b.snapshot(),before)

    def test_split_or_reverse_split_without_new_unit_close_rolls_back(self):
        for ratio in ('4','0.25'):
            b=self.bridge();before=b.snapshot();at=('2025-01-17','PREOPEN')
            action=base.SplitTerms('split','0050',at,at,at,ratio,('fixture',))
            with self.assertRaisesRegex(ValueError,'close|unit|mark'):
                self.step(b,actions=((action,None),),raw_ohlc=np.array([[25,26,24,np.nan],[100,101,99,100]],float))
            self.assertEqual(b.snapshot(),before)

    def test_kernel_fee_notional_and_due_cash_mismatch_reject_before_commit(self):
        original=self.m.kernel.execute_batch
        for kind in ('fee','notional','cash'):
            b=self.bridge(inventory={},orders=(self.intent(),));before=b.snapshot()
            def corrupt(*args,**kw):
                fills=original(*args,**kw)
                if kind=='cash':args[4].add('2025-01-21',1.)
                else:fills[0][kind]+=1.
                return fills
            with mock.patch.object(self.m.kernel,'execute_batch',side_effect=corrupt):
                with self.assertRaisesRegex(ValueError,'cash|fee|notional|reconcil'):
                    self.step(b)
            self.assertEqual(b.snapshot(),before)

    def test_same_codec_name_cannot_restore_into_changed_decision_implementation(self):
        class DifferentController(SpyController):
            def decide(self,t,weights,prior_nav,cfg):
                return np.zeros_like(weights),dict(cfg),dict(changed=True)
        b=self.bridge();capsule=b.snapshot();other=self.bridge();other.controller=DifferentController()
        with self.assertRaisesRegex(ValueError,'decision|dependency|implementation'):
            other.restore(capsule)

    def test_actual_fixed160_class_chain_codec_and_failed_day_rollback(self):
        from uncapped_study_20261027 import decision_chain
        dates=np.array(['2025-01-17','2025-01-20','2025-01-21']);codes=['0050','2421']
        features={k:np.ones((3,2))*100 for k in ('ma20','index')}
        features.update({k:np.zeros((3,2)) for k in ('r20','r5')})
        features.update(market=np.ones(3)*100,shadow=np.ones(3),core_ma20=np.ones(3))
        fixture=dict(row=dict(fingerprint=dict(recipe=dict(kind='fixed',mix=0),applied_policy=dict(parking_max=0,stable_gate=.05))),
            panel=dict(codes=codes,dates=dates),f=features,long=dict(targets=np.tile([0.,1.],(3,1)),ready=np.ones(3,bool)),
            stock=np.ones((3,2),dtype=np.uint8),market=np.ones(3,bool),etf=0)
        def make():
            controller,planner=decision_chain(fixture)
            initial=self.bridge(inventory={})
            return self.m.OwnAccountBridge(initial.runtime,codes,self.cfg,planner,controller,marks=initial.marks,
                last_seen=initial.last_seen,last_date=initial.last_date)
        b=make()
        self.step(b);before=b.snapshot()
        restored=make();restored.restore(before);self.assertEqual(restored.snapshot(),before)
        with self.assertRaisesRegex(ValueError,'unsupported'):
            self.step(b,day='2025-01-20',signal_date='2025-01-17',actions=(({'type':'subscription'},None),))
        self.assertEqual(b.snapshot(),before)


if __name__=='__main__':unittest.main()
