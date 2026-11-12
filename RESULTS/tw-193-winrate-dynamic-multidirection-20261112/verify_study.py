"""Evidence checks for pre-open feature clocks and independent account reconciliations."""
from pathlib import Path
import sys,unittest,json
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-winrate-dynamic-multidirection-20261112';sys.path.insert(0,str(O));import replay
class Tests(unittest.TestCase):
 def test_preopen_signal_prefix_unchanged_by_future(self):
  n=70;rng=np.random.default_rng(23);p={'close':np.exp(rng.normal(4,.02,(n,3)).cumsum(axis=0)/10),'volume':np.ones((n,3))*100,'actions':np.ones((n,3)),'codes':np.array(['0050','1101','2330'])}
  a,b=replay.signal_matrix(p);q=dict(p);q['close']=p['close'].copy();q['close'][45:]*=2;x,y=replay.signal_matrix(q);np.testing.assert_allclose(a[:45],x[:45],equal_nan=True);np.testing.assert_allclose(b[:45],y[:45],equal_nan=True)
  self.assertAlmostEqual(a[40,1],p['close'][40,1]/p['close'][20,1]-p['close'][40,0]/p['close'][20,0]);self.assertAlmostEqual(b[40,1],p['close'][40,1]/p['close'][30,1]-1-(p['close'][40,1]/p['close'][20,1]-1)/2)
 def test_real_signal_values_match_previous_independent_features(self):
  with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:panel={k:z[k] for k in ['close','volume','actions','codes','dates']}
  strength,change=replay.signal_matrix(panel);d=pd.read_pickle(R/'DATA/local/tw-193-winner-loser-entry-features-20261112/analysis_with_gates.pkl.gz');d=d[d.relative0050_20.notna() & d.ret10.notna() & d.ret20.notna()].sample(n=300,random_state=193);di={str(v):i for i,v in enumerate(panel['dates'])};ci={str(v):i for i,v in enumerate(panel['codes'])};i=d.date.map(di).to_numpy();j=d.code.map(ci).to_numpy();np.testing.assert_allclose(strength[i,j],d.relative0050_20.to_numpy(),rtol=1e-12,atol=1e-12);np.testing.assert_allclose(change[i,j],(d.ret10-d.ret20/2).to_numpy(),rtol=1e-12,atol=1e-12)
 def test_baseline_daily_against_archived_original(self):
  a=pd.read_csv(L/'passthrough_OHLC_35bps/daily_account.csv');b=pd.read_csv(R/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13/daily_account.csv');self.assertEqual(a.date.tolist(),b.date.tolist());np.testing.assert_allclose(a.nav,b.nav,rtol=1e-12,atol=1e-5)
 def test_candidate_ledgers_reconcile_and_no_2026(self):
  a=pd.read_csv(O/'episode_yearly.csv')
  for k in ['passthrough','A1','A2','E1']:
   p=L/(k+'_OHLC_35bps');d=pd.read_csv(p/'daily_account.csv');r=json.loads((p/'episode_reconciliation.json').read_bytes());m=json.loads((O/(k+'_OHLC_35bps.json')).read_bytes());self.assertEqual(d.date.iloc[-1],'2025-12-31');self.assertLess(r['max_daily_units_abs_diff'],1e-5);self.assertLess(r['max_stock_pnl_abs_diff'],1e-4);self.assertEqual(int(a[a.candidate.eq(k)].episodes.sum()),r['closed_episodes']);self.assertAlmostEqual(d.nav.iloc[-1]/1e6,m['metrics']['asset_multiple'],places=9);self.assertLessEqual(int(d.order_count.max()),15)
 def test_buy_attribution_count_conservation(self):
  t=pd.read_csv(O/'buy_group_change.csv');
  for k in ['A1','A2','E1']:
   x=t[t.candidate.eq(k)];self.assertTrue(((x.hypothetical_winner+x.hypothetical_loser+x.unknown)==x.buy_signal_groups).all());self.assertEqual(x[x.group.isin(['both','left_only'])].buy_signal_groups.sum(),1953)
if __name__=='__main__':unittest.main()
