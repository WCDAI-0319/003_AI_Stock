import sys,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))

class CostContinuationTests(unittest.TestCase):
    def test_each_cost_resumes_its_own_state(self):
        import forward_validation as m
        self.assertTrue(hasattr(m,'cost_states'),'Per-cost continuation state loader missing')
        tmp=ROOT/'cache/test_tmp';tmp.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=tmp) as td:
            p=Path(td)
            for bps in [5,10,25]:
                d=p/'history/Candidate1'/f'cost_{bps}bps';d.mkdir(parents=True)
                np.savez(d/'state.npz',qty=np.array([float(bps)]),marks=np.array([100.]),cash=float(bps*100))
            states=m.cost_states('Candidate1','continuation',[5,10,25],root=p)
            self.assertEqual([float(states[b]['qty'][0]) for b in [5,10,25]],[5,10,25])
            self.assertEqual(m.cost_states('Candidate1','fresh_1000000',[5,10,25],root=p),{5:None,10:None,25:None})

if __name__=='__main__':unittest.main()
