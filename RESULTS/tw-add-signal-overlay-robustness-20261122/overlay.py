"""Alter the original native ADD intents before slot and shared volume guards."""
import numpy as np

EPS = 1e-7


class Overlay:
    def __init__(self, base, codes, dates, signal, mode, round_price, action_set=None):
        self.base = base
        self.policy = base.policy
        self.codes = list(codes)
        self.axis = {d:i for i,d in enumerate(dates)}
        self.signal = signal
        self.mode = mode
        self.round_price = round_price
        self.events = []
        self.intents = []
        self.action_set = action_set
        self.protection = np.zeros(len(codes),dtype=bool)
        self.clear = np.zeros(len(codes),dtype=int)

    def reallocate(self, orders, qty, fee, signal):
        adds = [o for o in orders if (o['side']=='BUY' and qty[o['index']]>=1
                                     and signal[o['index']]==1 and not o.get('parking_intent'))]
        donors = [o for o in reversed(orders) if o['side']=='BUY' and all(o is not x for x in adds)]
        for order in adds:
            intended = int(np.floor(order['quantity']*.05))
            unit = order['limit_price']*(1+fee)
            pool = sum(o['reserved_cash'] for o in donors)
            increment = min(intended,int(np.floor((pool+EPS)/unit)))
            if not increment:
                continue
            expense = increment*unit
            self.resize(order,order['quantity']+increment,fee)
            for donor in donors:
                minimum = min(expense,donor['reserved_cash'])
                self.resize(donor,max(0,donor['quantity']-minimum/(donor['limit_price']*(1+fee))),fee)
                expense -= minimum
                if expense<=EPS:
                    break
        return orders

    @staticmethod
    def resize(order, quantity, fee):
        order['quantity'] = order['qty'] = quantity
        if order['side']=='BUY':
            order['reserved_cash'] = quantity*order['limit_price']*(1+fee)

    def protect(self, orders, qty, marks, fee, cfg, signal):
        self.clear=np.where((signal>=0)&(signal!=2),self.clear+1,0)
        self.protection &= self.clear<3
        on = (qty>=1)&(signal==-1)&~self.protection
        self.protection |= on
        modified=[o for o in orders if o['side']!='BUY' or not self.protection[o['index']]]
        old = {int(o['index']): o for o in modified if o['side']=='SELL'}
        fraction={'reduce25':.25,'reduce50':.5,'exit':1.}[self.mode]
        active = on | ((self.mode=='exit') & self.protection & (qty>=1))
        for index in np.flatnonzero(active & np.isfinite(marks) & (marks>0)):
            shares = float(np.floor(qty[index]*fraction))
            if shares<1:
                continue
            if index in old:
                item = old[index]
                self.resize(item,max(shares,item['quantity']),fee)
                continue
            code = self.codes[index]
            limit = self.round_price(float(marks[index])*cfg['execution_sell_band'],'SELL',code)
            modified.insert(0, dict(index=int(index),code=code,side='SELL',quantity=shares,qty=shares,
                         limit=limit,limit_price=limit,reserved_cash=0.,fee_rate=fee,
                         lower_limit=float(marks[index])*.9,upper_limit=float(marks[index])*1.1))
        return modified

    def plan(self, qty, marks, cash, weights, fee, cfg, budget, confirmed, day):
        pre_nav=float(cash+np.dot(qty,np.nan_to_num(marks)))
        native=self.base.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        before={(o['index'],o['side']):float(o['quantity']) for o in native}
        index=self.axis[day]
        if self.mode=='base':
            for o in native:
                i=int(o['index'])
                self.intents.append(dict(order_date=day,signal_date=str(self.signal[index-1]),code=self.codes[i],
                    native_side=o['side'],native_quantity=o['quantity'],native_limit=o['limit_price'],
                    previous_units=float(qty[i]),target_weight=float(weights[i]),
                    stock_weight=float(qty[i]*marks[i]/pre_nav),confirmed_twd=confirmed))
            return native
        signal=self.signal[index-1]
        if self.mode=='add5':
            chosen=self.reallocate(native,qty,fee,signal)
        elif self.mode=='stop':
            chosen=[o for o in native if not (o['side']=='BUY' and qty[o['index']]>=1 and signal[o['index']]==-1)]
        else:
            chosen=self.protect(native,qty,marks,fee,cfg,signal)
        after={(o['index'],o['side']):o['quantity'] for o in chosen}
        for i,side in sorted(set(before)|set(after)):
            delta=after.get((i,side),0.)-before.get((i,side),0.)
            if abs(delta)>EPS:
                self.events.append(dict(date=day,code=self.codes[i],side=side,delta=delta,
                                        source_state=int(signal[i]),previous_units=float(qty[i])))
        assert sum(o['reserved_cash'] for o in chosen)<=confirmed+1e-5
        return chosen
