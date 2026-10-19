"""Fixed recovery price changes before sizing; synthetic only."""
from pathlib import Path
from types import SimpleNamespace
import sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'CODE/h2_20261019'));sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
from study_cost import old
from test_p1_capital import CFG
from engine_activation import map_tickets

class H2Tests(unittest.TestCase):
    def setUp(self):
        from recovery import RecoveryPlanner,recovery_scene
        self.P=RecoveryPlanner;self.scene=recovery_scene;self.codes=['0050','1001','1002'];self.cfg=dict(CFG,execution_buy_band=.99,quantity_reference='limit')
    def test_original_scene_priority_partial_increasing_and_unknown(self):
        s=self.scene
        for qty in [0.,100.]:
            self.assertEqual(s(qty,.3,.5,.5),'risk_recovery')
            self.assertEqual(s(qty,.3,1.,.75),'risk_recovery')
            self.assertEqual(s(qty,.3,.5,.5,True),'parking_ETF')
        self.assertEqual(s(0,.3,1,1),'first_entry');self.assertEqual(s(10,.3,1,1),'add_existing')
        self.assertNotEqual(s(0,.3,0,0),'risk_recovery');self.assertNotEqual(s(0,0,.5,.25),'risk_recovery')
        self.assertEqual(s(0,.3,np.nan,.25),'UNKNOWN_RESTORE');self.assertEqual(s(0,.3,1,np.nan),'UNKNOWN_RESTORE')
        self.assertEqual(s(0,.3,.5,np.nan),'risk_recovery')
    def make(self,capital,restore,previous,qty,cash=10000.,confirmed=10000.,weights=None):
        ctrl=SimpleNamespace(restore=np.array(restore),previous_restore=np.array(previous))
        changes=dict(kind='ticket_quota',sell_tickets=6)
        if capital.endswith('_original'):changes['parking_gate']='original'
        base=(old.frcs.p4.p3.CapitalPlanner(self.codes,{},'ranked_cash') if capital=='p3' else old.IntegrationPlanner(self.codes,{},'ranked_cash',changes))
        p=self.P(base,ctrl);w=np.array([0,.4,.3]) if weights is None else np.array(weights)
        args=(np.array(qty,float),np.ones(3)*10,cash,w,.0035,self.cfg,8,confirmed,'2025-01-03')
        return p,p.plan(*args)
    def test_all_recovery_buys_including_held_and_zero_reprice_before_sizing(self):
        for capital in ['p3','quota6','quota6_original']:
            p,o=self.make(capital,[1,.5,1],[1,.25,.75],[0,0,10]);buy=[x for x in o if x['side']=='BUY']
            self.assertEqual(len(buy),2)
            self.assertTrue(all(x['entry_scene']=='risk_recovery' and x['limit_price']==10 for x in buy))
            self.assertTrue(all(x['h2_applied'] for x in buy));self.assertTrue(all(x['quantity']<=x['original_raw_quantity']+1e-8 for x in buy))
            self.assertLessEqual(sum(x['reserved_cash'] for x in o),10000+1e-6)
            self.assertLessEqual(len(map_tickets(o,'2025-01-03',15)),15)
        # Actual F0 uses mark sizing: raw demand stays fixed; higher reserve can
        # reduce funded shares. The earlier loop also covers the limit mode.
        self.cfg=dict(self.cfg,quantity_reference='mark')
        p,new=self.make('quota6_original',[1,.5,1],[1,.25,1],[0,0,0],confirmed=2000)
        _,base=self.make('quota6_original',[1,1,1],[1,1,1],[0,0,0],confirmed=2000)
        a=next(x for x in new if x['side']=='BUY');b=next(x for x in base if x['side']=='BUY')
        self.assertEqual(a['original_raw_quantity'],400);self.assertLess(a['quantity'],b['quantity']);self.assertLessEqual(a['reserved_cash'],2000)
    def test_normal_first_add_and_unknown_keep_original_f0_band(self):
        for restore,previous in [([1,1,1],[1,1,1]),([1,np.nan,1],[1,1,np.nan])]:
            p,o=self.make('p3',restore,previous,[0,0,10])
            self.assertTrue(all(abs(x['limit_price']-9.9)<1e-10 and not x['h2_applied'] for x in o if x['side']=='BUY'))
    def test_unfilled_sale_gives_no_buy_credit_and_sell_unchanged(self):
        for capital in ['p3','quota6','quota6_original']:
            p,o=self.make(capital,[1,.5,1],[1,.25,1],[0,0,100],cash=0,confirmed=0,weights=[0,1,0])
            self.assertFalse(any(x['side']=='BUY' for x in o));self.assertTrue(any(x['side']=='SELL' for x in o))
            self.assertTrue(all(not x['h2_applied'] for x in o));self.assertTrue(any(x['h2_applied'] and x['unsubmitted_reason']=='NO_PREOPEN_FUNDING_OR_LOT' for x in p.events))
    def test_parking_is_not_recovery_and_controller_called_once(self):
        from recovery import SceneController
        class C:
            restore=np.array([.5,.5,1.]);calls=0
            def decide(self,*args):self.calls+=1;return args[1],args[3],{}
        c=C();wrapped=SceneController(c,3);wrapped.decide(1,np.ones(3)/3,1000,{});self.assertEqual(c.calls,1)
        self.assertEqual(self.scene(0,.3,.5,.25,True),'parking_ETF')
        ctrl=SimpleNamespace(restore=np.array([.5,.5,1.]),previous_restore=np.array([.25,.25,1.]))
        policy=dict(parking_max=.2,parking_buffer=.01,parking_min_error=.002,parking_buy_band=.98)
        original=old.IntegrationPlanner(self.codes,policy,'ranked_cash',dict(kind='ticket_quota',sell_tickets=6,parking_gate='original'))
        p=self.P(original,ctrl);o=p.plan(np.zeros(3),np.ones(3)*10,10000.,np.array([0,.95,0]),.0035,self.cfg,8,10000.,'2025-01-03')
        parked=next(x for x in o if x.get('parking_intent'));self.assertEqual(parked['entry_scene'],'parking_ETF');self.assertFalse(parked['h2_applied']);self.assertAlmostEqual(parked['limit_price'],9.8)

if __name__=='__main__':unittest.main()
