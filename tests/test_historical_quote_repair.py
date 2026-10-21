"""Real data-repair boundaries: no inferred bars, overwrite, date drift or halt fill."""
import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from historical_quote_repair_20261021 import parse_twse, repair_panel

FIELDS=['證券代號','證券名稱','成交股數','開盤價','最高價','最低價','收盤價']

def response(date='20230525', rows=None):
    return dict(stat='OK',date=date,tables=[dict(fields=FIELDS,data=rows or [['0050','ETF','1,000','10','12','9','11']])])

def panel():
    p=dict(dates=np.array(['2023-05-25','2025-06-11']),codes=np.array(['0050','1234']))
    for name in ['open','high','low','close','volume']:p[name]=np.full((2,2),np.nan)
    p['actions']=np.ones((2,2));p['eligible']=np.ones((2,2),bool)
    return p

class QuoteRepairTests(unittest.TestCase):
    def test_actual_share_units_and_strict_date(self):
        rows=parse_twse(response(),'2023-05-25')
        self.assertEqual(rows[0]['volume'],1000)
        with self.assertRaisesRegex(ValueError,'date'):parse_twse(response(),'2025-02-06')

    def test_duplicate_or_impossible_bar_rejected(self):
        x=response();x['tables'][0]['data']*=2
        with self.assertRaises(ValueError):parse_twse(x,'2023-05-25')
        with self.assertRaises(ValueError):parse_twse(response(rows=[['0050','ETF','1000','13','12','9','11']]),'2023-05-25')

    def test_only_proven_absent_raw_row_changes_and_old_is_immutable(self):
        old=panel();rows=parse_twse(response(),'2023-05-25')
        new,changes=repair_panel(old,{'2023-05-25':rows},{('2023-05-25','0050')})
        self.assertEqual(new['close'][0,0],11)
        self.assertTrue(np.isnan(old['close'][0,0]))
        self.assertTrue(np.isnan(new['close'][1,0]))
        self.assertTrue(np.array_equal(new['actions'],old['actions']))
        self.assertEqual(len(changes),1)
        with self.assertRaisesRegex(ValueError,'raw'):repair_panel(old,{'2023-05-25':rows},set())
        old['volume'][0,0]=0
        with self.assertRaisesRegex(ValueError,'overwrite'):repair_panel(old,{'2023-05-25':rows},{('2023-05-25','0050')})

    def test_nontrading_or_unknown_quote_stays_missing(self):
        rows=parse_twse(response(rows=[['0050','ETF','0','--','--','--','--']]),'2023-05-25')
        new,changes=repair_panel(panel(),{'2023-05-25':rows},{('2023-05-25','0050')})
        self.assertEqual(changes,[])
        self.assertTrue(np.isnan(new['close']).all())

    def test_split_halt_and_forward_dates_cannot_be_repaired(self):
        for date in ['2025-06-11','2026-01-02']:
            with self.assertRaises(ValueError):repair_panel(panel(),{date:[]},set())

if __name__=='__main__':unittest.main()
