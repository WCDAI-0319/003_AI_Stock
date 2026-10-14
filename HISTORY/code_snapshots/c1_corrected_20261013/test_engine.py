import importlib.util
import unittest
import numpy as np

SPEC=importlib.util.find_spec('engine_corrected')
if SPEC is not None:
    from engine_corrected import SettlementBook, round_price, map_tickets, execute_batch, simulate

def order(index, side, q, limit, venue='BOARD'):
    return dict(index=index, code=str(1101+index), side=side, quantity=q,
                qty=q, limit_price=limit, reserved_cash=q*limit if side=='BUY' else 0.,
                lower_limit=90., upper_limit=110., venue=venue, ordinal=index)

class ContractExists(unittest.TestCase):
    def test_corrected_contract_is_implemented(self):
        self.assertIsNotNone(SPEC, 'Corrected execution contract has not been implemented')

@unittest.skipIf(SPEC is None,'Implementation absent; contract assertion above supplies RED')
class CorrectedEngine(unittest.TestCase):
    def book(self, cash=0.):
        return SettlementBook(cash, ['2017-01-03','2017-01-04','2017-01-05','2017-01-06','2017-01-09'])

    def test_late_sale_never_rewinds_buy_to_open(self):
        batch=[order(0,'SELL',100,102),order(1,'BUY',100,99)]
        book=self.book()
        fills=execute_batch(batch, np.array([[100.,105.,95.,104.],[98.,105.,96.,104.]]),
                            np.ones(2)*1e6, np.array([100.,0.]), book,'2017-01-03',0.,'OHLC','conditional')
        buy=next(f for f in fills if f['side']=='BUY');sell=next(f for f in fills if f['side']=='SELL')
        self.assertGreater(buy['event_time'],sell['event_time'])
        self.assertNotEqual(buy['price'],98.)
        self.assertGreaterEqual(buy['price'],99.-1e-8)

    def test_earlier_low_not_available_after_late_funding(self):
        batch=[order(0,'SELL',100,102),order(1,'BUY',100,99)]
        fills=execute_batch(batch,np.array([[100.,105.,95.,104.],[98.,105.,98.,104.]]),
                            np.ones(2)*1e6,np.array([100.,0.]),self.book(),'2017-01-03',0.,'OLHC','conditional')
        self.assertFalse(any(f['side']=='BUY' for f in fills))

    def test_opening_sale_cannot_retroactively_fund_opening_buy(self):
        batch=[order(0,'SELL',100,102),order(1,'BUY',100,99)]
        fills=execute_batch(batch,np.array([[103.,105.,95.,104.],[98.,105.,96.,104.]]),
                            np.ones(2)*1e6,np.array([100.,0.]),self.book(),'2017-01-03',0.,'OHLC','conditional')
        buy=next(f for f in fills if f['side']=='BUY')
        self.assertGreater(buy['event_time'],0.)
        self.assertNotEqual(buy['price_source'],'OPEN_AUCTION')

    def test_first_odd_lot_auction_cannot_use_same_auction_sale(self):
        batch=[order(0,'SELL',500,95,'ODD_INTRADAY'),order(1,'BUY',400,105,'ODD_INTRADAY')]
        fills=execute_batch(batch,np.array([[100.,110.,90.,100.],[100.,110.,90.,100.]]),
                            np.ones(2)*1e6,np.array([500.,0.]),self.book(),'2017-01-03',0.,'OHLC','conditional')
        buy=next(f for f in fills if f['side']=='BUY')
        self.assertGreater(buy['event_time'],3.*10./270.)

    def test_float_near_first_odd_auction_cannot_bypass_snapshot(self):
        batch=[order(0,'SELL',500,95,'ODD_INTRADAY'),order(1,'BUY',400,105,'ODD_INTRADAY')]
        fills=execute_batch(batch,np.array([[100.,110.,90.,100.],[104.9,105.8,100.,104.]]),
                            np.ones(2)*1e6,np.array([500.,0.]),self.book(),'2017-01-03',0.,'OHLC','conditional')
        buy=next(f for f in fills if f['side']=='BUY')
        self.assertGreater(buy['event_time'],3.*10./270.)

    def test_afterhours_order_cannot_take_intraday_auction_budget(self):
        batch=[order(0,'BUY',200,495,'ODD_AFTERHOURS'),order(1,'BUY',1000,19.8,'BOARD'),order(2,'SELL',200,102,'BOARD')]
        batch[0].update(lower_limit=450.,upper_limit=550.)
        batch[1].update(lower_limit=18.,upper_limit=22.)
        fills=execute_batch(batch,np.array([[500.,510.,490.,510.],[20.,21.,18.2,21.],[100.,101.,99.,100.]]),
                            np.ones(3)*1e6,np.array([0.,0.,500.]),self.book(100000.),'2017-01-03',0.,'OLHC','conditional')
        buy=next(f for f in fills if f['index']==1)
        self.assertAlmostEqual(buy['price'],19.8)

    def test_tplus2_receipt_is_not_in_preopen_settled_bank_budget(self):
        dates=np.array(['2017-01-03','2017-01-04','2017-01-05','2017-01-06','2017-01-09','2017-01-10'])
        panel=dict(dates=dates,codes=np.array(['1101','1102']),
            open=np.full((6,2),98.),high=np.full((6,2),105.),low=np.full((6,2),95.),
            close=np.full((6,2),100.),volume=np.full((6,2),1e6),actions=np.ones((6,2)))
        panel['open'][2,0]=103.
        weights=np.tile([0.,1.],(6,1));weights[0]=[1.,0.]
        cfg=dict(max_orders=15,action_budget=8,execution_buy_band=.99,execution_sell_band=1.02,
                 execution_min_error=.001,planned_funding='whole_targets')
        calendar=[*dates,'2017-01-11','2017-01-12']
        result=simulate(panel,weights,0.,cfg,calendar,integer=True,funding='settled',initial_capital=100000.)
        first=next(f for f in result['fills'] if f['code']=='1102' and f['side']=='BUY')
        self.assertEqual(first['date'],'2017-01-10')

    def test_net_obligation_does_not_become_bank_cash_on_trade_date(self):
        b=self.book(100.)
        due=b.due_date('2017-01-03');self.assertEqual(due,'2017-01-05')
        b.add(due,1000.);b.add(due,-900.)
        self.assertEqual(b.bank_cash,100.)
        self.assertEqual(b.economic_cash,200.)
        b.advance('2017-01-05');self.assertEqual(b.bank_cash,200.)

    def test_receivable_later_than_payment_does_not_fund_it(self):
        b=self.book(0.);b.add('2017-01-06',1000.)
        self.assertFalse(b.can_buy(500.,'2017-01-05'))
        self.assertTrue(b.can_buy(500.,'2017-01-06'))

    def test_settled_policy_does_not_spend_unsettled_sale(self):
        b=self.book(100.);b.add('2017-01-05',1000.)
        self.assertFalse(b.can_buy(500.,'2017-01-05','settled'))
        b.advance('2017-01-05');self.assertTrue(b.can_buy(500.,'2017-01-06','settled'))

    def test_ticks_and_price_boundaries(self):
        self.assertEqual(round_price(49.999,'BUY','1101'),49.95)
        self.assertEqual(round_price(49.999,'SELL','1101'),50.)
        self.assertEqual(round_price(100.1,'BUY','1101'),100.)
        self.assertEqual(round_price(100.1,'SELL','1101'),100.5)
        self.assertEqual(round_price(100.123,'BUY','0050'),100.1)

    def test_rounding_noise_does_not_move_an_exact_tick(self):
        self.assertEqual(round_price(52.900000000000006,'SELL','1101'),52.9)
        self.assertEqual(round_price(52.89999999999999,'BUY','1101'),52.9)
        self.assertEqual(round_price(52.9001,'SELL','1101'),53.)

    def test_board_odd_split_counts_two_tickets(self):
        mapped=map_tickets([order(0,'BUY',2500.9,99)],'2025-01-02',2,True)
        self.assertEqual([x['quantity'] for x in mapped],[2000,500])
        self.assertEqual([x['venue'] for x in mapped],['BOARD','ODD_INTRADAY'])

    def test_actual_action_cap_applies_after_split(self):
        mapped=map_tickets([order(0,'BUY',2500.9,99),order(1,'SELL',3000,102)],'2025-01-02',2,True)
        self.assertLessEqual(len(mapped),2)
        self.assertTrue(all(x['quantity']==int(x['quantity']) for x in mapped))

    def test_2017_odd_lot_has_no_intraday_execution(self):
        mapped=map_tickets([order(0,'BUY',500.9,99)],'2017-01-03',15,True)
        self.assertEqual(mapped[0]['venue'],'ODD_AFTERHOURS')
        fills=execute_batch(mapped,np.array([[98.,105.,96.,104.]]),np.ones(1)*1e6,
                            np.array([0.]),self.book(100000.),'2017-01-03',0.,'OHLC','conditional')
        self.assertEqual(fills,[])

    def test_bad_bar_and_locked_limit_reject(self):
        fills=execute_batch([order(0,'BUY',10,110)],np.array([[110.,110.,110.,110.]]),
                            np.ones(1)*1e6,np.array([0.]),self.book(10000.),'2017-01-03',0.,'OHLC','conditional')
        self.assertEqual(fills,[])

    def test_preopen_funded_buy_survives_unfilled_sell(self):
        batch=[order(0,'SELL',100,102),order(1,'BUY',10,99)]
        batch[1]['preopen_funded']=True
        fills=execute_batch(batch,np.array([[100.,101.,95.,100.],[98.,100.,96.,99.]]),
                            np.ones(2)*1e6,np.array([100.,0.]),self.book(1000.),'2017-01-03',0.,'OLHC','preopen')
        self.assertTrue(any(f['side']=='BUY' and f['event_time']==0. for f in fills))

if __name__=='__main__':unittest.main()
