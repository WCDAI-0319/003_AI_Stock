import unittest
import numpy as np
from execution_policy import Planner,LocalRisk

CFG=dict(max_orders=15,action_budget=8,execution_buy_band=.99,execution_sell_band=1.,execution_min_error=.01,
    buy_min_error=.02,sell_min_error=.01,priority='balanced',quantity_reference='mark',cash_mode='none',allocation='proportional',planned_funding='whole_targets')

class ExecutionTests(unittest.TestCase):
    def test_unfilled_planned_sell_cannot_fund_parking(self):
        p=Planner(['0050','1234'],dict(parking_max=.2,parking_buffer=0.,exit_band=1.))
        q=np.array([0.,1000.]);m=np.array([100.,10.]);w=np.array([0.,.95])
        # Primary reduction creates a large SELL; only1000confirmed cash is usable.
        w[1]=.90
        o=p.plan(q,m,1000.,w,.001,dict(CFG,sell_min_error=.001),8,1000.,'2025-01-02')
        self.assertTrue(any(x['side']=='SELL' for x in o))
        self.assertLessEqual(sum(x['reserved_cash'] for x in o if x['side']=='BUY'),1000.+1e-7)

    def test_parking_does_not_reuse_primary_reservation(self):
        p=Planner(['0050','1234'],dict(parking_max=.2,parking_buffer=0.))
        o=p.plan(np.array([0.,0.]),np.array([100.,10.]),1000.,np.array([0.,1.]),.001,CFG,8,1000.,'2025-01-02')
        parking=sum(x['reserved_cash'] for x in o if x.get('parking_intent') and x['side']=='BUY')
        primary=sum(x['reserved_cash'] for x in o if not x.get('parking_intent') and x['side']=='BUY')
        self.assertLessEqual(primary+parking,1000.+1e-7)

    def test_etf_release_cannot_prefund_same_batch_core_buys(self):
        p=Planner(['0050','1234'],dict(parking_max=.2,parking_buffer=0.))
        o=p.plan(np.array([50.,0.]),np.array([10.,10.]),0.,np.array([0.,1.]),.001,CFG,8,0.,'2025-01-02')
        self.assertTrue(any(x['side']=='SELL' and x['index']==0 for x in o))
        self.assertEqual(sum(x['reserved_cash'] for x in o if x['side']=='BUY'),0.)

    def test_split_ticket_cap_including_parking(self):
        from engine_activation import map_tickets
        p=Planner(['0050','1234','5678'],dict(parking_max=.2,parking_buffer=0.))
        c=dict(CFG,max_orders=3,action_budget=3)
        o=p.plan(np.array([0.,1234.,2345.]),np.array([100.,10.,20.]),10000.,np.array([0.,.5,.5]),.001,c,3,10000.,'2025-01-02')
        for x in o:x.update(code=p.codes[x['index']],fee_rate=.001)
        self.assertLessEqual(len(map_tickets(o,'2025-01-02',3)),3)

    def test_local_lowvol_keeps_normal_c1_weights(self):
        f={k:np.ones(64)*100 for k in ['market','market_ma60','market_ma20','shadow','shadow_ma20']}
        for k in ['market_r10','market_r20','shadow_r10','shadow_r20','market_dd60','volatility20']:f[k]=np.zeros(64)
        f['stock_vol20']=np.tile([.02,.01,.05],(64,1))
        c=LocalRisk(f,['0050','1234','5678'],dict(name='local_lowvol',cut=.5,lowvol=True,etf_mix=.25))
        w,_,info=c.decide(61,np.array([0.,.8,.2]),1e6,CFG)
        np.testing.assert_array_equal(w,[0.,.8,.2]);self.assertFalse(info['risk_active'])

    def test_fresh_wallet_relative_is_unknown_not_zero(self):
        f={k:np.ones(64)*100 for k in ['market','market_ma60','market_ma20','shadow','shadow_ma20']}
        for k in ['market_r10','market_r20','shadow_r10','shadow_r20','market_dd60','volatility20']:f[k]=np.zeros(64)
        f['market_r20'][:]=.2;f['stock_vol20']=np.ones((64,2))*.02
        c=LocalRisk(f,['0050','1234'],dict(name='local',cut=.5,lowvol=True,etf_mix=.5))
        _,_,info=c.decide(61,np.array([0.,1.]),1e6,CFG)
        self.assertIsNone(info['wallet_return20']);self.assertFalse(info['risk_active'])

    def test_exact_buy_threshold_releases_parking_etf(self):
        p=Planner(['0050','1234'],dict(parking_max=.2,parking_buffer=0.))
        o=p.plan(np.array([100.,4900.]),np.array([10.,10.]),0.,np.array([0.,1.]),.001,CFG,8,0.,'2025-01-02')
        self.assertTrue(any(x['side']=='SELL' and x['index']==0 for x in o))

    def test_exit_first_preserves_other_balanced_order(self):
        p=Planner(['0050','1234','5678'],dict(exit_first=True))
        q=np.array([500.,1000.,0.]);m=np.array([10.,10.,10.]);w=np.array([.2,.3,.5])
        o=p.plan(q,m,5000.,w,.001,CFG,8,5000.,'2025-01-02')
        sides=[x['side'] for x in o]
        self.assertEqual(sides[:2],['SELL','BUY'])

    def test_price_reentry_does_not_wait_old_wallet_peak(self):
        f={k:np.ones(70)*100 for k in ['market','market_ma60','market_ma20','shadow','shadow_ma20']}
        for k in ['market_r10','market_r20','shadow_r10','shadow_r20','market_dd60','volatility20']:f[k]=np.zeros(70)
        f['market_r10'][:]=.03;f['shadow_r10'][:]=.04;f['stock_vol20']=np.ones((70,2))*.02
        c=LocalRisk(f,['0050','1234'],dict(name='local',cut=.5,severe_cut=.25,confirmation=2,reentry_step=.25))
        c.nav=[1e6]*21;c.peak=1e6
        c.decide(61,np.array([0.,1.]),.8e6,CFG)
        self.assertTrue(c.active)
        for t in range(62,68):c.decide(t,np.array([0.,1.]),.8e6,CFG)
        self.assertFalse(c.active);self.assertEqual(c.cap,1.)

if __name__=='__main__':unittest.main()
