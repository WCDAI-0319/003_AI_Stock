from pathlib import Path
import sys,unittest
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
from continue_frcs_validation import FixedScheduledPlanner
class ScheduleRegression(unittest.TestCase):
    def test_schedule_data_does_not_shadow_plan_callable(self):
        child=SimpleNamespace(ages=np.zeros(2,int),diagnostics=[dict(actual_tickets=0)],policy={})
        child.plan=lambda *a:[]
        exp=SimpleNamespace(make_planner=lambda *a:child,catalog={'strategies':{'preopen':{'settings':{'policy':{}}}}})
        p=FixedScheduledPlanner(exp,'preopen','historical',dict(schedule={'2017':dict(kind='baseline')}))
        self.assertTrue(callable(p.plan))
        self.assertEqual(p.plan(np.zeros(2),np.ones(2),1e6,np.zeros(2),.001,{},8,1e6,'2017-01-03'),[])
