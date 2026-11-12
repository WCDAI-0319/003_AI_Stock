"""Independent replays: position slots, share boundaries, cash, price and fees."""
from pathlib import Path
from collections import defaultdict
import pickle,unittest
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];L=R/'DATA/local/tw-193-ignore-subshare-position-cap-20261112';O=Path(__file__).resolve().parent
class Verify(unittest.TestCase):
 def test_eight_accounts(self):
  with np.load(R/'DATA/local/c1-data-integrity-repair-20261021/panel.npz') as z:panel={k:z[k].copy() for k in ['dates','codes','actions','high','low','volume']}
  dates=panel['dates'].astype(str);codes=panel['codes'].astype(str);di={d:i for i,d in enumerate(dates)};ci={c:i for i,c in enumerate(codes)}
  violations=[]
  for case in ['plain','M']:
   for limit in [8,12,15,20]:
    p=L/f'subshare_{case}_slots{limit}_v2';r=pickle.loads((p/'result.pkl').read_bytes());h=pd.DataFrame(r['holdings']);o=pd.DataFrame(r['orders']);f=pd.DataFrame(r['fills']);a=pd.read_csv(p/'preopen_state.csv.gz',dtype={'code':str});a['code']=a.code.astype(str);snap={day:g for day,g in a.groupby('date')};days={day:g for day,g in o.groupby('date')};held={day:g for day,g in h.groupby('date')};fills=defaultdict(list)
    for x in r['fills']:fills[str(x['date'])].append(x)
    q=np.zeros(len(codes));daily=[]
    for i,day in enumerate(dates):
     before=int((q>=1).sum());g=snap.get(day);x=days.get(day);existing=set(np.flatnonzero(q>=1));buy=set()
     if x is not None:
      buy={int(j) for j in x.loc[x.side.eq('BUY'),'index']};assert len(existing|buy)<=max(before,limit),(case,limit,day,len(existing|buy),before)
     if g is not None:
      actual={str(codes[j]):float(q[j]) for j in np.flatnonzero(q>1e-8)};seen={v.code:float(v.prior_units) for v in g.itertuples(index=False) if v.prior_units>1e-8};self.assertEqual(set(actual),set(seen),(case,limit,day));self.assertTrue(all(abs(actual[k]-seen[k])<max(1e-5,abs(actual[k])*1e-10) for k in actual),(case,limit,day))
     before_values=q.copy();q*=panel['actions'][i];after_actions=int((q>=1).sum());excess_actions=after_actions>max(before,limit);peak=after_actions
     for z in fills[day]:q[int(z['index'])]+=(1 if z['side']=='BUY' else -1)*float(z['quantity']);peak=max(peak,int((q>=1).sum()))
     end=int((q>=1).sum());hg=held.get(day);expected={} if hg is None else {str(v.code):float(v.quantity) for v in hg.itertuples(index=False)};actual={str(codes[j]):float(q[j]) for j in np.flatnonzero(q>1e-8)};self.assertEqual(set(expected),set(actual),(case,limit,day));self.assertTrue(all(abs(actual[k]-expected[k])<max(1e-5,abs(expected[k])*1e-10) for k in expected),(case,limit,day));
     if peak>limit:violations.append(dict(case=case,limit=limit,date=day,pre=before,after_actions=after_actions,peak=peak,action_crossing=excess_actions))
     sub=float(sum(v.value for v in hg.itertuples(index=False) if v.quantity<1)) if hg is not None else 0
     daily.append(dict(date=day,pre_ge1=before,close_ge1=end,intraday_ge1_peak=peak,all_positive=int((q>1e-8).sum()),subshare_value=sub,nav=r['nav'][i],cash=r['cash'][i],action_crossing=excess_actions))
    self.assertGreaterEqual(min(r['minimum_projected_balance']),-1e-5);d=pd.DataFrame(daily);assets=d.date.map(h.groupby('date').value.sum()).fillna(0);np.testing.assert_allclose(d.nav,d.cash+assets,rtol=1e-10,atol=1e-5)
    tax=np.where(f.side.eq('SELL'),f.notional*np.where(f.code.eq('0050'),.001,.003),0.);minimum=np.where(f.venue.eq('BOARD'),20.,1.);np.testing.assert_allclose(f.fee,np.maximum(minimum,f.notional*.001425)+tax,rtol=1e-10,atol=1e-4)
    ix=f.date.map(di).to_numpy();jx=f.code.map(ci).to_numpy();self.assertTrue((f.price.to_numpy()<=panel['high'][ix,jx]+1e-7).all());self.assertTrue((f.price.to_numpy()>=panel['low'][ix,jx]-1e-7).all());self.assertTrue((((f.side=='BUY')&(f.price<=f.limit_price+1e-7))|((f.side=='SELL')&(f.price>=f.limit_price-1e-7))).all())
    if case=='M':
     totals=f.groupby(['date','code']).quantity.sum()
     for (day,code),value in totals.items():self.assertLessEqual(value,panel['volume'][di[day],ci[code]]*.05+1e-5)
    d.to_csv(p/'audited_position_counts.csv',index=False,lineterminator='\n');print(case,limit,'PASS','max count',d.close_ge1.max(),flush=True)
  pd.DataFrame(violations,columns=['case','limit','date','pre','after_actions','peak','action_crossing']).to_csv(O/'position_limit_exceptions.csv',index=False,lineterminator='\n')
if __name__=='__main__':unittest.main()
