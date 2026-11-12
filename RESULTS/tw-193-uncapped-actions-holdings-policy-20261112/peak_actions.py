from pathlib import Path
import pickle,pandas as pd
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;L=R/'DATA/local/tw-193-uncapped-actions-holdings-policy-20261112';old=R/'DATA/local/tw-193-validation-and-trade-quality-20261112';cap=R/'DATA/local/tw-193-executable-capacity-realistic-fills-20261112';p={'15_plain':old/'base_OHLC_fractional','none_plain':L/'uncapped_plain_v2'}
for s in 'LMH':p['15_'+s]=cap/f'base_{s}_1000000_preopen_v2';p['none_'+s]=L/f'uncapped_{s}_v2'
rows=[]
for name,path in p.items():
 r=pickle.loads((path/'result.pkl').read_bytes());o=pd.DataFrame(r['orders']);f=pd.DataFrame(r['fills']);counts=o.groupby('date').code.nunique();day=counts.idxmax();og=o[o.date.eq(day)];fg=f[f.date.eq(day)]
 for code,g in og.groupby('code'):
  fs=fg[fg.code.eq(code)];rows.append(dict(account=name,date=day,code=code,raw_tickets=len(g),sent_buy_quantity=g.loc[g.side.eq('BUY'),'quantity'].sum(),sent_sell_quantity=g.loc[g.side.eq('SELL'),'quantity'].sum(),fill_tickets=len(fs),filled_buy_quantity=fs.loc[fs.side.eq('BUY'),'quantity'].sum(),filled_sell_quantity=fs.loc[fs.side.eq('SELL'),'quantity'].sum(),statuses='|'.join(sorted(set(g.status)))))
pd.DataFrame(rows).to_csv(O/'peak_actions.csv',index=False)
