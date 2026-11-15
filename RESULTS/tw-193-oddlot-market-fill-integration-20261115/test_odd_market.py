import unittest
from odd_market import decide
class AdapterTests(unittest.TestCase):
 def test_known_2344_rejected(self):
  self.assertEqual(decide({'status':'QUOTE_AVAILABLE','last':28.15,'high':29.05,'low':27.9,'volume':147988},'SELL',29.2,413)['status'],'LAST_PRICE_INCOMPATIBLE')
 def test_missing_not_zero(self):self.assertIsNone(decide({'status':'SOURCE_MISSING_OR_CODE_ABSENT'},'BUY',10,100)['proxy_quantity'])
 def test_no_trade_distinct(self):self.assertEqual(decide({'status':'NO_MARKET_TRADE'},'BUY',10,100)['proxy_quantity'],0)
 def test_partial_and_units(self):
  q={'status':'QUOTE_AVAILABLE','last':31.1,'volume':825};self.assertIsNone(decide(q,'BUY',33.05,651)['proxy_quantity']);d=decide(q,'BUY',33.05,651,'ASSUME_SYNTHETIC_EQUAL_SHARE');self.assertEqual(d['proxy_quantity'],41);self.assertTrue(d['partial_proxy']);self.assertEqual(d['actual_fill'],'UNKNOWN')
 def test_subshare_rejected(self):self.assertEqual(decide({'status':'QUOTE_AVAILABLE'},'BUY',10,.5)['status'],'INVALID_ODD_QUANTITY')
if __name__=='__main__':unittest.main()
