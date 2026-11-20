"""Regression checks for source dating, matching and fee-adjusted path comparisons."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from sector_data import archived_labels, verified_labels
from study_pullback import leave_one_out_median, matches_for_day, price_paths, sectors_for_day


class PullbackTests(unittest.TestCase):
    def test_leave_one_out_ignores_a_stocks_own_return(self):
        values=np.array([.21,-.14,.10,.12,.44,.04,.15,.31])
        np.testing.assert_allclose(leave_one_out_median(values),
                                   [np.median(np.delete(values,i)) for i in range(len(values))])

    def test_industry_requires_credible_peer_counts(self):
        labels=np.repeat([1,2,3,4,5],[6,6,6,6,1])
        values=np.repeat([.10,.00,.01,.02,7.0],[6,6,6,6,1])
        result=sectors_for_day(np.ones(len(labels),bool),labels,values,.015)
        np.testing.assert_array_equal(result[:6],1)
        np.testing.assert_array_equal(result[6:18],0)
        self.assertEqual(result[-1],-1)

    def test_date_only_notice_is_not_backfilled(self):
        with TemporaryDirectory() as t:
            p=Path(t,"events.csv")
            p.write_text("code,sector,venue,published_date,effective_date,source_url,previous_sector\n"
                         "1234,半導體業,sii,2023-06-14,2023-07-03,https://www.twse.com.tw/,光電業\n",encoding="utf-8")
            dates=np.array(["2023-06-13","2023-06-14","2023-06-15","2023-06-30","2023-07-03","2023-07-04"])
            names,labels,venues=verified_labels(dates,np.array(["1234"]),p)
        self.assertEqual(list(names[labels[:,0]]),["UNKNOWN","UNKNOWN","光電業","光電業","半導體業","UNKNOWN"])
        self.assertEqual(list(venues[:,0]),[0,0,1,1,1,0])

    def test_archive_proxy_lag_and_expiration(self):
        jan=2020*12
        dates=np.array(["2020-02-27","2020-03-02","2020-08-31","2020-09-01"])
        with patch("sector_data.snapshot_sources",return_value=[("sii",jan,{"1234":"食品工業"})]):
            names,label,_=archived_labels(dates,np.array(["1234"]))
        self.assertEqual(list(names[label[:,0]]),["UNKNOWN","食品工業","食品工業","UNKNOWN"])

    def test_matches_use_all_four_arms_once_within_calipers(self):
        codes=np.array(["1999","1222","1333","1444","1111","1555"])
        arm=np.array([0,1,2,3,0,1])
        liquidity=np.array([10.,11.,12.,13.,13.,60.])
        trend=np.array([.11,.12,.13,.14,.15,.12])
        matches=list(matches_for_day(codes,arm,liquidity,trend))
        self.assertEqual(len(matches),1)
        _,indices=matches[0]
        self.assertEqual(list(arm[indices]),[0,1,2,3])
        self.assertEqual(len(set(indices)),4)
        self.assertLessEqual(np.ptp(trend[indices]),.1)
        self.assertLessEqual(liquidity[indices].max()/liquidity[indices].min(),2)

    def test_path_does_not_certify_missing_volume_or_crossing(self):
        n=30
        shape=(n,2)
        p=dict(dates=np.array(["2021-12-31"]*15+["2022-01-03"]*15),codes=np.array(["1234","2345"]),
               open=np.full(shape,100.),close=np.full(shape,100.),high=np.full(shape,101.),
               low=np.full(shape,99.),volume=np.full(shape,1000.),actions=np.ones(shape))
        p["volume"][3,0]=0
        r=price_paths(p)[5]
        self.assertTrue(np.isnan(r[0,0]))
        self.assertLess(r[0,1],-.007)
        self.assertTrue(np.isnan(r[10,1]))
        self.assertTrue(np.isnan(r[-1,1]))


if __name__=="__main__":
    unittest.main()
