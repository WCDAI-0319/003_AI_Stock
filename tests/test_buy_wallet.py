"""Synthetic BUY hooks; never read stock panels or rerun a published wallet."""
from pathlib import Path
import sys,unittest,copy
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'CODE/c1_buy_wallet_20261016'));sys.path.insert(0,str(ROOT/'CODE/c1_cost35_20261016'))
from test_p1_capital import CFG
from study_cost import old
from engine_activation import SettlementBook,map_tickets,execute_batch

class BuyWalletTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue((ROOT/'CODE/c1_buy_wallet_20261016/hooks.py').exists(),'BUY wallet hooks not implemented')
        import hooks
        self.h=hooks;self.day='2025-01-03';self.cal=['2025-01-02','2025-01-03','2025-01-06','2025-01-07','2025-01-08','2025-01-09']
    def order(self,side='BUY',index=1,price=9.9,q=100,**extra):
        return dict(index=index,code=['0050','1001','1002'][index],side=side,quantity=q,limit_price=price,reserved_cash=q*price*1.0035 if side=='BUY' else 0,fee_rate=.0035,lower_limit=9.,upper_limit=11.,preopen_funded=True,**extra)
    def execute(self,raw,bars,mode='IDEAL',volume=None,qty=None):
        batch=map_tickets(raw,self.day,15);q=np.zeros(3) if qty is None else np.array(qty,float);book=SettlementBook(10000,self.cal);v=np.ones(3)*1e6 if volume is None else volume
        fills=(self.h.execute_ideal if mode=='IDEAL' else execute_batch)(batch,np.array(bars,float),v,q,book,self.day,.0035,'OHLC','preopen')
        return fills,batch,q,book
    def test_scene_exclusivity_residue_recovery_and_parking(self):
        f=self.h.entry_scene
        self.assertEqual(f(0,1,1,1,False),'first_entry')
        self.assertEqual(f(1e-7,1,1,1,False),'add_existing')
        self.assertEqual(f(0,.2,.5,.25,False),'risk_recovery')
        self.assertEqual(f(0,.2,1,.75,False),'risk_recovery')
        self.assertEqual(f(0,0,1,1,True),'parking_ETF')
    def test_ideal_only_no_touch_and_preserves_already_favorable_quote(self):
        bars=[[10,10.5,9.5,10],[12,13,11.5,12],[9.5,10.2,9.4,10]]
        normal,_,_,_=self.execute([self.order(),self.order(index=2)],bars,'F0')
        fills,batch,q,book=self.execute([self.order(),self.order(index=2)],bars)
        self.assertEqual(len(normal),1);self.assertEqual(len(fills),2)
        a=next(x for x in fills if x['index']==1);b=next(x for x in fills if x['index']==2)
        self.assertTrue(a['assumed_fill']);self.assertAlmostEqual(a['price'],9.9)
        self.assertAlmostEqual(a['ordinary_low_minus_limit'],1.6)
        self.assertFalse(b['assumed_fill']);self.assertEqual(b['price'],normal[0]['price'])
        self.assertAlmostEqual(book.economic_cash,10000-sum(x['notional']+x['fee'] for x in fills))
    def test_ideal_cannot_force_event_invalid_locked_or_venue_failure(self):
        for label in ['STALE_ACTION','STALE_MARK','ZERO','LOCKED','VENUE']:
            batch=map_tickets([self.order()],self.day,15);bars=np.array([[10,10,10,10],[12,13,11.5,12],[10,10,10,10]],float);vol=np.ones(3)*1000
            if label.startswith('STALE'):batch[0]['status']=label
            if label=='ZERO':vol[1]=0
            if label=='LOCKED':bars[1]=11.;batch[0]['upper_limit']=11.
            if label=='VENUE':batch[0]['venue']='ODD_AFTERHOURS';bars[1]=[10,11,9.8,10.2]
            fills=self.h.execute_ideal(batch,bars,vol,np.zeros(3),SettlementBook(10000,self.cal),self.day,.0035,'OHLC','preopen')
            self.assertFalse(fills,label)
    def test_sell_math_unchanged_and_unfunded_buy_not_activated(self):
        bars=[[10,10.5,9.5,10],[12,13,11.5,12],[10,11,9.8,10]];raw=[self.order('SELL',index=2,price=10)]
        normal=self.execute(raw,bars,'F0',qty=[0,0,100]);ideal=self.execute(raw,bars,qty=[0,0,100]);self.assertEqual(normal[0][0]['price'],ideal[0][0]['price']);self.assertEqual(normal[3].economic_cash,ideal[3].economic_cash)
        batch=map_tickets([self.order()],self.day,15);batch[0]['preopen_funded']=False
        self.assertFalse(self.h.execute_ideal(batch,np.array(bars),np.ones(3)*1000,np.zeros(3),SettlementBook(10000,self.cal),self.day,.0035,'OHLC','preopen'))
    def test_f1_changes_band_before_funding_and_preserves_sell(self):
        codes=['0050','1001','1002'];policy={};cfg=dict(CFG,quantity_reference='limit',execution_buy_band=.99);q=np.array([0.,0.,100.]);marks=np.array([10.,10.,10.]);w=np.array([0.,.8,0.]);ctrl=self.h.SceneController(None,3)
        original=old.frcs.p4.p3.CapitalPlanner(codes,policy,'ranked_cash');p=self.h.ScenePlanner(old.frcs.p4.p3.CapitalPlanner(codes,policy,'ranked_cash'),ctrl,'F1');args=(q,marks,1000.,w,.0035,cfg,8,1000.,self.day)
        baseline=original.plan(*args);result=p.plan(*args);buy=next(x for x in result if x['side']=='BUY');self.assertEqual(buy['entry_scene'],'first_entry');self.assertEqual(buy['limit_price'],10.)
        self.assertLessEqual(sum(x['reserved_cash'] for x in result),1000.+1e-6);self.assertLessEqual(len(map_tickets(result,self.day,15)),15)
        sell=next(x for x in result if x['side']=='SELL');old_sell=next(x for x in baseline if x['side']=='SELL')
        for k in ['quantity','limit_price','reserved_cash']:self.assertEqual(sell[k],old_sell[k])
        q[1]=.1;p2=self.h.ScenePlanner(old.frcs.p4.p3.CapitalPlanner(codes,policy,'ranked_cash'),ctrl,'F1');b=next(x for x in p2.plan(*args) if x['side']=='BUY');self.assertEqual(b['entry_scene'],'add_existing');self.assertAlmostEqual(b['limit_price'],9.9)
    def test_new_inventory_drives_later_original_exit_in_same_account(self):
        dates=np.array(self.cal[:4]);close=np.array([[10,10],[10,12],[10,12],[10,12]],float);panel=dict(dates=dates,codes=np.array(['0050','1001']),open=close,high=close+.5,low=close-.2,close=close,volume=np.ones_like(close)*1e6,actions=np.ones_like(close),eligible=np.ones_like(close,bool));targets=np.array([[0,1],[0,0],[0,0],[0,0]],float)
        cfg=dict(CFG,action_budget=8,quantity_reference='limit',execution_buy_band=.99,execution_sell_band=1.)
        ctrl=self.h.SceneController(None,2);plan=self.h.ScenePlanner(old.frcs.p4.p3.CapitalPlanner(panel['codes'],{},'ranked_cash'),ctrl,'IDEAL')
        result=self.h.simulate_ideal(panel,targets,.0035,cfg,self.cal,funding='preopen',planner=plan,controller=ctrl)
        buys=[x for x in result['fills'] if x['side']=='BUY'];sells=[x for x in result['fills'] if x['side']=='SELL'];self.assertTrue(buys and sells);self.assertEqual(sum(x['quantity'] for x in buys),sum(x['quantity'] for x in sells));self.assertGreater(result['nav'][-1],1e6)
        self.assertTrue(all(x['entry_scene']=='first_entry' for x in buys));self.assertLessEqual(result['order_count'].max(),15)

    def test_validation_roundoff_does_not_allow_economic_overspend(self):
        self.assertTrue(hasattr(self.h,'check_validation_cash'),'private validation roundoff repair missing')
        cash=768384548.1142325;roundoff=np.nextafter(np.nextafter(cash,np.inf),np.inf)
        self.h.check_validation_cash(roundoff,cash)
        with self.assertRaises(AssertionError):self.h.check_validation_cash(cash+.01,cash)

    def test_neutral_annotation_wrapper_keeps_original_plans(self):
        codes=['0050','1001','1002'];q=np.array([12.,0.,777.]);marks=np.array([20.,35.,40.]);w=np.array([0.,.8,0.]);cfg=dict(CFG,execution_buy_band=.99,quantity_reference='limit')
        for mode in ['IDEAL','F0']:
            for confirmed in [0.,1000.,100000.]:
                args=(q,marks,10000.,w,.0035,cfg,8,confirmed,self.day);base=old.frcs.p4.p3.CapitalPlanner(codes,{},'ranked_cash').plan(*args);wrapped=self.h.ScenePlanner(old.frcs.p4.p3.CapitalPlanner(codes,{},'ranked_cash'),self.h.SceneController(None,3),mode).plan(*args)
                self.assertEqual(base,[{k:x[k] for k in base[i]} for i,x in enumerate(wrapped)])
    def test_f1_large_universe_real_split_ticket_cap(self):
        codes=['0050']+[str(1000+i) for i in range(20)];n=len(codes);marks=np.ones(n)*10;w=np.r_[0.,np.ones(20)/20];p=self.h.ScenePlanner(old.frcs.p4.p3.CapitalPlanner(codes,{},'ranked_cash'),self.h.SceneController(None,n),'F1');cfg=dict(CFG,quantity_reference='limit',execution_buy_band=.99)
        result=p.plan(np.zeros(n),marks,1234567.,w,.0035,cfg,8,1234567.,self.day);tickets=map_tickets(result,self.day,15)
        self.assertEqual(len(tickets),15);self.assertLessEqual(sum(x['reserved_cash'] for x in result),1234567.);self.assertTrue(all(x['limit_price']==10 for x in result))
