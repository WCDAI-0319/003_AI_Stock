import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import uncapped
class Tests(unittest.TestCase):
 def test_split_more_than_30_without_losing_tickets(self):
  intents=[dict(index=i,code=str(1000+i),side='BUY',quantity=1100,limit_price=10.,lower_limit=9.,upper_limit=11.,fee_rate=.001425) for i in range(20)]
  tickets=uncapped.unlimited_tickets(intents,'2025-01-02')
  self.assertEqual(len(tickets),40)
  self.assertEqual(sum(x['quantity'] for x in tickets),22000)
 def test_count_codes_once_even_if_multiple_tickets_or_sides(self):
  records=[{'date':'2025-01-02','code':'0050','side':'BUY'},{'date':'2025-01-02','code':'0050','side':'SELL'},{'date':'2025-01-02','code':'2330','side':'BUY'}]
  self.assertEqual(uncapped.unique_daily_codes(records)['2025-01-02'],2)
 def test_slot_reserves_existing_unfilled_exit_and_new_buys(self):
  orders=[{'index':0,'side':'SELL'},{'index':1,'side':'BUY'},{'index':2,'side':'BUY'},{'index':3,'side':'BUY'}]
  actual=uncapped.limit_new_positions(orders,[5,0,0,0],3)
  self.assertEqual([o['index'] for o in actual],[0,1,2])
 def test_over_cap_disallows_new_but_allows_existing(self):
  orders=[{'index':0,'side':'SELL'},{'index':1,'side':'BUY'},{'index':2,'side':'BUY'}]
  actual=uncapped.limit_new_positions(orders,[4,2,0],1)
  self.assertEqual([o['index'] for o in actual],[0,1])
if __name__=='__main__':unittest.main()
