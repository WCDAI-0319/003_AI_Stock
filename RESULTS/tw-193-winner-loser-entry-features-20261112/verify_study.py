"""Independent point-in-time, label, denominator and accounting checks."""
import unittest,json
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;D=R/'DATA/local/tw-193-winner-loser-entry-features-20261112';L=R/'RESULTS/c1-target-research-20261026/ledgers/c7c57a57e07f1034009d8d13'
class Evidence(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d=pd.read_pickle(D/'analysis_with_gates.pkl.gz');cls.g=pd.read_csv(O/'final_target_four_grid.csv');cls.a=pd.read_csv(O/'analysis_identity.json') if False else json.loads((O/'analysis_identity.json').read_bytes())
 def test_four_grid_conservation_and_2026_excluded(self):
  d=self.d;self.assertEqual(len(d),1876661);self.assertEqual(d[['date','code']].duplicated().sum(),0);self.assertEqual(self.g.samples.sum(),len(d));self.assertEqual(d.fwd20.notna().sum(),1813509);self.assertEqual(d.fwd20.isna().sum(),63152);self.assertTrue(d.year.between(2017,2025).all());self.assertEqual(int(d.final_selected.sum()),15285)
  for (selected,cl),g in d.groupby(['final_selected','class20']):self.assertEqual(len(g),self.g[(self.g.selected==selected)&(self.g.outcome==cl)].samples.sum())
 def test_independent_forward_return_and_prior_features(self):
  with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz',allow_pickle=False) as z:panel=dict(z)
  dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);di={x:i for i,x in enumerate(dates)};ci={x:i for i,x in enumerate(codes)};b=ci['0050'];self.assertEqual(dates[-1],'2025-12-31')
  take=self.d[self.d.fwd20.notna()&self.d.ret10.notna()].sample(n=500,random_state=193)
  for r in take.itertuples(index=False):
   t=di[r.date];i=ci[r.code];self.assertLess(t+20,len(dates));c=panel['close'];v=panel['volume'];a=panel['actions'];window=c[t:t+21,i];self.assertTrue(np.all(np.isfinite(window)&(window>0)&np.isfinite(v[t:t+21,i])&(v[t:t+21,i]>0)));expected=c[t+20,i]*np.prod(a[t+1:t+21,i])/c[t,i]*(1-.0035)/(1+.0035)-1;self.assertAlmostEqual(r.fwd20,expected,places=11);self.assertAlmostEqual(r.ret10,c[t,i]/c[t-10,i]-1,places=11)
   if np.isfinite(r.excess20):
    br=c[t+20,b]*np.prod(a[t+1:t+21,b])/c[t,b]*(1-.0035)/(1+.0035)-1;self.assertAlmostEqual(r.excess20,expected-br,places=11)
  available=self.d[self.d.rev_yoy.notna()];self.assertTrue((available.rev_available_at<=available.date).all());self.assertTrue(available.rev_age.between(0,120).all())
  cutoff=self.d[self.d.date>dates[-21]];self.assertTrue(cutoff.fwd20.isna().all())
 def test_native_rank_controller_and_orders(self):
  a=json.loads((O/'upstream_gate_identity.json').read_bytes());b=json.loads((O/'controller_reconstruction.json').read_bytes());self.assertEqual(a['mismatch_days'],0);self.assertEqual(a['exact_native_membership_days'],2194);self.assertLess(max(b['max_diagnostic_abs_diff'].values()),1e-9)
  saved=pd.read_csv(L/'fills.csv.gz',dtype={'code':str});saved=saved[saved.side=='BUY'];self.assertEqual(saved.groupby(['signal_date','code']).ngroups,1953);actual=pd.read_csv(O/'actual_buy_signal_groups.csv.gz');self.assertEqual(len(actual),1953);self.assertEqual(int(actual.fully_closed.sum()),1889);self.assertEqual(self.a['buy_groups_not_final_target'],0)
 def test_episode_book_and_baseline(self):
  e=json.loads((O/'episode_reconciliation.json').read_bytes());self.assertEqual(e['episodes'],e['closed_episodes']+e['open_episodes']);self.assertEqual(e['buy_tickets'],3470);self.assertLess(e['max_daily_units_abs_diff'],1e-5);self.assertLess(e['max_stock_pnl_abs_diff'],1e-5)
  base=pd.read_csv(O/'baseline_annual_comparison.csv');self.assertEqual(len(base),9);self.assertEqual(int((base.difference>0).sum()),8)
  prefix=pd.read_csv(O/'rolling_prefix.csv');self.assertEqual(len(prefix),28);self.assertTrue((prefix.last_training_label_date<prefix.validation_first_signal).all());self.assertTrue(prefix.validation_year.between(2019,2025).all())
if __name__=='__main__':unittest.main()
