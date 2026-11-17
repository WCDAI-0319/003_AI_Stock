import unittest,numpy as np
from policy import relative_at_decision
class TrainingTests(unittest.TestCase):
 def test_truncated_axis_and_prior_only(self):
  f=np.array([[1,2],[3,4],[5,6],[7,8]],float)
  r=relative_at_decision(f,3,0);self.assertEqual(r.shape,(3,2));self.assertTrue(np.isnan(r[0]).all());np.testing.assert_array_equal(r[1:],[[0,1],[0,1]])
  f[2:]=999;np.testing.assert_array_equal(relative_at_decision(f,3,0)[1:],r[1:])
if __name__=='__main__':unittest.main()
