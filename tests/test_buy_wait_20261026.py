import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
import target_research_20261026 as t
from buy_wait_20261026 import BuyWaitPlanner,next_wait,reorder_buys

def intent(i,side='BUY',q=10):
    return dict(index=i,code=['0050','A','B','C'][i],side=side,quantity=q,qty=q,limit_price=10.,limit=10.,reserved_cash=q*10*1.0035 if side=='BUY' else 0.,fee_rate=.0035,lower_limit=9.,upper_limit=11.)

class BuyWaitTests(unittest.TestCase):
    def test_only_complete_resource_exclusion_ages_and_submission_resets(self):
        np.testing.assert_array_equal(next_wait([9,2,4,7],[True]*4,[False,False,True,False],[False,True,True,False],0),[0,3,0,0])
    def test_wait_priority_preserves_sell_and_etf_slots_and_nonbinding(self):
        original=[intent(1,'SELL'),intent(2),intent(0),intent(3)]
        self.assertEqual(reorder_buys(original,[0,0,0,5],0,False),original)
        reordered=reorder_buys(original,[0,0,0,5],0,True)
        self.assertEqual([x['index'] for x in reordered],[1,3,0,2])
    def planners(self,n):
        row=t.read(t.D/'HISTORICAL_RESULT_confirmed_regime_quality.json')
        policy=row['fingerprint']['applied_policy'];cfg=row['fingerprint']['settings']['cfg']
        codes=['0050','A','B','C'];dates=[f'2020-01-{j+1:02}' for j in range(n)]
        mk=lambda:t.IntegrationPlanner(codes,policy,'ranked_cash',dict(kind='ticket_quota',sell_tickets=6))
        stock=np.ones((n,4),np.uint8)
        return t.frozen_quality()(mk(),stock,dates),BuyWaitPlanner(mk(),stock,dates,t.frozen_quality().apply.__globals__['qualify_errors']),cfg,dates
    def test_nonbinding_matches_original_every_order_with_nonzero_wait(self):
        old,new,cfg,dates=self.planners(1);new.wait[:]=[0,0,10,0]
        args=(np.zeros(4),np.ones(4)*10,1e6,np.array([0,.3,.2,.1]),.0035,cfg,cfg['max_orders'],1e6,dates[0])
        self.assertEqual(old.plan(*args),new.plan(*args))
        np.testing.assert_array_equal(new.wait,[0]*4)
    def test_cash_exclusion_only_changes_next_day_and_never_uses_fills(self):
        old,new,cfg,dates=self.planners(2)
        w=np.array([0,.5,.3,.2]);args=(np.zeros(4),np.ones(4)*10,1e6,w,.0035,cfg,cfg['max_orders'],10000.)
        first=new.plan(*args,dates[0])
        self.assertEqual(old.plan(*args,dates[0]),first)
        self.assertEqual([x['code'] for x in first],['A'])
        np.testing.assert_array_equal(new.wait,[0,0,1,1])
        second=new.plan(*args,dates[1]);self.assertEqual([x['code'] for x in second],['B'])
        self.assertLessEqual(sum(x['reserved_cash'] for x in second),10000.+1e-6)

if __name__=='__main__':unittest.main()
