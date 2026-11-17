import unittest
from audit_rules import inventory_over_budget
class AuditBudgetTests(unittest.TestCase):
 def test_candidate_budget_is_not_hardcoded_ten_percent(self):
  self.assertFalse(inventory_over_budget(.15,1.,{'total_risk':.17235103657023637}))
  self.assertTrue(inventory_over_budget(.15,1.,{'total_risk':.1}))
 def test_name_only_does_not_imply_portfolio_ten_percent(self):self.assertFalse(inventory_over_budget(.2,1.,{'name_risk':.05,'total_risk':None}))
if __name__=='__main__':unittest.main()
