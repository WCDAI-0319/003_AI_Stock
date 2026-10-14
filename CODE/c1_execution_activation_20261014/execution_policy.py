"""Only prior-known marks, inventory, target and CONFIRMED funding plan orders."""
import numpy as np
from engine_activation import frozen_planner,map_tickets,round_price
EPS=1e-10

class Planner:
    def __init__(self,codes,policy):self.codes=list(map(str,codes));self.etf=self.codes.index('0050');self.policy=policy
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        qty=np.asarray(qty);marks=np.asarray(marks);weights=np.asarray(weights)
        # Validate with the verified planner; our explicit policies then rank errors.
        validation=dict(cfg,max_orders=budget,priority='balanced' if cfg.get('priority')=='exit_first' else cfg.get('priority','balanced'),cash_mode='none')
        frozen_planner.plan_orders(qty,marks,cash,weights,fee,validation,budget)
        values=qty*np.where(np.isfinite(marks),marks,0.);nav=float(cash+values.sum())
        if nav<=0 or budget<=0:return []
        policy=self.policy;cap=int(cfg.get('outer_ticket_cap',cfg['max_orders']))
        errors=weights*nav-values;error=cfg.get('execution_min_error',.01)
        be=np.full(len(qty),cfg.get('buy_min_error',error));se=np.full(len(qty),cfg.get('sell_min_error',error))
        exits=(weights<=EPS)&(qty>EPS)
        if policy.get('stable_gate'):
            stable=(weights>EPS)&(qty>=1)
            be[stable]=np.maximum(be[stable],policy['stable_gate'])
            se[stable]=np.maximum(se[stable],policy['stable_gate']/2)
        if policy.get('exit_band') is not None:se[exits]=policy.get('exit_min_error',.002)
        # Parked inventory is retained until PRIMARY demand needs release.
        parking=(policy.get('parking_max',0)>0 and cfg.get('parking_enabled',True) and weights.sum()>=.9 and weights[self.etf]<=EPS)
        release=False
        if policy.get('parking_max',0)>0 and weights[self.etf]<=EPS:
            if parking:
                positive=np.where(np.isfinite(marks)&(marks>0)&(errors>=be*nav),errors,0.)
                positive[self.etf]=0.
                factor=(1. if cfg.get('quantity_reference')=='limit' else cfg['execution_buy_band'])*(1+fee)
                shortage=max(0.,float(positive.sum()*factor-confirmed))
                errors[self.etf]=-min(values[self.etf],shortage)
            # If stress forbids parking, ETF already held must be exited as usual.
            release=errors[self.etf]<-EPS
            if release:se[self.etf]=policy.get('exit_min_error',.002)
        valid=np.isfinite(marks)&(marks>0)&(np.abs(errors)>EPS)&np.where(errors>0,errors>=be*nav,-errors>=se*nav)
        buys=sorted(np.flatnonzero(valid&(errors>0)),key=lambda i:(-errors[i],int(i)))
        sells=sorted(np.flatnonzero(valid&(errors<0)),key=lambda i:(errors[i],int(i)))
        priority=cfg.get('priority','balanced')
        if priority=='sell_first':indices=sells+buys
        elif priority=='buy_first':indices=buys+sells
        else:
            indices=[]
            for k in range(max(len(buys),len(sells))):
                if k<len(sells):indices.append(sells[k])
                if k<len(buys):indices.append(buys[k])
        if priority=='exit_first' or policy.get('exit_first'):
            leaving=[i for i in sells if exits[i] or (i==self.etf and release)]
            indices=leaving+[i for i in indices if i not in leaving]
        intents=[]
        for i in indices[:budget]:
            buy=errors[i]>0
            band=cfg['execution_buy_band'] if buy else cfg['execution_sell_band']
            if not buy and (exits[i] or (i==self.etf and release)) and policy.get('exit_band') is not None:band=policy['exit_band']
            q=abs(float(errors[i]))/(marks[i]*band if buy and cfg.get('quantity_reference')=='limit' else marks[i])
            if not buy:q=min(q,qty[i])
            limit=float(marks[i]*band)
            intents.append(dict(index=int(i),code=self.codes[i],side='BUY' if buy else 'SELL',quantity=float(q),qty=float(q),
                 limit_price=limit,limit=limit,reserved_cash=q*limit*(1+fee) if buy else 0.,fee_rate=fee,
                 lower_limit=float(marks[i]*.9),upper_limit=float(marks[i]*1.1),parking_release=bool(i==self.etf and release)))
        # Funding is reserved BEFORE observing quotes or any same-day sell fill.
        total=sum(x['reserved_cash'] for x in intents)
        scale=min(1.,max(0.,confirmed)/total) if total else 1.
        for x in intents:
            if x['side']=='BUY':x['quantity']*=scale;x['qty']=x['quantity'];x['reserved_cash']=x['quantity']*x['limit_price']*(1+fee)
        # Explicit pre-open lot sizing accounts for all actual child tickets.
        tickets=map_tickets(intents,day,cap)
        primary=[]
        for parent in sorted(set(x['parent_intent'] for x in tickets)):
            parts=[x for x in tickets if x['parent_intent']==parent];x=dict(intents[parent])
            x['quantity']=x['qty']=sum(z['quantity'] for z in parts);x['limit_price']=x['limit']=parts[0]['limit_price']
            x['reserved_cash']=x['quantity']*x['limit_price']*(1+fee) if x['side']=='BUY' else 0.
            primary.append(x)
        reservation=sum(x['reserved_cash'] for x in primary)
        unused=max(0.,confirmed-reservation-policy.get('parking_buffer',0.)*nav)
        room=max(0.,policy.get('parking_max',0.)*nav-values[self.etf])
        if parking and len(primary)<budget and len(tickets)<cap and not any(x['index']==self.etf for x in primary) and np.isfinite(marks[self.etf]) and marks[self.etf]>0:
            amount=min(unused,room)
            limit=round_price(marks[self.etf]*policy.get('parking_buy_band',1.),'BUY','0050')
            q=int(np.floor(amount/(limit*(1+fee))))
            if q>0 and amount>=policy.get('parking_min_error',.002)*nav:
                candidate=dict(index=self.etf,code='0050',side='BUY',quantity=q,qty=q,limit_price=limit,limit=limit,
                      reserved_cash=q*limit*(1+fee),fee_rate=fee,lower_limit=float(marks[self.etf]*.9),upper_limit=float(marks[self.etf]*1.1),parking_intent=True)
                parts=map_tickets([candidate],day,cap-len(tickets))
                if parts:
                    candidate['quantity']=candidate['qty']=sum(x['quantity'] for x in parts)
                    candidate['reserved_cash']=candidate['quantity']*candidate['limit_price']*(1+fee);primary.append(candidate)
        assert sum(x['reserved_cash'] for x in primary)<=confirmed+1e-6
        assert len(map_tickets(primary,day,cap))<=cap
        return primary

