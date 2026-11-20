"""Focused synthetic checks for the frozen idiosyncratic repair signal."""

from datetime import date, timedelta
import unittest

import numpy as np

from b_signal import _peer_median, build_b


SIGNAL = 25


def fixture(width=9, days=36):
    n = (days, width)
    index = np.full(n, 100.)
    fields = {
        "eligible": np.ones(n, dtype=bool),
        "ready": np.ones(n, dtype=bool),
        "valid": np.ones(n, dtype=bool),
        "liq": np.full(n, 30_000_000.),
        "vol": np.full(n, .024),
        "index": index,
    }
    fields["eligible"][:,0] = False
    panel = {
        "dates": np.array([(date(2020,1,1)+timedelta(days=i)).isoformat() for i in range(days)]),
        "codes": np.array(["0050"]+[str(1100+i) for i in range(1,width)]),
        "actions": np.ones(n),
        "volume": np.full(n, 100.),
        "open": index.copy(),
        "close": index.copy(),
        "high": index+1.,
        "low": index-1.,
    }
    return panel, fields


def bar(panel, fields, j, i, close, high=None, volume=100., factor=1.):
    panel["close"][j,i] = close
    panel["open"][j,i] = close
    panel["high"][j,i] = close+1. if high is None else high
    panel["low"][j,i] = close-1.
    panel["volume"][j,i] = volume
    fields["index"][j,i] = close * factor


class SignalBTest(unittest.TestCase):
    def test_repair_control_expiration_and_kept_shock_values(self):
        panel, fields = fixture()
        bar(panel, fields, SIGNAL-1,1,94.)
        bar(panel, fields, SIGNAL,1,95.,volume=140.)  # equals yesterday's high
        bar(panel, fields, SIGNAL+1,1,97.,volume=125.)
        bar(panel, fields, SIGNAL+2,1,102.,volume=200.)
        bar(panel, fields, SIGNAL-1,2,94.)
        bar(panel, fields, SIGNAL,2,89.)
        bar(panel, fields, SIGNAL+1,2,84.)
        bar(panel, fields, SIGNAL+2,2,79.)
        bar(panel, fields, SIGNAL+3,2,90.,volume=200.)
        labels, debug = build_b(panel, fields, return_diagnostics=True)
        self.assertEqual(labels.dtype, np.int8)
        np.testing.assert_array_equal(labels[SIGNAL:SIGNAL+3,1], [1,0,-1])
        np.testing.assert_array_equal(labels[SIGNAL:SIGNAL+4,2], [1,1,1,-1])
        np.testing.assert_array_equal(debug["shock_age"][SIGNAL:SIGNAL+3,2], [1,2,3])
        np.testing.assert_allclose(debug["shock_return"][SIGNAL:SIGNAL+3,2], [-.06]*3)
        self.assertEqual(labels[SIGNAL,3],2)
        self.assertEqual(labels[SIGNAL,0],-1)
        self.assertFalse(np.isfinite(debug["shock_return"][SIGNAL,3]))
        np.testing.assert_array_equal(build_b(panel, fields), labels)

    def test_price_break_uses_scaled_previous_high_and_previous_day_buckets(self):
        panel, fields = fixture()
        for j in range(SIGNAL-1):
            bar(panel, fields,j,1,50.,factor=2.)
        bar(panel, fields,SIGNAL-1,1,47.,high=48.,factor=2.)
        bar(panel, fields,SIGNAL,1,48.,volume=125.,factor=2.)
        fields["liq"][SIGNAL,1]=1_000.
        fields["vol"][SIGNAL,1]=.071
        self.assertEqual(build_b(panel,fields)[SIGNAL,1],1)
        bar(panel, fields,SIGNAL,1,49.,volume=125.,factor=2.)
        self.assertEqual(build_b(panel,fields)[SIGNAL,1],0)

    def test_benchmark_loss_or_invalid_recent_price_and_actions_are_excluded(self):
        panel, fields = fixture()
        for i in (1,2,3,4):
            bar(panel, fields,SIGNAL-1,i,94.)
            bar(panel, fields,SIGNAL,i,98.,volume=130.)
        panel["actions"][SIGNAL-4,1]=1.08
        panel["open"][SIGNAL,2]=np.nan
        fields["ready"][SIGNAL-1,3]=False
        self.assertEqual(build_b(panel,fields)[SIGNAL,4],0)
        bad = build_b(panel,fields)[SIGNAL]
        np.testing.assert_array_equal(bad[[1,2,3]],[-1]*3)
        bar(panel, fields,SIGNAL-1,0,98.9)
        self.assertEqual(build_b(panel,fields)[SIGNAL,4],-1)

    def test_peer_count_and_leave_one_out_median(self):
        returns=np.array([-.9,-.5,-.4,0.,0.,.6])
        median=_peer_median(returns,np.ones(6),np.ones(6),np.ones(6,dtype=bool))
        np.testing.assert_allclose(median,[0.,0.,0.,-.4,-.4,-.4])
        panel, fields = fixture(width=6)
        bar(panel, fields,SIGNAL-1,1,94.)
        bar(panel, fields,SIGNAL,1,98.,volume=130.)
        self.assertTrue((build_b(panel,fields)[SIGNAL]==-1).all())

    def test_future_mutation_does_not_change_prefix_or_diagnostics(self):
        panel, fields = fixture()
        bar(panel,fields,SIGNAL-1,1,94.)
        bar(panel,fields,SIGNAL,1,97.,volume=130.)
        a, da=build_b(panel,fields,return_diagnostics=True)
        for j in range(SIGNAL+1,len(panel["dates"])):
            bar(panel,fields,j,1,16.+j,volume=1.)
            fields["ready"][j,2]=False
            panel["actions"][j,3]=.75
        z,dz=build_b(panel,fields,return_diagnostics=True)
        np.testing.assert_array_equal(a[:SIGNAL+1],z[:SIGNAL+1])
        for name in da:
            np.testing.assert_array_equal(da[name][:SIGNAL+1],dz[name][:SIGNAL+1])

    def test_historical_window_rejects_2026(self):
        panel, fields=fixture()
        panel["dates"][-1]="2026-01-02"
        with self.assertRaises(ValueError):
            build_b(panel,fields)


if __name__=="__main__":
    unittest.main()
