import unittest
from decimal import Decimal

from daily_settlement import settle_session


class DailySettlementTest(unittest.TestCase):
    def setUp(self):
        self.account = {'order_date': '2026-11-09', 'bank_cash': '1000000',
                        'positions': {'2466': 1186}, 'trade_obligations': [
                            {'due': '2026-11-10', 'amount': '-860285.949075'}]}
        self.orders = [{'code': '2466', 'side': 'SELL', 'quantity': '325',
                        'limit_price': '300.5', 'venue': 'ODD_INTRADAY', 'status': 'PLANNED'}]
        self.bars = {'2466': {'open': 303, 'high': 328.5, 'low': 303,
                              'close': 328.5, 'volume': 100000, 'reference': 299}}
        self.calendar = ['2026-11-06', '2026-11-09', '2026-11-10', '2026-11-11']

    def run_session(self, actions=()):
        return settle_session(self.account, self.orders, self.bars,
                              '2026-11-09', self.calendar, actions)

    def test_odd_lot_model_and_cash_conservation(self):
        result = self.run_session()
        self.assertEqual(result['fills'][0]['price'], 305.5)
        self.assertEqual(result['positions'], {'2466': 861})
        self.assertEqual(Decimal(result['economic_cash']),
                         Decimal('1000000') - Decimal('860285.949075') +
                         Decimal('325') * Decimal('305.5') * Decimal('0.9965'))
        self.assertEqual(Decimal(result['nav']), Decimal(result['economic_cash']) +
                         Decimal('861') * Decimal('328.5'))

    def test_reject_action_on_owned_stock_and_replay(self):
        with self.assertRaisesRegex(ValueError, 'corporate action'):
            self.run_session(['2466'])
        settled = self.run_session()
        with self.assertRaisesRegex(ValueError, 'refuse replay'):
            settle_session(settled, self.orders, self.bars, '2026-11-09', self.calendar, [])

    def test_limit_not_touched_and_duplicate_ticket(self):
        self.orders[0]['limit_price'] = '330'
        self.assertEqual(self.run_session()['tickets'][0]['status'], 'UNFILLED')
        self.orders[0]['ticket_id'] = 'same'
        self.orders.append(dict(self.orders[0]))
        with self.assertRaisesRegex(ValueError, 'duplicate ticket'):
            self.run_session()

    def test_locked_limit_is_not_assumed_to_fill(self):
        self.bars['2466'].update(open=269.5, high=269.5, low=269.5, close=269.5)
        self.orders[0]['limit_price'] = '269.5'
        result = self.run_session()
        self.assertEqual(result['tickets'][0]['status'], 'LOCKED_LIMIT')
        self.assertEqual(result['fills'], [])


if __name__ == '__main__':
    unittest.main()
