import copy
import importlib.util
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE'))
import repository_runtime as rt


class UncappedExecutionTests(unittest.TestCase):
    def setUp(self):
        path=ROOT/'CODE/uncapped_execution_20261027.py'
        self.assertTrue(path.exists(),'new isolated execution model is not implemented')
        spec=importlib.util.spec_from_file_location('test_uncapped_working',path)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.e=self.m.build_engine('FULL_RECORDED_TAPE_ENVELOPE')

    def ticket(self,q=3000,side='SELL',venue='BOARD',ordinal=0):
        return dict(index=0,code='0050',side=side,quantity=q,qty=q,limit_price=10.,limit=10.,
            reserved_cash=q*10*1.0035 if side=='BUY' else 0.,fee_rate=.0035,lower_limit=9.,upper_limit=11.,
            venue=venue,ordinal=ordinal,ticket_id=ordinal,status='UNFILLED',integer_ticket_proxy=True,preopen_funded=True)

    def execute(self,tickets,volume=1500,cash=0,qty=4000,engine=None):
        engine=engine or self.e
        book=engine.SettlementBook(cash,['2025-12-30','2025-12-31','2026-01-02','2026-01-05'])
        inventory=np.array([float(qty)])
        fills=engine.execute_batch(tickets,[[10.,10.1,9.9,10.]],np.array([volume]),inventory,book,'2025-12-30',.0035,'OHLC','preopen')
        return fills,inventory,book

    def test_partial_sell_occurs_once_lot_rounded_and_settles_tplus2(self):
        tickets=[self.ticket()];fills,qty,book=self.execute(tickets)
        self.assertEqual(len(fills),1);self.assertEqual(fills[0]['quantity'],1000)
        self.assertEqual(tickets[0]['quantity'],3000);self.assertEqual(tickets[0]['status'],'PARTIAL')
        self.assertEqual(tickets[0]['remainder_quantity'],2000);self.assertEqual(qty[0],3000)
        self.assertAlmostEqual(book.economic_cash,9965)
        self.assertEqual(book.bank_cash,0);self.assertEqual(set(book.pending),{'2026-01-02'})

    def test_board_and_odd_opposite_sides_consume_one_gross_budget(self):
        tickets=[self.ticket(),self.ticket(500,'BUY','ODD_INTRADAY',1)]
        fills,qty,book=self.execute(tickets,cash=20000)
        self.assertEqual(sum(x['quantity'] for x in fills),1500)
        self.assertEqual([x['quantity'] for x in fills],[1000,500])
        self.assertEqual(qty[0],3500)

    def test_capacity_must_not_promote_an_originally_unfunded_buy(self):
        tickets=[self.ticket(2000,'BUY')]
        fills,qty,book=self.execute(tickets,volume=1000,cash=10050,qty=0)
        self.assertEqual(fills,[]);self.assertEqual(qty[0],0)
        self.assertEqual(tickets[0]['filled_quantity'],0)

    def test_funding_rejection_does_not_consume_volume(self):
        tickets=[self.ticket(1000,'BUY'),self.ticket(1000,'SELL',ordinal=1)]
        tickets[0]['preopen_funded']=False
        fills,qty,book=self.execute(tickets,volume=1000,cash=20000)
        self.assertEqual(len(fills),1);self.assertEqual(fills[0]['side'],'SELL')
        self.assertEqual(fills[0]['quantity'],1000)

    def test_board_zero_allocation_terminal_odd_can_use_residue(self):
        tickets=[self.ticket(1000),self.ticket(500,'SELL','ODD_INTRADAY',1)]
        fills,qty,book=self.execute(tickets,volume=500)
        self.assertEqual(tickets[0]['status'],'VOLUME_EXHAUSTED')
        self.assertEqual(len(fills),1);self.assertEqual(fills[0]['quantity'],500)

    def test_zero_unknown_negative_volume_keeps_original_invalid_reason(self):
        for v in [0,np.nan,-1]:
            tickets=[self.ticket()];fills,_,_=self.execute(tickets,volume=v)
            self.assertEqual(fills,[]);self.assertEqual(tickets[0]['status'],'INVALID_BAR')

    def test_unsupported_oddlot_keeps_ticket_reservation_and_stale_reason(self):
        e=self.m.build_engine('UNSUPPORTED_ODDLOT_NO_FILL')
        tickets=[self.ticket(500,'BUY','ODD_INTRADAY')];reserve=tickets[0]['reserved_cash']
        fills,qty,_=self.execute(tickets,cash=20000,engine=e)
        self.assertEqual(fills,[]);self.assertEqual(len(tickets),1)
        self.assertEqual(tickets[0]['reserved_cash'],reserve)
        self.assertEqual(tickets[0]['status'],'UNSUPPORTED_ODDLOT')
        tickets=[self.ticket(500,'BUY','ODD_INTRADAY')];tickets[0]['status']='STALE_ACTION'
        self.execute(tickets,cash=20000,engine=e)
        self.assertEqual(tickets[0]['status'],'STALE_ACTION')

    def test_original_namespace_is_unchanged_and_large_volume_matches(self):
        original=rt.simulate.__globals__['execute_batch'];tickets=[self.ticket(1000)]
        oldtickets=copy.deepcopy(tickets)
        f,qty,book=self.execute(tickets,volume=10000)
        oldbook=rt.simulate.__globals__['SettlementBook'](0,['2025-12-30','2025-12-31','2026-01-02'])
        oldqty=np.array([4000.]);g=original(oldtickets,[[10,10.1,9.9,10]],[10000],oldqty,oldbook,'2025-12-30',.0035,'OHLC','preopen')
        self.assertIs(original,rt.simulate.__globals__['execute_batch'])
        self.assertIsNot(self.e.execute_batch,original)
        for name in ['quantity','price','fee','notional','event_time']:
            self.assertEqual(f[0][name],g[0][name])
        np.testing.assert_array_equal(qty,oldqty);self.assertEqual(book.pending,oldbook.pending)

    def test_partial_verifier_retains_requested_and_rejects_bad_remainder(self):
        tickets=[self.ticket()];fills,_,_=self.execute(tickets)
        self.m.validate_partial_ticket(tickets[0],fills[0])
        with self.assertRaises(ValueError):self.m.validate_partial_ticket(tickets[0],dict(fills[0],quantity=3001))
        with self.assertRaises(ValueError):self.m.validate_partial_ticket(dict(tickets[0],remainder_quantity=0),fills[0])

    def test_same_preopen_orders_and_reservations_ignore_today_volume(self):
        from test_continuation_20261027 import ContinuationTests
        p,w,cal,cfg=ContinuationTests.fixture();p['actions'][:]=1
        a=self.e.simulate(p,w,.0035,cfg,cal,funding='preopen',integer=True,allow_forward=True)
        changed=copy.deepcopy(p);changed['volume'][1]=10
        b=self.e.simulate(changed,w,.0035,cfg,cal,funding='preopen',integer=True,allow_forward=True)
        day=str(p['dates'][1]);fields=['code','side','quantity','limit_price','reserved_cash','venue','ticket_id']
        self.assertEqual([{k:o[k] for k in fields} for o in a['orders'] if o['date']==day],
                         [{k:o[k] for k in fields} for o in b['orders'] if o['date']==day])

    def test_split_own_scenario_continuation_has_same_arrays_and_pending(self):
        from test_continuation_20261027 import ContinuationTests
        p,w,cal,cfg=ContinuationTests.fixture();p['volume'][:]=1500
        whole=self.e.simulate(p,w,.0035,cfg,cal,funding='preopen',integer=True,allow_forward=True)
        n=5;small={k:v if k=='codes' else v[:n] for k,v in p.items()}
        prefix=self.e.simulate(small,w[:n],.0035,cfg,cal,funding='preopen',integer=True)
        prefix['execution_stress']=self.e.binding
        result=self.m.continue_engine(self.e,p,w,cfg,cal,prefix)
        for name in ['nav','cash','bank_cash','receivables','payables','fees','fill_count']:
            np.testing.assert_array_equal(whole[name],result[name])
        self.assertEqual(whole['state']['pending'],result['state']['pending'])

    def test_partial_ledger_validator_accepts_real_partial_and_rejects_quantity_tamper(self):
        from test_continuation_20261027 import ContinuationTests
        import tempfile
        p,w,cal,cfg=ContinuationTests.fixture();p['volume'][:]=1500
        result=self.e.simulate(p,w,.0035,cfg,cal,funding='preopen',integer=True,allow_forward=True)
        previous=rt.ledger_storage.OUT
        try:
            with tempfile.TemporaryDirectory(dir=ROOT/'DATA/local') as tmp:
                folder=Path(tmp);rt.ledger_storage.OUT=folder
                rt.save_result(result,folder,{'synthetic_fixture':True},'fullperiod')
                proof=self.m.verify_partial_ledger({'name':'fixture','cap':15,'cost_bps':35,'path':'OHLC','funding':'preopen','integer':True},p,cal,folder,'FULL_RECORDED_TAPE_ENVELOPE')
                self.assertTrue(proof['accounting_causal_fills_due_dates_caps_and_attribution_passed'])
                import json,hashlib,pandas as pd
                f=pd.read_csv(folder/'fills.csv.gz',dtype={'code':str},float_precision='round_trip')
                f.loc[0,'quantity']+=1000;f.to_csv(folder/'fills.csv.gz',index=False)
                complete=json.loads((folder/'COMPLETE.json').read_text(encoding='utf8'))
                complete['files']['fills.csv.gz']=hashlib.sha256((folder/'fills.csv.gz').read_bytes()).hexdigest()
                (folder/'COMPLETE.json').write_text(json.dumps(complete),encoding='utf8')
                with self.assertRaises(ValueError):
                    self.m.verify_partial_ledger({'name':'fixture','cap':15,'cost_bps':35,'path':'OHLC','funding':'preopen','integer':True},p,cal,folder,'FULL_RECORDED_TAPE_ENVELOPE')
        finally:rt.ledger_storage.OUT=previous

    def test_real_controller_and_planner_checkpoint_restores_exact_own_state(self):
        from test_continuation_20261027 import ContinuationTests,feature_fixture,P3,rules
        from strong_recycle_20261026 import StrongRecycleController
        from c1_integrate_20261016.integration_planner import IntegrationPlanner
        import target_research_20261026 as t
        p,w,cal,cfg=ContinuationTests.fixture();p['volume'][:]=1500
        f=feature_fixture('BGGUGGGN');long=np.tile([.1,.9],(len(w),1));ready=np.ones(len(w),bool)
        recipe=dict(kind='dynamic',source='core_market',threshold=-.05,high=.75,low=0.,market_gate=True)
        def chain():
            base=P3(f,p['codes'],recipe,long,ready);probe=rules.Controller(base,dict(kind='probe',destination='cash'))
            stock=np.ones_like(w,dtype=np.uint8);ctrl=StrongRecycleController(probe,stock,np.ones(len(w),bool),0)
            original=IntegrationPlanner(p['codes'],dict(exit_first=True,stable_gate=.05,parking_max=.2),'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
            planner=t.frozen_quality(True)(original,stock,p['dates'],first_only=True)
            return ctrl,planner
        c,a=chain();whole=self.e.simulate(p,w,.0035,cfg,cal,funding='preopen',integer=True,allow_forward=True,controller=c,planner=a)
        c,a=chain();n=5;small={k:v if k=='codes' else v[:n] for k,v in p.items()}
        prefix=self.e.simulate(small,w[:n],.0035,cfg,cal,funding='preopen',integer=True,controller=c,planner=a)
        prefix['execution_stress']=self.e.binding;state=self.m.decision_snapshot(c,a)
        freshc,fresha=chain();self.m.restore_decisions(freshc,fresha,state)
        result=self.m.continue_engine(self.e,p,w,cfg,cal,prefix,freshc,fresha)
        np.testing.assert_array_equal(whole['nav'],result['nav'])
        self.assertEqual(whole['orders'],result['orders'])
        with self.assertRaises(ValueError):self.m.restore_decisions(freshc,fresha,state[:-1])
        bad=copy.deepcopy(state);bad[1].pop('restore')
        self.assertIn('_source_exposure',bad[1])
        with self.assertRaises(ValueError):self.m.restore_decisions(freshc,fresha,bad)


if __name__=='__main__':unittest.main()
