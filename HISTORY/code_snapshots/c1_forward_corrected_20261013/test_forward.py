import json
from pathlib import Path
import unittest
import numpy as np
import engine_forward as engine

HERE=Path(__file__).resolve().parent
CFG=json.loads((HERE.parent/'c1_corrected_20261013/C1_FIXED_RULE.json').read_text(encoding='utf-8'))

class ForwardContract(unittest.TestCase):
    def test_revenue_date_metadata_handles_text_array(self):
        from run_forward import latest_available_date
        self.assertEqual(latest_available_date(np.array([['','2025-12-11'],['2025-11-10','']])), '2025-12-11')
    def panel(self,dates):
        quotes=np.array([[20.],[19.]])
        return dict(dates=np.array(dates),codes=np.array(['2330']),open=quotes.copy(),
            high=quotes.copy()+1,low=quotes.copy()-1,close=quotes.copy(),volume=np.ones((2,1))*1e7,actions=np.ones((2,1)))
    def test_first_day_uses_prior_signal_and_empty_wallet(self):
        cfg=dict(CFG['signal_config'])
        for mode in ['preopen','settled']:
            r=engine.simulate(self.panel(['2025-12-31','2026-01-02']),np.ones((2,1)),.001,cfg,
                ['2025-12-31','2026-01-02','2026-01-05','2026-01-06'],funding=mode)
            self.assertEqual(r['nav'][0],1e6)
            self.assertEqual(r['count'][0],0)
            self.assertGreater(r['fill_count'][1],0)
            self.assertTrue(all(o['signal_date']=='2025-12-31' for o in r['orders']))
            self.assertTrue(all(o['date']=='2026-01-02' for o in r['orders']))
            self.assertLessEqual(r['order_count'][1],15)
    def test_rejects_unanchored_or_other_window(self):
        for dates in [['2026-01-02','2026-01-05'],['2025-12-30','2025-12-31'],['2025-12-31','2027-01-04']]:
            with self.assertRaises(ValueError):
                engine.simulate(self.panel(dates),np.ones((2,1)),.001,CFG['signal_config'],dates+['2027-01-05','2027-01-06'])

if __name__=='__main__':unittest.main()
