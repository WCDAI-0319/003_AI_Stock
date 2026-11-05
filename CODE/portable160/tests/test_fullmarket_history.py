import unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from official_inputs import admit_fullmarket_history,fullmarket_history_plan

class FullMarketHistoryTests(unittest.TestCase):
    def fixture(self):
        dates=['2026-08-03','2026-08-04','2026-09-01'];codes=['0050','4582','7867']
        panels={k:np.full((3,3),np.nan) for k in ('open','high','low','close','volume')}
        def row(c=23.):return dict(open=c,high=c+1,low=c-1,close=c,volume=100.)
        rows={d:{'0050':row(70.),'4582':row()} for d in dates}
        return dates,codes,panels,rows
    def test_complete_daily_sources_clear_months_absent_code_stays_nan(self):
        dates,codes,p,rows=self.fixture();missing={'4582':{'202608','202609'},'7867':{'202608','202609'}}
        result=admit_fullmarket_history(p,dates,codes,['4582','7867'],missing,rows,dates)
        self.assertEqual(missing,{'4582':set(),'7867':set()});self.assertTrue(np.isnan(p['close'][:,2]).all())
        self.assertTrue(np.isnan(p['close'][:,0]).all());np.testing.assert_array_equal(p['close'][:,1],[23.]*3)
        self.assertEqual(result['absent_code_sessions']['7867'],3)
    def test_missing_required_day_does_not_clear_any_month(self):
        dates,codes,p,rows=self.fixture();del rows[dates[1]];missing={'4582':{'202608','202609'}}
        with self.assertRaisesRegex(ValueError,'session coverage'):admit_fullmarket_history(p,dates,codes,['4582'],missing,rows,dates)
        self.assertEqual(missing['4582'],{'202608','202609'})
    def test_conflicting_monthly_source_is_rejected(self):
        dates,codes,p,rows=self.fixture();p['close'][0,1]=22.
        with self.assertRaisesRegex(ValueError,'conflict'):admit_fullmarket_history(p,dates,codes,['4582'],{'4582':{'202608'}},rows,dates)
    def test_subset_of_month_sessions_does_not_clear_month(self):
        dates,codes,p,rows=self.fixture();missing={'4582':{'202608','202609'}}
        with self.assertRaisesRegex(ValueError,'session coverage'):admit_fullmarket_history(p,dates,codes,['4582'],missing,{dates[0]:rows[dates[0]]},dates[:2])
    def test_daily_absence_conflicts_atomically_with_finite_monthly_quote(self):
        dates,codes,p,rows=self.fixture();p['close'][1,1]=23.;del rows[dates[1]]['4582']
        before={k:v.copy() for k,v in p.items()};missing={'4582':{'202608','202609'}}
        with self.assertRaisesRegex(ValueError,'absence conflict'):admit_fullmarket_history(p,dates,codes,['4582'],missing,rows,dates)
        self.assertEqual(missing,{'4582':{'202608','202609'}})
        for k in p:np.testing.assert_array_equal(p[k],before[k])
    def test_explicit_missing_prices_not_forward_filled(self):
        dates,codes,p,rows=self.fixture();rows[dates[1]]['4582']['close']=float('nan')
        admit_fullmarket_history(p,dates,codes,['4582'],{'4582':{'202608','202609'}},rows,dates)
        self.assertTrue(np.isnan(p['close'][1,1]))

class FullMarketManifestTests(unittest.TestCase):
    def manifest(self):return dict(schema='portable160.fullmarket_history.v1',entries=[dict(date='2026-08-03',alias='fullmarket_warmup_20260803')])
    def test_plan_requires_independent_all_sessions(self):
        with self.assertRaisesRegex(ValueError,'session coverage'):fullmarket_history_plan(self.manifest(),['2026-08-03','2026-08-04'])
    def test_duplicate_day_is_not_complete(self):
        m=self.manifest();m['entries']*=2
        with self.assertRaisesRegex(ValueError,'session coverage'):fullmarket_history_plan(m,['2026-08-03'])
    def test_alias_cannot_select_other_date(self):
        m=self.manifest();m['entries'][0]['alias']='fullmarket_warmup_20260804'
        with self.assertRaisesRegex(ValueError,'alias/date'):fullmarket_history_plan(m,['2026-08-03'])
    def test_valid_plan_is_sorted_and_date_bound(self):
        self.assertEqual(fullmarket_history_plan(self.manifest(),['2026-08-03']),[('2026-08-03','fullmarket_warmup_20260803')])

if __name__=='__main__':unittest.main()
