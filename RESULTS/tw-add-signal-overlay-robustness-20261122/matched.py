"""Placebo selling on the rank rule's event dates, chosen by planned size."""
import numpy as np
from overlay import Overlay


class MatchedExit(Overlay):
    def plan(self, qty, marks, cash, weights, fee, cfg, budget, confirmed, day):
        orders=self.base.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        target=self.action_set.get(day,0.)
        if target<=0:
            return orders
        candidates=np.flatnonzero((qty>=1)&np.isfinite(marks)&(marks>0)&(np.asarray(self.codes)!='0050'))
        existing={o['index']:o for o in orders if o['side']=='SELL'}
        selected=set()
        for idx in sorted(candidates,key=lambda i:(abs(qty[i]*marks[i]-target),self.codes[i])):
            code=self.codes[idx]
            limit=self.round_price(float(marks[idx])*cfg['execution_sell_band'],'SELL',code)
            prev=existing[idx]['quantity'] if idx in existing else 0.
            cut=min(int(np.floor(qty[idx]-prev)),int(np.floor(target/limit)))
            if cut<1:
                continue
            if idx in existing:
                self.resize(existing[idx],prev+cut,fee)
            else:
                orders.append(dict(index=int(idx),code=code,side='SELL',quantity=float(cut),qty=float(cut),
                    limit=limit,limit_price=limit,reserved_cash=0.,fee_rate=fee,
                    lower_limit=float(marks[idx])*.9,upper_limit=float(marks[idx])*1.1))
            selected.add(idx)
            target-=cut*limit
            self.events.append(dict(date=day,code=code,side='SELL',delta=cut,
                                    source_state=2,previous_units=float(qty[idx])))
            if target<=0:
                break
        return [o for o in orders if o['side']!='BUY' or o['index'] not in selected]
