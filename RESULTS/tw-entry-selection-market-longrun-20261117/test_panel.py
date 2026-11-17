import unittest,numpy as np
from panel_rules import lag_difference,admit_training_label,open_reference_return,activate_model
class PanelTests(unittest.TestCase):
 def test_change_uses_past_only(self):
  x=np.arange(12.).reshape(6,2);z=lag_difference(x,2);self.assertTrue(np.isnan(z[:2]).all());np.testing.assert_array_equal(z[2:],np.full((4,2),4.));x[5]=999;np.testing.assert_array_equal(lag_difference(x,2)[:5],z[:5])
 def test_next_open_mark_does_not_buy_before_overnight_information(self):
  index=np.array([100.,110.,121.,133.1]);close=index.copy();op=np.array([100.,100.,120.,130.]);r=open_reference_return(index,op,close,2);self.assertAlmostEqual(r[0],.21);index[0]=999;self.assertAlmostEqual(open_reference_return(index,op,close,2)[0],.21)
 def test_learned_model_is_not_activated_before_training_finishes(self):
  x=activate_model(np.array([[.2],[.3]]),np.array([[.9],[.8]]),np.array(['2021-12-30','2022-01-03']),'2021-12-31');np.testing.assert_array_equal(x,[[.2],[.8]])
 def test_label_maturity_and_common_purge(self):
  self.assertTrue(admit_training_label(100,60,200));self.assertFalse(admit_training_label(150,20,200));self.assertFalse(admit_training_label(190,60,200))
if __name__=='__main__':unittest.main()