class LocalRisk:
    def __init__(self,features,codes,recipe,offset=0):
        self.f=features;self.etf=list(codes).index('0050');self.recipe=recipe;self.offset=offset
        self.nav=[];self.peak=0.;self.cap=1.;self.good=0;self.active=False
    def decide(self,t,weights,prior_nav,cfg):
        f=self.f;r=self.recipe;j=t-1;self.nav.append(float(prior_nav));self.peak=max(self.peak,prior_nav)
        own=prior_nav/self.nav[-21]-1 if len(self.nav)>=21 else None
        dd=prior_nav/self.peak-1 if self.peak else 0.
        ready=j>=0 and j+self.offset>=60 and np.isfinite(f['market_ma60'][j])
        market_good=bool(ready and f['market'][j]>=f['market_ma20'][j] and f['shadow'][j]>=f['shadow_ma20'][j] and f['shadow_r10'][j]>0 and f['market_r10'][j]>0)
        stress=False;severe=False
        if ready:
            stress=bool((f['market'][j]<f['market_ma60'][j] and f['market_r20'][j]<-.05) or
               (own is not None and own-f['market_r20'][j]<-.05 and dd<-.10))
            severe=bool(f['market_dd60'][j]<-.15 or (own is not None and dd<-.18 and own-f['market_r20'][j]<-.05))
        if self.active and market_good:
            # Price recovery overrides stale wallet-relative weakness created
            # by our own reduction; it does not wait for the old NAV peak.
            self.good+=1
            if self.good>=r.get('confirmation',2):
                self.cap=min(1.,self.cap+r.get('reentry_step',.25));self.good=0
                if self.cap>=1.-EPS:self.active=False;self.peak=prior_nav
        elif stress or severe:
            self.active=True;self.cap=min(self.cap,r.get('severe_cut',r['cut']/2) if severe else r['cut']);self.good=0
        elif self.active:
            self.good=0
        w=np.asarray(weights,float).copy();mix=0.
        if self.active:
            if r.get('lowvol') and j>=0:
                active=w>EPS;vol=f['stock_vol20'][j];valid=active&np.isfinite(vol)&(vol>0)
                if valid.any():
                    q=np.where(valid,1/np.maximum(vol,1e-5),0.);q/=q.sum();w=q*w.sum()
            # ETF substitution only when the MARKET is still tradable/uptrend.
            if r.get('etf_mix',0)>0 and ready and f['market'][j]>=f['market_ma60'][j]:mix=r['etf_mix']
            original=w.sum();w=w*self.cap*(1-mix);w[self.etf]+=original*self.cap*mix
        out=dict(cfg);out['parking_enabled']=not self.active
        return w,out,dict(risk_active=self.active,risk_cap=self.cap,target_exposure=float(w.sum()),etf_fraction=mix,
             wallet_return20=own,own_drawdown=dd,market_recovery=market_good,recipe=r['name'])
