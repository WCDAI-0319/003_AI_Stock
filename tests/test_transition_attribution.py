"""Synthetic saved-event joins; never rerun a strategy or rebuild states."""
import sys,unittest
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CODE'))
import transition_attribution as a

class TransitionAttributionTests(unittest.TestCase):
    def fills(self,rows):
        return pd.DataFrame([dict(t=t,code=code,side=side,quantity=qty,fee=fee,
            ticket_id=i,parent_intent=i,status='FILLED')
            for i,(t,code,side,qty,fee) in enumerate(rows)])
    def states(self,n=9):
        return dict(dates=np.array(['2020-01-%02d'%(i+1) for i in range(n)]),
            codes=np.array(['1111','0050']),stock_state=np.ones((n,2),dtype=int),
            market_state=np.ones(n,dtype=int),calendar_index=np.arange(n),
            market_allowed=np.ones(n,dtype=bool),pair_reason=np.full((n,2),5))
    def test_repeated_sell_days_share_one_cycle_and_one_fee_ownership(self):
        f=self.fills([(1,'1111','SELL',5,1),(2,'1111','SELL',5,2),
                      (3,'1111','SELL',5,3),(5,'1111','BUY',4,4)])
        cycles=a.trade_cycles(f,9)
        self.assertEqual(len(cycles),1)
        self.assertEqual(cycles[0]['sell_days'],3)
        self.assertEqual(cycles[0]['fee'],10)
        self.assertEqual(cycles[0]['end_t'],5)
        self.assertEqual(cycles[0]['censor'],'BUY')
    def test_same_day_buy_sell_breaks_cycle_and_end_censor_is_explicit(self):
        f=self.fills([(1,'1111','SELL',5,1),(3,'1111','SELL',2,2),
                      (3,'1111','BUY',3,3),(5,'1111','SELL',2,4)])
        c=a.trade_cycles(f,9)
        self.assertEqual([r['censor'] for r in c],['SAME_DAY_BOTH','PERIOD_END'])
        self.assertEqual(c[0]['end_t'],2)
        self.assertEqual(c[1]['start_t'],5)
    def test_board_odd_tickets_are_one_parent_partial_fill_stays_partial(self):
        o=pd.DataFrame([dict(t=2,code='1111',side='BUY',parent_intent=0,ticket_id=i,
            quantity=q,status=status) for i,q,status in [(0,1000,'FILLED'),(1,20,'NO_TOUCH')]])
        f=o.iloc[:1].copy();f['fee']=2.;f['notional']=100.
        result=a.parent_orders(o,f)
        self.assertEqual(len(result),1)
        self.assertEqual(result.iloc[0]['tickets'],2)
        self.assertEqual(result.iloc[0]['filled_quantity'],1000)
        self.assertAlmostEqual(result.iloc[0]['fill_fraction'],1000/1020)
        self.assertIn('NO_TOUCH',result.iloc[0]['statuses'])
    def test_unknown_or_calendar_gap_never_stitched(self):
        s=self.states();s['stock_state'][4,0]=0
        self.assertEqual(a.event_window(s,2,0)[:2],(3,'UNKNOWN'))
        s=self.states();s['calendar_index'][4:]+=2
        self.assertEqual(a.event_window(s,2,0)[:2],(3,'CALENDAR_GAP'))
    def test_simultaneous_market_stock_transition_is_one_event_and_no_future_context(self):
        s=self.states();s['stock_state'][2:,0]=2;s['market_state'][2:]=2
        prior=np.zeros((9,2));prior[2,0]=5
        events,counters=a.event_anchors(s,prior,[])
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]['triggers'],'MARKET|STOCK')
        self.assertEqual(counters['raw_trigger_flags'],2)
        # A future SELL cycle cannot create an earlier reentry context.
        s=self.states();s['stock_state'][:2,0]=2
        events,_=a.event_anchors(s,np.zeros((9,2)),[dict(code='1111',start_t=4,end_t=8,censor='PERIOD_END')])
        self.assertEqual(events,[])
    def test_missing_signal_trace_is_unknown_not_order_date(self):
        s=self.states();o=pd.DataFrame([dict(t=3,code='1111',side='SELL',parent_intent=0,
            ticket_id=0,quantity=5,status='FILLED')]);f=o.copy();f['fee']=2.;f['notional']=100.
        ev=dict(t=2,k=0,code='1111',direction='EXIT',triggers='STOCK',conflict=False)
        out=a.event_chain(ev,s,a.parent_orders(o,f),pd.DataFrame(),pd.DataFrame(),np.ones((9,2)))
        self.assertEqual(out['signal_status'],'UNKNOWN_NO_FULL_TRACE')
        self.assertTrue(pd.isna(out['signal_delay']))
        self.assertEqual(out['order_delay'],1)
        self.assertEqual(out['fill_delay'],1)
    def test_proxy_reference_is_prior_close_and_nonfinite_not_zero(self):
        p=np.arange(1,19,dtype=float).reshape(9,2)
        self.assertEqual(a.reference_return(p,3,3,0),0)
        want=p[4,0]/p[2,0]-1
        self.assertEqual(a.reference_return(p,3,5,0),want)
        p[5:,0]=99999
        self.assertEqual(a.reference_return(p,3,5,0),want)
        p[2,0]=np.nan;self.assertTrue(np.isnan(a.reference_return(p,3,5,0)))

    def test_opposed_same_day_conflicts_not_pooled_with_primary_events(self):
        s=self.states();o=pd.DataFrame([dict(t=3,code='1111',side='SELL',parent_intent=0,
            ticket_id=0,quantity=5,status='FILLED')]);f=o.copy();f['fee']=2.
        ev=dict(t=2,k=0,code='1111',direction='EXIT',triggers='STOCK',conflict=False)
        r=a.event_chain(ev,s,a.parent_orders(o,f),pd.DataFrame(),pd.DataFrame(),np.ones((9,2)))
        r.update(id='one',name='fixed',scenario='F0')
        summary=a.summarize(pd.DataFrame([r,dict(r,conflict=True)]))
        self.assertEqual(len(summary),2)
        self.assertEqual(sorted(summary.events),[1,1])
    def test_first_fill_day_fraction_includes_unfilled_other_parent(self):
        s=self.states();o=pd.DataFrame([dict(t=3,code='1111',side='SELL',parent_intent=i,
            ticket_id=i,quantity=q,status=status) for i,q,status in [(0,5,'FILLED'),(1,7,'NO_TOUCH')]])
        f=o.iloc[:1].copy();f['fee']=2.
        ev=dict(t=2,k=0,code='1111',direction='EXIT',triggers='STOCK',conflict=False)
        r=a.event_chain(ev,s,a.parent_orders(o,f),pd.DataFrame(),pd.DataFrame(),np.ones((9,2)))
        self.assertAlmostEqual(r['first_fill_fraction'],5/12)

    def test_reversal_unknown_and_period_end_are_not_false_no_reversal(self):
        for future_unknown in [False,True]:
            s=self.states()
            if future_unknown:s['stock_state'][4,0]=0
            ev=dict(t=2 if future_unknown else 7,k=0,code='1111',direction='EXIT',triggers='STOCK',conflict=False)
            p=pd.DataFrame(columns=['code','side','t','filled_quantity','statuses','tickets','fee','quantity'])
            r=a.event_chain(ev,s,p,pd.DataFrame(),pd.DataFrame(),np.ones((9,2)))
            self.assertIsNone(r['opposing_transition_5s'])
            self.assertIn('CENSORED',r['opposing_5s_status'])
    def test_cycle_fee_coverage_explicitly_reconciles_ambiguous_and_initial_buys(self):
        f=self.fills([(0,'1111','BUY',5,1),(1,'1111','SELL',5,2),
            (3,'1111','SELL',2,3),(3,'1111','BUY',3,4),(5,'1111','SELL',2,5)])
        c=a.trade_cycles(f,9)
        coverage=a.cycle_fee_coverage(f,c)
        self.assertAlmostEqual(coverage.fee.sum(),15.)
        self.assertAlmostEqual(coverage.loc[coverage.category=='CYCLE_OWNED','fee'].sum(),7.)
        self.assertAlmostEqual(coverage.loc[coverage.category=='MIXED_SIDE_EXCLUDED','fee'].sum(),7.)
        self.assertAlmostEqual(coverage.loc[coverage.category=='NO_SELL_CYCLE','fee'].sum(),1.)

    def test_original_two_up_confirmation_delay_stays_separate_from_trade_delay(self):
        s=self.states();s['market_allowed'][:3]=False
        ev=dict(t=2,k=0,code='1111',direction='ENTRY',triggers='MARKET',conflict=False)
        p=pd.DataFrame(columns=['code','side','t','filled_quantity','statuses','tickets','fee','quantity'])
        r=a.event_chain(ev,s,p,pd.DataFrame(),pd.DataFrame(),np.ones((9,2)))
        self.assertEqual(r['market_confirmation_delay'],1)
        self.assertTrue(pd.isna(r['signal_delay']))
        self.assertTrue(pd.isna(r['fill_delay']))
