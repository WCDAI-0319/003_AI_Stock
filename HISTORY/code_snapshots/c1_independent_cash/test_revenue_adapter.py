"""Tiny equivalence tests for a cache layout adapter, without real2026 data."""
import sys
import unittest
import numpy as np
import pandas as pd
from common_actions import ROOT
sys.path.insert(0, str(ROOT / 'research_70x'))
sys.path.insert(0, str(ROOT / 'src'))
from revenue_asof import attach
from revenue_cache_adapter import extend


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.panel={'dates':np.array(['2019-01-10','2019-02-10','2019-02-11','2019-06-15']),
                    'codes':np.array(['0010','0020','0030']), 'close':np.zeros((4,3))}
        self.records=pd.DataFrame({'company_code':['0010','0010','0020'],
            'available_at':['2018-12-01','2019-02-10','2019-01-05'],
            'revenue_yoy_pct':[3.,5.,-1.], 'prior_revenue_yoy_pct':[2.,3.,np.nan]})
        self.history={**self.panel,'dates':self.panel['dates'][:2],'close':self.panel['close'][:2]}
        self.cache=attach(self.history,self.records)

    def test_extension_exactly_equals_original_asof_join(self):
        expected=attach(self.panel,self.records)
        actual=extend(self.panel,self.cache)
        for key,value in expected.items():
            np.testing.assert_equal(actual[key],value)
        self.assertIs(actual['close'],self.panel['close'])
        self.assertGreater(actual['revenue_age_days'][-1,0],120)

    def test_unchanged_history_exact(self):
        actual=extend(self.history,self.cache)
        for key,value in self.cache.items():
            np.testing.assert_equal(actual[key],value)

    def test_missing_issuer_remains_missing(self):
        actual=extend(self.panel,self.cache)
        self.assertTrue(np.isnan(actual['revenue_yoy_pct'][:,2]).all())
        self.assertTrue(np.isnan(actual['revenue_age_days'][:,2]).all())
        self.assertTrue((actual['revenue_available_at'][:,2]=='').all())

    def test_wrong_historical_dates_rejected(self):
        bad={**self.panel,'dates':self.panel['dates'].copy()}
        bad['dates'][0]='2019-01-11'
        with self.assertRaises(AssertionError): extend(bad,self.cache)

    def test_wrong_codes_rejected(self):
        with self.assertRaises(AssertionError): extend({**self.panel,'codes':self.panel['codes'][::-1]},self.cache)

    def test_noncausal_cached_publication_rejected(self):
        bad={key:value.copy() for key,value in self.cache.items()}
        bad['revenue_available_at'][-1,0]='2019-02-15'
        with self.assertRaises(AssertionError): extend(self.panel,bad)

    def test_nonchronological_forward_rejected(self):
        bad={**self.panel,'dates':self.panel['dates'].copy()}
        bad['dates'][-1]='2019-01-01'
        with self.assertRaises(AssertionError): extend(bad,self.cache)

    def test_no_cache_mutation(self):
        prior={key:value.copy() for key,value in self.cache.items()}
        extend(self.panel,self.cache)
        for key,value in prior.items(): np.testing.assert_equal(self.cache[key],value)


if __name__=='__main__': unittest.main()
