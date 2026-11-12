"""Independent causal sizing, candidate-owned episode, cash and execution audit."""
from pathlib import Path
from collections import defaultdict
import sys,pickle,unittest,importlib.util
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;R=O.parents[1];L=R/'DATA/local/tw-193-williams-position-sizing-20261112';sys.path.insert(0,str(O));import williams as w
class Audit(unittest.TestCase):
 def test_eight_candidate_accounts(self):
  with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z:panel={k:z[k].copy() for k in ['dates','codes','actions','high','low','volume']}
  dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)};files=sorted(L.glob('williams_*_slots15_v2'));self.assertEqual(len(files),8)
  spec=importlib.util.spec_from_file_location('independent_williams_episodes',R/'RESULTS/tw-193-winner-loser-entry-features-20261112/position_episodes.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
  for path in files:
   name=path.name;case='M' if '_M_' in name else 'plain';r=pickle.loads((path/'result.pkl').read_bytes());snap=pd.read_csv(path/'sizing_targets.csv.gz',dtype={'code':str});daily=pd.read_csv(path/'sizing_daily.csv.gz');closed=pd.read_csv(path/'own_completed_episodes.csv.gz');orders=pd.DataFrame(r['orders']);fills=pd.DataFrame(r['fills']);holds=pd.DataFrame(r['holdings']);self.assertEqual(len(daily),len(dates)-1)
   e.L=path;e.O=L/'independent_episodes'/name;e.O.mkdir(parents=True,exist_ok=True);e.main();ep=pd.read_csv(e.O/'position_episodes.csv.gz',dtype={'code':str});ep=ep[ep.status.eq('CLOSED')].copy();self.assertEqual(len(ep),len(closed),name)
   aa=closed.copy();aa['code']=aa['index'].map(lambda j:codes[int(j)]);aa=aa.sort_values(['day','code','start']).reset_index(drop=True);ep=ep.sort_values(['end_date','code','start_date']).reset_index(drop=True)
   self.assertEqual(list(aa.code),list(ep.code),name);self.assertEqual(list(aa.day),list(ep.end_date),name);np.testing.assert_allclose(aa.return_pct,ep.model_return,rtol=1e-9,atol=1e-9,err_msg=name)
   groups={day:g for day,g in snap.groupby('date')};ordered={day:g for day,g in orders.groupby('date')};held={day:g for day,g in holds.groupby('date')};logs={v.date:v for v in daily.itertuples(index=False)};fs=defaultdict(list)
   for f in r['fills']:fs[str(f['date'])].append(f)
   q=np.zeros(len(codes));first_ready=None
   for t,day in enumerate(dates):
    positions=set(np.flatnonzero(q>=1));s=groups.get(day);log=logs.get(day)
    if log is not None:
     known=closed[closed.day<day];loss=known.loc[known.loss>0,'loss'];ready=len(known)>=20 and len(loss)>0;self.assertEqual(log.closed_before,len(known),(name,day));self.assertEqual(log.phase,'READY' if ready else 'WARMUP',(name,day));self.assertTrue(pd.isna(log.max_complete_date) or log.max_complete_date<day,(name,day))
     if ready:
      self.assertAlmostEqual(log.loss_pct_asof,float(loss.max()),places=11,msg=name+' '+day)
      if first_ready is None:first_ready=t
     raw=np.zeros(len(codes));marks=np.full(len(codes),np.nan);actual=np.zeros(len(codes))
     if s is not None:
      for z in s.itertuples(index=False):i=ci[z.code];raw[i]=z.original_weight;marks[i]=z.mark;actual[i]=z.sized_weight;self.assertAlmostEqual(z.qty,q[i],delta=max(1e-5,abs(q[i])*1e-10))
     expected,_=w.target_weights(raw,marks,log.nav_preopen,log.risk_fraction,log.loss_pct_asof,log.buffer) if ready else (raw,None);np.testing.assert_allclose(actual,expected,rtol=1e-10,atol=1e-10,err_msg=name+' '+day);self.assertLessEqual(actual.sum(),raw.sum()+1e-9,(name,day))
     og=ordered.get(day)
     if og is not None:
      buy={int(j) for j in og.loc[og.side.eq('BUY'),'index']};self.assertLessEqual(len(positions|buy),max(15,len(positions)),(name,day))
    q*=panel['actions'][t]
    for f in fs[day]:q[int(f['index'])]+=(1 if f['side']=='BUY' else -1)*float(f['quantity'])
    hg=held.get(day);expected={} if hg is None else {str(v.code):float(v.quantity) for v in hg.itertuples(index=False)};actual={str(codes[j]):float(q[j]) for j in np.flatnonzero(q>1e-8)};self.assertEqual(expected.keys(),actual.keys(),(name,day));self.assertTrue(all(abs(expected[k]-actual[k])<max(1e-5,abs(expected[k])*1e-10) for k in expected),(name,day))
   b=pickle.loads((R/f'DATA/local/tw-193-ignore-subshare-position-cap-20261112/subshare_{case}_slots15_v2/result.pkl').read_bytes());self.assertIsNotNone(first_ready,name);np.testing.assert_allclose(r['nav'][:first_ready],b['nav'][:first_ready],rtol=0,atol=1e-7,err_msg=name+' warmup')
   d=pd.DataFrame({'date':dates,'nav':r['nav'],'cash':r['cash']});assets=d.date.map(holds.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(d.nav,d.cash+assets,rtol=1e-10,atol=1e-5);self.assertGreaterEqual(min(r['minimum_projected_balance']),-1e-5)
   tax=np.where(fills.side.eq('SELL'),fills.notional*np.where(fills.code.eq('0050'),.001,.003),0.);minimum=np.where(fills.venue.eq('BOARD'),20.,1.);np.testing.assert_allclose(fills.fee,np.maximum(minimum,fills.notional*.001425)+tax,rtol=1e-10,atol=1e-4)
   ix=fills.date.map(di).to_numpy();jx=fills.code.map(ci).to_numpy();self.assertTrue((fills.price.to_numpy()<=panel['high'][ix,jx]+1e-7).all());self.assertTrue((fills.price.to_numpy()>=panel['low'][ix,jx]-1e-7).all());self.assertTrue((((fills.side=='BUY')&(fills.price<=fills.limit_price+1e-7))|((fills.side=='SELL')&(fills.price>=fills.limit_price-1e-7))).all())
   if case=='M':
    for (day,code),v in fills.groupby(['date','code']).quantity.sum().items():self.assertLessEqual(v,panel['volume'][di[day],ci[code]]*.05+1e-5)
   print(name,'PASS first ready',dates[first_ready],flush=True)
if __name__=='__main__':unittest.main()
