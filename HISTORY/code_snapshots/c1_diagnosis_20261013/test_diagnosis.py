import unittest
import numpy as np
from diagnosis import linked_effects

class Linking(unittest.TestCase):
    def test_compounded_gap_reconciles_with_different_nav_paths(self):
        r=np.array([.1,-.2]);b=np.array([.05,.1]);effects=np.array([[.02,.03],[-.1,-.2]])
        out=linked_effects(r,b,effects)
        self.assertAlmostEqual(out.sum(),np.prod(1+r)-np.prod(1+b),places=12)
    def test_zero_gap_does_not_create_effects(self):
        out=linked_effects(np.array([.1,.2]),np.array([.1,.2]),np.zeros((2,3)))
        self.assertTrue(np.array_equal(out,np.zeros((2,3))))

if __name__=='__main__':unittest.main()
