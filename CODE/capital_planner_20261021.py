"""Isolated original Planner plus a preopen, hard-safe partial-trim veto.

Original IntegrationPlanner.plan copied byte-for-byte except one valid-mask
insertion. Its source identity/diff is recorded in this task COPY_IDENTITY.
Original PositionPlanner can still add its removed-target confirmation hooks.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE/c1_integrate_20261016'))
from integration_planner import IntegrationPlanner,np,EPS,frozen_planner,map_tickets,round_price
from capital_utilization_20261021 import trim_hold
from repaired_baseline_20261021 import buy_commitment


class CapitalPlanner(IntegrationPlanner):
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        original_budget=budget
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
        self.ages=np.where(exits,self.ages+1,0)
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
        valid=valid & ~getattr(self,"_capital_hold",np.zeros(len(qty),bool))
        buys=sorted(np.flatnonzero(valid&(errors>0)),key=lambda i:(-errors[i],int(i)))
        sells=sorted(np.flatnonzero(valid&(errors<0)),key=lambda i:(errors[i],int(i)))
        if self.changes.get('kind')=='relative_priority':
            j=self.date_index[str(day)]-1
            relative=self.features['r20'][j]-self.features['r20'][j,self.etf] if j>=0 else np.full(len(qty),np.nan)
            buys=sorted(buys,key=lambda i:(0 if np.isfinite(relative[i]) and relative[i]>0 else 1,-errors[i],int(i)))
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
        if 'ticket_budget' in self.modes:
            # No separate economic-intent cap: retain up to the REAL ticket cap.
            budget=cap
        if 'ticket_value' in self.modes:
            def score(i):
                q=abs(float(errors[i]))/marks[i]
                count=1+int(q>=1000 and int(q)%1000>0)
                # Preserve exit tier; value per child ticket inside each tier.
                return (0 if exits[i] else 1,-abs(float(errors[i]))/count,int(i))
            indices=sorted(indices,key=score)
        if self.changes.get('kind') in ['ticket_quota','expanded']:budget=len(indices)
        intents=[]
        for i in indices[:budget]:
            buy=errors[i]>0
            band=cfg['execution_buy_band'] if buy else cfg['execution_sell_band']
            if not buy and (exits[i] or (i==self.etf and release)) and policy.get('exit_band') is not None:band=policy['exit_band']
            if self.changes.get('kind')=='aged_exit' and not buy and exits[i]:
                if self.ages[i]>=4:band=min(band,self.changes['bands'][1])
                elif self.ages[i]>=2:band=min(band,self.changes['bands'][0])
            q=abs(float(errors[i]))/(marks[i]*band if buy and cfg.get('quantity_reference')=='limit' else marks[i])
            if not buy:q=min(q,qty[i])
            if 'aged_exit' in self.modes and not buy and exits[i] and self.ages[i]>=3:
                band=min(band,.99)
            limit=float(marks[i]*band)
            intents.append(dict(index=int(i),code=self.codes[i],side='BUY' if buy else 'SELL',quantity=float(q),qty=float(q),
                 limit_price=limit,limit=limit,reserved_cash=q*limit*(1+fee) if buy else 0.,fee_rate=fee,
                 lower_limit=float(marks[i]*.9),upper_limit=float(marks[i]*1.1),parking_release=bool(i==self.etf and release)))
        # Funding is reserved BEFORE observing quotes or any same-day sell fill.
        desired=[dict(x) for x in intents]
        total=sum(x['reserved_cash'] for x in intents)
        scale=min(1.,max(0.,confirmed)/total) if total else 1.
        for x in intents:
            if x['side']=='BUY':
                x['quantity']*=scale;x['qty']=x['quantity'];x['reserved_cash']=x['quantity']*x['limit_price']*(1+fee)
        if 'ranked_cash' in self.modes:
            remaining=max(0.,confirmed)
            for x,d in zip(intents,desired):
                if x['side']=='BUY':
                    q=min(d['quantity'],remaining/(x['limit_price']*(1+fee)))
                    x['quantity']=x['qty']=q;x['reserved_cash']=q*x['limit_price']*(1+fee)
                    remaining=max(0.,remaining-x['reserved_cash'])
        if 'backfill' in self.modes:
            # Identify actual retained parents after funding and splitting, then
            # reallocate only their original target demand. Never redirect sales.
            keep=sorted(set(x['parent_intent'] for x in map_tickets(intents,day,cap)))
            intents=[dict(desired[k]) for k in keep]
            needed=sum(x['reserved_cash'] for x in intents)
            factor=min(1.,max(0.,confirmed)/needed) if needed else 1.
            for x in intents:
                if x['side']=='BUY':
                    x['quantity']*=factor;x['qty']=x['quantity'];x['reserved_cash']=x['quantity']*x['limit_price']*(1+fee)
        if 'board_only' in self.modes:
            for x in intents:
                if x['quantity']>=1000:
                    x['quantity']=x['qty']=(int(x['quantity'])//1000)*1000
                    x['reserved_cash']=x['quantity']*x['limit_price']*(1+fee) if x['side']=='BUY' else 0.
        if self.changes.get('kind')=='ticket_quota':
            selling=[x for x in intents if x['side']=='SELL'];buying=[x for x in intents if x['side']=='BUY']
            quota=self.changes['sell_tickets'] if any(x['quantity']>=1 for x in buying) else cap
            first=[];later=[];used=0
            for x in selling:
                tickets_needed=len(map_tickets([x],day,cap))
                if used+tickets_needed<=quota:first.append(x);used+=tickets_needed
                else:later.append(x)
            intents=first+buying+later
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
        parking_budget=original_budget if self.changes.get('parking_gate')=='original' else budget
        if parking and (self.changes.get('kind')=='slot_sweep' or len(primary)<parking_budget) and len(tickets)<cap and not any(x['index']==self.etf for x in primary) and np.isfinite(marks[self.etf]) and marks[self.etf]>0:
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
        self.diagnostics.append(dict(date=str(day),prior_nav=nav,
            desired_buy_value=float(np.maximum(errors,0).sum()),
            target_tracking_gap=float(np.abs(errors).sum()/nav),
            exit_inventory_value=float(values[exits].sum()),
            eligible_intents=int(len(indices)),submitted_intents=len(primary),
            eligible_unsubmitted=max(0,len(indices)-len(primary)),
            confirmed_cash=float(confirmed),reserved_cash=float(sum(x['reserved_cash'] for x in primary)),
            actual_tickets=len(map_tickets(primary,day,cap)),
            aged_exit_positions=int(np.sum(exits&(self.ages>=3)))))
        return primary


class GatePlanner:
    def __init__(self,raw,child,controller,keep_policy_cash=True):
        self.raw=raw;self.child=child;self.controller=controller
        self.keep_policy_cash=keep_policy_cash
        self.policy=raw.policy;self.diagnostics=raw.diagnostics;self.study_daily=[]
    def __getattr__(self,name):return getattr(self.child,name)
    def plan(self,qty,marks,cash,weights,fee,cfg,budget,confirmed,day):
        wanted=buy_commitment(qty,marks,cash,weights,fee,cfg,self.policy)
        hold=trim_hold(qty,marks,cash,weights,confirmed,wanted,self.controller.market_ok,self.controller.local_safe,self.keep_policy_cash)
        self.raw._capital_hold=hold
        before=np.asarray(qty)*np.where(np.isfinite(marks),marks,0.)
        nav=float(cash+before.sum());error=before-np.asarray(weights)*nav
        out=self.child.plan(qty,marks,cash,weights,fee,cfg,budget,confirmed,day)
        assert not any(o['side']=='SELL' and hold[o['index']] for o in out)
        self.study_daily.append(dict(date=str(day),prior_nav=nav,prior_cash=float(cash),confirmed=float(confirmed),
            original_target_exposure=float(np.sum(weights)),target_cash_budget=max(0.,1-float(np.sum(weights)))*nav,
            eligible_primary_buy_commitment=wanted,market_confirmed=bool(self.controller.market_ok),
            potential_trim_hold_names=int(hold.sum()),potential_trim_hold_value=float(error[hold].sum()),
            keep_policy_cash=self.keep_policy_cash,submitted_intents=len(out),
            submitted_buy_reservation=float(sum(o['reserved_cash'] for o in out if o['side']=='BUY'))))
        return out
