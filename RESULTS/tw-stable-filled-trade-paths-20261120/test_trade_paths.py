"""Regression checks for the isolated next-session model and reporting clock."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import numpy as np
import pandas as pd

from trade_paths import checkpoints, paths, sell_charges, session_sale


def fake_model(length=24):
    close = np.full((length,1), 20.)
    model = SimpleNamespace(dates=pd.date_range("2020-01-01",periods=length).strftime("%Y-%m-%d").to_numpy(),
                            ci={"0001":0}, panel={"close":close},
                            normal_action=np.ones_like(close,dtype=bool),valid=np.ones_like(close,dtype=bool))
    model.probe = Mock(return_value=dict(filled_qty=1000.,fill_notional=20_000.,fill_fee=88.5,
                                        vwap=20.,prior20_avg_volume=100_000.,ticket_status="FILLED"))
    return model


def snapshot(quantity=1000,original_exit=False):
    return dict(episode_id=1,code="0001",session=0,age=0,quantity=quantity,buy_cost=20_000.,
                sell_proceeds=0.,mark=20.,stale=False,action_days=0,original_exit=original_exit)


class TradePathTest(unittest.TestCase):
    def test_fees_by_ticket(self):
        self.assertAlmostEqual(sell_charges(1001,10),51.03)

    def test_signal_never_executes_same_day(self):
        model=fake_model()
        result=session_sale(model,0,"0001",1000,20.)
        self.assertEqual(result["next_date"],str(model.dates[1]))
        model.probe.assert_called_once_with("SELL",1,0,20.,1000,0.,1000)
        self.assertEqual(result["status"],"FULL_WHOLE")

    def test_stale_and_corporate_action_block(self):
        model=fake_model()
        self.assertEqual(session_sale(model,0,"0001",1000,20.,True)["status"],"STALE_SIGNAL_MARK")
        model.normal_action[1,0]=False
        self.assertEqual(session_sale(model,0,"0001",1000,20.)["status"],"NEXT_SESSION_ACTION")
        model.probe.assert_not_called()

    def test_partial_never_counted_as_full(self):
        model=fake_model()
        eps=pd.DataFrame([dict(episode_id=1,end=3,net_return=.01)])
        records=paths(model,eps,pd.DataFrame([snapshot(1001)]),12)
        self.assertEqual(records.status.iloc[0],"PARTIAL_WHOLE")
        self.assertTrue(pd.isna(records.executable_net_return.iloc[0]))

    def test_fraction_not_disposed(self):
        model=fake_model()
        eps=pd.DataFrame([dict(episode_id=1,end=3,net_return=.01)])
        records=paths(model,eps,pd.DataFrame([snapshot(1000.2)]),12)
        self.assertEqual(records.status.iloc[0],"WHOLE_WITH_FRACTION")
        self.assertTrue(pd.isna(records.executable_net_return.iloc[0]))
        self.assertTrue(np.isfinite(records.residual_marked_return.iloc[0]))

    def test_development_boundary_does_not_probe_next_day(self):
        model=fake_model()
        eps=pd.DataFrame([dict(episode_id=1,end=-1,net_return=.01)])
        records=paths(model,eps,pd.DataFrame([snapshot()]),0)
        self.assertEqual(records.status.iloc[0],"SEGMENT_END")
        model.probe.assert_not_called()

    def test_exit_and_shadows_have_separate_columns(self):
        model=fake_model()
        ep=pd.DataFrame([dict(episode_id=1,code="0001",start=0,end=2,holding_sessions=2,net_return=.01)])
        frames=[snapshot(),dict(snapshot(0,True),session=2,age=2,mark=np.nan)]
        snapshots=pd.DataFrame(frames)
        observed=paths(model,ep,snapshots,22)
        result=checkpoints(model,ep,snapshots,observed).set_index("horizon")
        self.assertEqual(result.loc["original_exit","executable_net_return"],.01)
        self.assertTrue(pd.isna(result.loc[5,"executable_net_return"]))
        self.assertEqual(result.loc[5,"shadow_status"],"SHADOW_FULL_WHOLE")
        self.assertTrue(np.isfinite(result.loc[5,"shadow_net_return"]))

    def test_horizon_before_and_at_exit(self):
        model=fake_model()
        ep=pd.DataFrame([dict(episode_id=1,code="0001",start=0,end=10,holding_sessions=10,net_return=.07)])
        frames=[snapshot(),dict(snapshot(),session=5,age=5),dict(snapshot(0,True),session=10,age=10,mark=np.nan)]
        snapshots=pd.DataFrame(frames)
        result=checkpoints(model,ep,snapshots,paths(model,ep,snapshots,22)).set_index("horizon")
        self.assertEqual(result.loc[5,"status"],"FULL_WHOLE")
        self.assertEqual(result.loc[10,"executable_net_return"],.07)
        self.assertEqual(result.loc[20,"status"],"AFTER_ORIGINAL_EXIT")


if __name__=="__main__":
    unittest.main()
