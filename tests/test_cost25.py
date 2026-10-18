"""Fixed25bps affects actual reservations/fees; cost labels alone are insufficient."""
from pathlib import Path
import sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CODE/cost25_20261019'))
import study_cost25 as s

class Cost25Tests(unittest.TestCase):
    def panel(self):
        dates=np.array(['2025-01-02','2025-01-03','2025-01-06']);x=np.ones((3,1))*10.
        return dict(dates=dates,codes=np.array(['0050']),open=x,high=x+1,low=x-1,close=x,volume=np.ones_like(x)*10000,actions=np.ones_like(x),eligible=np.ones_like(x,bool))
    def test_actual_fee_reservation_and_gross_t2(self):
        class Planner:
            policy={}
            def plan(self,q,m,c,w,fee,cfg,budget,confirmed,day):
                self.fee=fee
                if day!='2025-01-03':return []
                return [dict(index=0,side='BUY',quantity=1000.,qty=1000.,limit_price=10.,limit=10.,reserved_cash=10000*(1+fee),lower_limit=9.,upper_limit=11.)]
        p=Planner();panel=self.panel();cfg=dict(max_orders=15,action_budget=8)
        r=s.simulate25(panel,np.ones((3,1)),cfg,['2025-01-02','2025-01-03','2025-01-06','2025-01-07','2025-01-08'],path='OHLC',funding='preopen',initial_capital=1e6,integer=True,odd_lots=True,planner=p)
        self.assertEqual(p.fee,.0025);self.assertEqual(r['fills'][0]['fee'],25.)
        self.assertEqual(r['planned_buy_commitment'][1],10025.);self.assertEqual(r['payables'][1],10025.);self.assertEqual(r['bank_cash'][1],1e6)
        self.assertEqual(r['nav'][1],999975.);self.assertEqual(len(r['orders']),1)
    def test_fixed_scope_rejects_other_path_or_cost(self):
        with self.assertRaises(ValueError):s.simulate25(self.panel(),np.ones((3,1)),dict(max_orders=15),[],path='OLHC',funding='preopen',initial_capital=1e6)
        self.assertEqual(s.BPS,25);self.assertEqual(s.FEE,.0025)
    def test_old_and_current_probe_controller_binding_is_identical(self):
        self.assertIs(s.base.prior.cost.old.Controller,s.base.prior.cost.old.frcs.Controller)
    def test_matrix_has_seven_unique_cases_and_no_new_compact_replay(self):
        expected={(n,sc) for n in s.NAMES for sc in s.SCENARIOS}|{('0050','F0')}
        self.assertEqual(set(s.matrix()),expected);self.assertEqual(len(s.matrix()),7)
        self.assertEqual(set(s.missing_cases()),expected-{('RISK_probe','F0'),('risk_quota6_original','F0')})
if __name__=='__main__':unittest.main()
