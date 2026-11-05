"""Independent Decimal reduction of saved fills, no engine/planner calls."""
from pathlib import Path
from decimal import Decimal as Q
import json,hashlib,sys
import numpy as np
R=Path.cwd();L=R/'DATA/local/c1-target-research-20261026';W=L/'own_dependency_frontier_20261105';D=R/'RESULTS/c1-target-research-20261026'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
def verify(rows,processed):
 cal=read(L/'continuation/effective_calendar.json');cal=cal.get('dates') if isinstance(cal,dict) else cal
 with np.load(R/'DATA/local/c1-repaired-baseline-research-20261021/combined_panel.npz',allow_pickle=False) as z:dates=list(z['dates'].astype(str));codes=list(z['codes'].astype(str));close=z['close'].copy()
 indexes={c:i for i,c in enumerate(codes)};bank=Q('1000000');inventory={};pending=[];claims=[];marks={};owned={};fees=Q(0);nfill=0;seen=set()
 for t,row in enumerate(rows):
  day=row['date'];assert dates[t]==day
  bank+=sum((v for d,v in pending+claims if d<day),Q(0));pending=[(d,v) for d,v in pending if d>=day];claims=[(d,v) for d,v in claims if d>=day]
  for e in processed:
   if e['event']==day:
    quantity=owned[dates[t-1]].get(e['code'],Q(0));assert quantity==Q(e['own_eligible_whole_shares'])
    claims.append((e['pay_at'][0],quantity*Q(e['cash_rate'])))
  for f in row['fills']:
   ident=(day,f['ticket_id']);assert ident not in seen;seen.add(ident);c=f['code'];q=Q(str(f['quantity']));price=Q(str(f['price']));assert q>0 and q==q.to_integral_value();notional=q*price;fee=notional*Q('.0035');assert fee==Q(f['fee']) and notional==Q(f['notional']);fees+=fee;nfill+=1
   due=cal[cal.index(day)+2];assert due==f['settlement_date'];sign=1 if f['side']=='BUY' else -1
   inventory[c]=inventory.get(c,Q(0))+q*sign;assert inventory[c]>=0
   amount=-notional-fee if sign==1 else notional-fee;assert amount==Q(f['net_cash']);pending.append((due,amount))
  bank+=sum((v for d,v in pending+claims if d==day),Q(0));pending=[(d,v) for d,v in pending if d>day];claims=[(d,v) for d,v in claims if d>day]
  for c in inventory:
   p=close[t,indexes[c]]
   if np.isfinite(p) and p>0:marks[c]=Q(str(float(p)))
  tradecash=sum((v for _,v in pending),Q(0));cash=sum((v for _,v in claims),Q(0));nav=bank+tradecash+cash+sum((q*marks[c] for c,q in inventory.items() if q),Q(0))
  assert bank==Q(row['bank_cash']) and tradecash==Q(row['trade_cash']) and cash==Q(row['cash_receivable']) and nav==Q(row['nav']),(day,nav,row['nav'])
  owned[day]=inventory.copy()
 return dict(status='PASS_INDEPENDENT_DECIMAL_SAVED_FILLS_CASH_SHARES_NAV',rows=len(rows),fills=nfill,fees=str(fees),last_day=rows[-1]['date'],last_inventory={c:str(q) for c,q in inventory.items() if q},engine_planner_controller_calls=0,performance_admitted=False)
if __name__=='__main__':
 rows=[json.loads(x) for x in (W/'daily.jsonl').read_text(encoding='utf8').splitlines()]
 process=read(Path(sys.argv[1]))['processed_cash_events'] if len(sys.argv)>1 else []
 out=verify(rows,process);out.update(prefix_sha256=sha(W/'daily.jsonl'),producer_sha256=sha(Path(__file__)))
 (D/'OWN_PREFIX_ACCOUNTING_20261105.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print(json.dumps(out))
