import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import subshare
class Boundary(unittest.TestCase):
 def test_subshare_does_not_occupy_but_actual_one_share_does(self):
  self.assertEqual(subshare.occupied_codes([0,.999999,1,2]),{2,3})
 def test_buy_of_subshare_requires_slot_when_it_crosses_one(self):
  orders=[{'index':0,'side':'BUY','quantity':1},{'index':1,'side':'SELL','quantity':2}]
  self.assertEqual([x['index'] for x in subshare.filter_orders(orders,[.2,2],1)],[1])
 def test_no_release_on_unfilled_sell_and_new_buy_reserve_union(self):
  orders=[{'index':0,'side':'SELL','quantity':4},{'index':1,'side':'BUY','quantity':3},{'index':2,'side':'BUY','quantity':3}]
  self.assertEqual([x['index'] for x in subshare.filter_orders(orders,[4,0,0],2)],[0,1])
 def test_same_code_multiple_buys_share_one_slot(self):
  orders=[{'index':0,'side':'BUY','quantity':1},{'index':0,'side':'BUY','quantity':2},{'index':1,'side':'BUY','quantity':1}]
  self.assertEqual([x['index'] for x in subshare.filter_orders(orders,[.5,0],1)],[0,0])
 def test_over_limit_never_sells_invented_or_adds(self):
  orders=[{'index':0,'side':'SELL','quantity':2},{'index':1,'side':'BUY','quantity':1},{'index':2,'side':'BUY','quantity':1}]
  self.assertEqual([x['index'] for x in subshare.filter_orders(orders,[2,1,.7],1)],[0,1])
if __name__=='__main__':unittest.main()
