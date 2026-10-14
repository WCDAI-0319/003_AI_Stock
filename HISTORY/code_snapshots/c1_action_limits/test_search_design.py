import unittest


class DesignTests(unittest.TestCase):
    def test_shared_constant_grid_and_execution_free_signal_keys(self):
        import search
        grid=search.grid();self.assertEqual(len(grid),144);self.assertEqual(len({c['id'] for c in grid}),144)
        self.assertEqual(search.CAPS,[15,20,25,30]);self.assertEqual(len(search.rolling_core()),16)
        self.assertEqual(len({search.signal_key(c) for c in grid}),40)
        for cfg in grid:
            other={**cfg,'id':'alias','execution_buy_band':.95,'execution_min_error':.02,'max_orders':30}
            self.assertEqual(search.signal_key(cfg),search.signal_key(other))
        self.assertEqual({c['n'] for c in grid},{8,10,12,20,30})
        self.assertEqual({c['period'] for c in grid},{2,5})

    def test_fingerprints_include_cap_threshold_and_state(self):
        import search
        cfg=search.grid()[0];a=search.signature('data',cfg,15,.001)
        self.assertNotEqual(a,search.signature('data',cfg,20,.001))
        self.assertNotEqual(a,search.signature('data',{**cfg,'execution_min_error':.002},15,.001))
        self.assertNotEqual(a,search.signature('data',cfg,15,.001,state_hash='carried'))

if __name__=='__main__':unittest.main()
