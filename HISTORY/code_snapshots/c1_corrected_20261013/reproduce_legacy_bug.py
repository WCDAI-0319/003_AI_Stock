"""Tiny synthetic diagnosis only; no historical data or future panel read."""
import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'c1_independent_cash'))
import contingent_cash

class LegacyChronology(unittest.TestCase):
    def test_later_sale_cannot_fund_a_morning_open_buy(self):
        panel = dict(dates=np.array(['2017-01-03','2017-01-04']), codes=np.array(['1101','1102']))
        panel.update(open=np.array([[100.,100.],[100.,98.]]),
                     high=np.array([[100.,100.],[105.,105.]]),
                     low=np.array([[100.,100.],[95.,96.]]),
                     close=np.array([[100.,100.],[104.,104.]]),
                     volume=np.full((2,2),1e6), actions=np.ones((2,2)))
        state=dict(qty=np.array([100.,0.]), cash=0., marks=np.array([100.,100.]))
        cfg=dict(max_orders=2, execution_buy_band=.99, execution_sell_band=1.02,
                 execution_min_error=.001, planned_funding='whole_targets')
        result=contingent_cash.simulate(panel, np.array([[0.,1.],[0.,1.]]), 0.,
              cfg=cfg, max_orders=2, start=1, state=state, detailed=True)
        buy=next(f for f in result['fills'] if f['side']=='BUY')
        self.assertNotEqual(buy['price'],98.,'A sell that requires a later 102 touch funded an earlier 98 opening price')

if __name__=='__main__': unittest.main()
