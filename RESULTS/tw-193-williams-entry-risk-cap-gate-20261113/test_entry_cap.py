import importlib.util, pathlib, unittest
p=pathlib.Path(__file__).with_name('entry_cap.py')
spec=importlib.util.spec_from_file_location('entry_cap',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class EntryCapTest(unittest.TestCase):
 def test_existing_and_reserved_same_code(self):
  intents=[{'index':0,'side':'BUY','quantity':70},{'index':0,'side':'BUY','quantity':30},{'index':1,'side':'SELL','quantity':40}]
  out,diag=m.cap_intents(intents,[60,40],[100.,100.],100000.,.1,.25,'READY')
  self.assertEqual([x['quantity'] for x in out],[70,30,40]) # cap 400, enough
  out,diag=m.cap_intents(intents,[360,40],[100.,100.],100000.,.1,.25,'READY')
  self.assertEqual([x['quantity'] for x in out],[40,0,40]);self.assertEqual(sum(x['cut_qty'] for x in diag),60)
 def test_over_cap_never_sells(self):
  out,_=m.cap_intents([{'index':0,'side':'BUY','quantity':3},{'index':0,'side':'SELL','quantity':8}],[500],[100.],100000.,.1,.25,'READY')
  self.assertEqual([x['quantity'] for x in out],[0,8])
 def test_warmup_and_invalid_price_no_infinite_position(self):
  items=[{'index':0,'side':'BUY','quantity':10}]
  for price,loss,state in [(100.,None,'WARMUP'),(0.,.1,'READY'),(100.,0.,'READY')]:
   out,_=m.cap_intents(items,[0],[price],100000.,.1,loss,state);self.assertEqual(out[0]['quantity'],10)
if __name__=='__main__':unittest.main()
