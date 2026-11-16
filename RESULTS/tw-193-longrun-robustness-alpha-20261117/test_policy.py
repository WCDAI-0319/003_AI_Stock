import unittest
from policy import decision
class PolicyTests(unittest.TestCase):
 def test_first_entry_not_blocked(self):self.assertEqual(decision(None,0,10,30,True,True),(False,False,None))
 def test_partial_sales_and_costs_count(self):
  r=decision(dict(buy=100,sell=50),4,10,20,True,True);self.assertEqual(r[:2],(True,True));self.assertAlmostEqual(r[2],-.1)
 def test_exit_waits_tw_sessions(self):
  self.assertEqual(decision(dict(buy=100,sell=0),5,10,19,True,True)[:2],(True,False))
 def test_profitable_add_not_blocked(self):
  self.assertEqual(decision(dict(buy=100,sell=0),10,11,20,True,True)[:2],(False,False))
 def test_invalid_is_unknown(self):self.assertIsNone(decision(dict(buy=0,sell=0),1,10,20,True,True)[2])
if __name__=='__main__':unittest.main()
