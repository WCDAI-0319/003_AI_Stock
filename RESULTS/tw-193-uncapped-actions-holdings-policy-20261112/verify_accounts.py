"""Read-only account verification for every traced uncapped run."""
from pathlib import Path
import pickle,json,sys,unittest
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];L=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112';O=Path(__file__).resolve().parent;sys.path.insert(0,str(O));import uncapped
class Accounts(unittest.TestCase):
 def test_uncapped_tickets_and_position_preopen(self):
  with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z: panel={k:z[k].copy() for k in ('dates','codes','high','low','volume')}
  di={str(x):i for i,x in enumerate(panel['dates'])};ci={str(x):i for i,x in enumerate(panel['codes'])}
  cases=['plain','L','M','H']+[f'{c}_slots{n}' for c in ['plain','M'] for n in (15,30,45,60)]
  for case in cases:
   p=L/('uncapped_'+case+'_v2');a=pickle.loads((p/'result.pkl').read_bytes());old=pickle.loads((L/('uncapped_'+case)/'result.pkl').read_bytes())
   np.testing.assert_array_equal(a['nav'],old['nav'],err_msg=case)
   self.assertGreaterEqual(np.min(a['minimum_projected_balance']),-1e-5,case)
   self.assertEqual(str(a['dates'][-1]),'2025-12-31')
   snap=pd.read_csv(p/'preopen_state.csv.gz',dtype={'code':str});orders=pd.DataFrame(a['orders']);holds=pd.DataFrame(a['holdings']);fills=pd.DataFrame(a['fills']);prev=holds.groupby('date').code.nunique()
   ix=fills.date.map(di).to_numpy();jx=fills.code.map(ci).to_numpy()
   self.assertTrue(np.all(fills.price.to_numpy()<=panel['high'][ix,jx]+1e-7),case);self.assertTrue(np.all(fills.price.to_numpy()>=panel['low'][ix,jx]-1e-7),case)
   self.assertTrue(((fills.side.eq('BUY') & (fills.price<=fills.limit_price+1e-7))|(fills.side.eq('SELL') & (fills.price>=fills.limit_price-1e-7))).all(),case)
   self.assertTrue((((fills.venue!='BOARD')|(fills.quantity%1000==0))).all(),case)
   expected=pd.Series(a['count'],index=a['dates']).shift(1,fill_value=0);observed=snap[snap.prior_units>1e-8].groupby('date').code.nunique()
   self.assertTrue((expected.reindex(observed.index).astype(int)==observed).all(),case)
   if '_slots' in case:
    limit=int(case.split('slots')[1]);blocked=pd.read_csv(p/'blocked_slots.csv.gz',dtype={'code':str})
    groups={day:set(g.code) for day,g in snap[snap.prior_units>1e-8].groupby('date')}
    for day,g in orders.groupby('date'):
     held=groups.get(day,set());bought=set(g.loc[g.side.eq('BUY'),'code'].astype(str));self.assertLessEqual(len(held|bought),max(len(held),limit),case+' '+day)
    self.assertTrue((blocked.side=='BUY').all(),case)
   if case[0] in 'LMH':
    q=pd.read_csv(p/'preopen_capacity.csv.gz',dtype={'code':str});g=q.groupby(['date','code']).agg(sent=('preopen_submitted','sum'),limit=('preopen_limit','max'))
    self.assertTrue((g.sent<=g.limit.fillna(0)+1e-5).all(),case)
    rate={'L':.01,'M':.05,'H':.10}[case[0]]
    total=fills.groupby(['date','code']).quantity.sum()
    for (day,code),q in total.items():self.assertLessEqual(q,panel['volume'][di[day],ci[code]]*rate+1e-5,case)
   print(case,'PASS',flush=True)
 def test_baseline_trace_matches_every_daily_nav(self):
  a=pickle.loads((L/'baseline15_trace/result.pkl').read_bytes());b=pickle.loads((R/'DATA/local/tw-193-validation-and-trade-quality-20261112/base_OHLC_fractional/result.pkl').read_bytes());np.testing.assert_array_equal(a['nav'],b['nav'])
  snapshot=pd.read_csv(L/'baseline15_trace/preopen_state.csv.gz',dtype={'code':str});self.assertGreater(len(snapshot),0)
 def test_fixed_baseline_193(self):
  d=json.loads((R/'RESULTS/c1-target-research-20261026/HISTORICAL_RESULT_original_A_strong_recycle.json').read_bytes());self.assertAlmostEqual(d['metrics']['asset_multiple'],193.0909225697817)
if __name__=='__main__':unittest.main()
