import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from daily_revenue_20261026 import asof_revenue_score,revenue_availability


class RevenueTests(unittest.TestCase):
    def test_signed_values_and_original_age_boundary(self):
        dates=np.array(['2020-05-10'])
        values=np.array([[-10.,0.,20.]])
        score=asof_revenue_score(dates,values,np.array([[120.,0.,1.]]),np.array([['2020-01-11','2020-05-10','2020-05-09']]))
        np.testing.assert_array_equal(score,values)
        active,why=revenue_availability(score,np.ones((1,3),bool))
        self.assertTrue(active[0]);self.assertEqual(why[0],'USED')

    def test_whole_original_pool_unknown_flat_empty(self):
        scores=np.array([[1.,np.nan,3.],[2.,2.,2.],[1.,2.,3.],[1.,2.,3.]])
        ok=np.ones((4,3),bool);ok[2]=False;ok[3,1]=False
        active,why=revenue_availability(scores,ok)
        np.testing.assert_array_equal(active,[False,False,False,True])
        np.testing.assert_array_equal(why,['UNKNOWN','FLAT','EMPTY','USED'])

    def test_future_empty_stale_and_bad_date(self):
        score=asof_revenue_score(['2020-05-10'],np.ones((1,5)),np.array([[0.,0.,121.,-1.,np.nan]]),np.array([['2020-05-11','','2020-01-10','2020-05-09','2020-05-09']]))
        self.assertTrue(np.isnan(score).all())
        with self.assertRaises(ValueError):asof_revenue_score(['2020-05-10'],np.ones((1,1)),np.zeros((1,1)),np.array([['2020-5-1']]))

    def test_prefix_future_mutation_and_axes(self):
        days=np.array(['2020-05-10','2020-05-11','2020-05-12']);v=np.arange(6.).reshape(3,2);age=np.zeros((3,2));available=np.repeat(days[:,None],2,axis=1)
        full=asof_revenue_score(days,v,age,available)
        np.testing.assert_array_equal(asof_revenue_score(days[:2],v[:2],age[:2],available[:2]),full[:2])
        v[2]=999;np.testing.assert_array_equal(asof_revenue_score(days,v,age,available)[:2],full[:2])
        with self.assertRaises(ValueError):asof_revenue_score(days,v[:2],age,available)


if __name__=='__main__':unittest.main()
