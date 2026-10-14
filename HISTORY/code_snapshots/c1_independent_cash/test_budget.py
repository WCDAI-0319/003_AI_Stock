import unittest
import numpy as np
import execution_cash
import execution_budget as budget

class VoluntaryBudgetTests(unittest.TestCase):
    def test_higher_permission_can_exactly_replicate_lower_budget(self):
        qty=np.r_[np.ones(20)*5,np.zeros(20)];marks=np.full(40,10.);weights=np.r_[np.zeros(20),np.ones(20)/20]
        for priority in ['sell_first','buy_first','balanced']:
            for allocation in ['sequential','proportional']:
                c=dict(priority=priority,allocation=allocation,cash_mode='park',cash_etf_index=0,
                    execution_buy_band=.99,execution_sell_band=1.02,execution_min_error=.002)
                lower=execution_cash.plan_orders(qty,marks,300.,weights,.001,{**c,'max_orders':15})
                for cap in [20,25,30]:
                    self.assertEqual(lower,budget.plan_orders(qty,marks,300.,weights,.001,{**c,'max_orders':cap,'action_budget':15}))

    def test_invalid_internal_budget_and_baseline_identity(self):
        q=np.zeros(40);m=np.full(40,10.);w=np.ones(40)/40
        for cap in [15,20,25,30]:
            c=dict(max_orders=cap,allocation='proportional')
            self.assertEqual(budget.plan_orders(q,m,1000.,w,.001,c),execution_cash.plan_orders(q,m,1000.,w,.001,c))
            for value in [-1,cap+1,15.5]:
                with self.assertRaises(ValueError):budget.plan_orders(q,m,1000.,w,.001,{**c,'action_budget':value})

if __name__=='__main__':unittest.main()
