"""Synthetic chronological selection boundaries; no stock study."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_p4_walkforward_20261016'))
from prefix import choose,make_schedule

def row(name,returns):return dict(id=name,recipe={'name':name},annual={str(2017+i):r for i,r in enumerate(returns)})

class P4Tests(unittest.TestCase):
    def test_future_year_performance_cannot_change_selection(self):
        a=row('a',[.2]*9);b=row('b',[.1]*9);bm={str(y):0. for y in range(2017,2027)}
        first=make_schedule([a,b],bm,a,'expanding')
        b['annual']['2024']=100.;a['annual']['2024']=-.9
        second=make_schedule([a,b],bm,a,'expanding')
        self.assertEqual(first['schedule']['2024'],second['schedule']['2024'])
        self.assertEqual(first['proof'][4]['scores'],second['proof'][4]['scores'])
    def test_delayed_excludes_previous_year_too(self):
        a=row('a',[.2]*9);b=row('b',[.1]*9);bm={str(y):0. for y in range(2017,2027)}
        first=make_schedule([a,b],bm,a,'delayed')
        b['annual']['2023']=100.
        second=make_schedule([a,b],bm,a,'delayed')
        self.assertEqual(first['schedule']['2024'],second['schedule']['2024'])
        self.assertEqual(second['proof'][4]['training_end'],'2022-12-31')
    def test_stability_retains_incumbent_until_required_gain(self):
        scores=[dict(id='a',wins=3,multiple=10.),dict(id='b',wins=3,multiple=10.5)]
        self.assertEqual(choose(scores,3,'a',.1)['id'],'a')
        scores[1]['multiple']=11.1
        self.assertEqual(choose(scores,3,'a',.1)['id'],'b')
        scores[0]['wins']=2;scores[1]['multiple']=1.
        self.assertEqual(choose(scores,3,'a',.1)['id'],'b')
    def test_wins_then_multiple_no_drawdown_or_margin_selection(self):
        s=[dict(id='a',wins=3,multiple=5.,mdd=-.1),dict(id='b',wins=3,multiple=10.,mdd=-.99),dict(id='c',wins=2,multiple=1000.)]
        self.assertEqual(choose(s,3)['id'],'b')
    def test_cold_start_and_recent_window_are_explicit(self):
        a=row('a',[.2]*9);bm={str(y):0. for y in range(2017,2027)}
        r=make_schedule([a],bm,a,'recent3',end_year=2026)
        self.assertEqual(r['cold_start_years'],[2017,2018,2019])
        self.assertEqual(r['proof'][-1]['train_years'],['2023','2024','2025'])
        self.assertEqual(r['proof'][-1]['year'],2026)
    def test_stable_tie_break_does_not_depend_on_order(self):
        a=dict(id='a',wins=3,multiple=10.);b=dict(id='b',wins=3,multiple=10.)
        self.assertEqual(choose([b,a],3)['id'],'a')
