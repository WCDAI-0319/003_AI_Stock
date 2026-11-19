"""Focused checks for the frozen E selector's completed-session contract."""

import unittest

import numpy as np


class EarlySignalTests(unittest.TestCase):
    stock = 1

    def setUp(self):
        self.index = np.full((85, 22), 100.0)
        self.index[68:, self.stock] += np.arange(1, 18) * 0.2
        self.panel = dict(
            dates=np.datetime64("2017-01-02") + np.arange(len(self.index)),
            codes=np.array(["0050", *(str(i) for i in range(1000, 1020)), "10001"]),
            close=self.index.copy(),
            volume=np.ones_like(self.index),
            eligible=np.ones_like(self.index, dtype=bool),
        )
        downside = np.broadcast_to(np.arange(22, dtype=float), self.index.shape).copy()
        downside[:, self.stock] = 7.5
        downside[60, self.stock] = 12.5
        downside[70:, self.stock] = 9.5
        self.features = dict(eligible=self.panel["eligible"].copy(), downside=downside)

    def signal(self):
        from early_signal import build_early_signal

        return build_early_signal(self.panel, self.index, self.features)

    def test_exact_rank_bounds_and_five_session_expiry(self):
        result = self.signal()
        for key in ("active", "trigger", "score"):
            self.assertEqual(result[key].shape, self.index.shape)
        self.assertEqual(result["active"].dtype, np.dtype(bool))
        self.assertEqual(result["trigger"].dtype, np.dtype(bool))
        np.testing.assert_array_equal(np.flatnonzero(result["trigger"][:, self.stock]), [70])
        np.testing.assert_array_equal(np.flatnonzero(result["active"][:, self.stock]), np.arange(70, 75))
        np.testing.assert_allclose(result["score"][70:75, self.stock], 0.15)
        self.assertTrue(np.isnan(result["score"][75, self.stock]))

    def test_daily_midrank_excludes_invalid_and_noncommon_members(self):
        self.features["downside"][60, 13] = 12.5
        self.features["eligible"][60, 20] = False
        self.panel["eligible"][60, 21] = False
        self.panel["eligible"][60, 19] = False
        self.panel["volume"][60, 18] = np.nan
        result = self.signal()
        self.assertAlmostEqual(result["percentile"][60, self.stock], 12.5 / 17)
        self.assertTrue(np.isnan(result["percentile"][60, [0, 18, 19, 20, 21]]).all())
        self.assertTrue(result["trigger"][70, self.stock])

    def test_relative_confirmation_requires_five_session_prior_nonpositive(self):
        self.index[65, self.stock] = 100.1
        self.assertFalse(self.signal()["trigger"][70, self.stock])

    def test_missing_benchmark_observation_prevents_confirmed_cross(self):
        self.panel["volume"][47, 0] = np.nan
        self.assertFalse(self.signal()["trigger"][70, self.stock])

    def test_exact_ten_percent_price_gain_qualifies(self):
        self.index[70, self.stock] = 110.0
        self.assertTrue(self.signal()["trigger"][70, self.stock])

    def test_carry_ends_on_each_gate_failure_without_resurrection(self):
        for failed_gate in ("eligibility", "MA60", "relative", "percentile", "price_gain", "missing"):
            with self.subTest(failed_gate=failed_gate):
                self.setUp()
                if failed_gate == "eligibility":
                    self.panel["eligible"][72, self.stock] = False
                elif failed_gate == "MA60":
                    self.index[72, self.stock] = 99.0
                    self.index[72, 0] = 97.0
                elif failed_gate == "relative":
                    self.index[72, 0] = 105.0
                elif failed_gate == "percentile":
                    self.features["downside"][72, self.stock] = 10.5
                elif failed_gate == "price_gain":
                    self.index[72, self.stock] = 110.1
                else:
                    self.features["downside"][72, self.stock] = np.inf
                result = self.signal()
                np.testing.assert_array_equal(np.flatnonzero(result["active"][:, self.stock]), [70, 71])

    def test_new_trigger_replaces_score_and_restarts_carry(self):
        self.features["downside"][62, self.stock] = 12.5
        self.features["downside"][72, self.stock] = 7.5
        result = self.signal()
        np.testing.assert_array_equal(np.flatnonzero(result["trigger"][:, self.stock]), [70, 72])
        np.testing.assert_array_equal(np.flatnonzero(result["active"][:, self.stock]), np.arange(70, 77))
        np.testing.assert_allclose(result["score"][70:77, self.stock], [0.15, 0.15, *([0.25] * 5)])

    def test_prefix_outputs_and_inputs_are_unchanged(self):
        expected = self.signal()
        originals = {key: values.copy() for key, values in self.panel.items()}
        original_features = {key: values.copy() for key, values in self.features.items()}
        original_index = self.index.copy()

        self.signal()
        for key, values in originals.items():
            np.testing.assert_array_equal(self.panel[key], values)
        for key, values in original_features.items():
            np.testing.assert_array_equal(self.features[key], values)
        np.testing.assert_array_equal(self.index, original_index)

        self.panel = {key: values if key == "codes" else values[:73] for key, values in self.panel.items()}
        self.features = {key: values[:73] for key, values in self.features.items()}
        self.index[73:] = np.inf
        prefix = self.signal()
        for key, values in prefix.items():
            np.testing.assert_array_equal(values, expected[key][:73])


if __name__ == "__main__":
    unittest.main()
