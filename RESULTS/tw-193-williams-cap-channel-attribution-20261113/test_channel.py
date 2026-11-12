import unittest
from channel_cap import selected
import study
class ChannelTests(unittest.TestCase):
 def test_channels(self):
  self.assertTrue(selected('2330','stock_only'));self.assertFalse(selected('0050','stock_only'))
  self.assertTrue(selected('0050','etf_only'));self.assertFalse(selected('2330','etf_only'))
  self.assertTrue(selected('0050','both'));self.assertFalse(selected('2330','neither'))
 def test_selected_buy_only_preserves_exempt_and_sell(self):
  p=object.__new__(study.SizingPlanner);p.stats_now={'status':'READY','loss':.25};p.risk=.1;p.codes=['2330','0050'];p.diagnostics=[]
  intents=[{'index':0,'side':'BUY','quantity':100},{'index':1,'side':'BUY','quantity':100},{'index':0,'side':'SELL','quantity':5}]
  study.CHANNEL='stock_only';out=p.apply(intents,[380,380],[100.,100.],100000.,'2020-01-02');self.assertEqual([x['quantity'] for x in out],[20,100,5])
  study.CHANNEL='etf_only';out=p.apply(intents,[380,380],[100.,100.],100000.,'2020-01-02');self.assertEqual([x['quantity'] for x in out],[100,20,5])
if __name__=='__main__':unittest.main()
