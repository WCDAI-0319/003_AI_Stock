"""Synthetic economic cases; these are not research wallets or bank receipts."""
from decimal import Decimal as D
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class RealShareBookTests(unittest.TestCase):
    def setUp(self):
        path = ROOT / 'CODE/real_share_book_20261027.py'
        self.assertTrue(path.exists(), 'separate real-share book is not implemented')
        spec = importlib.util.spec_from_file_location('real_share_book_tests', path)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.calendar = ['2025-01-16','2025-01-17','2025-01-20','2025-01-21','2025-01-22']
        self.book = self.m.ShareBook('10000', {'0050': '1000'}, calendar=self.calendar)
        self.ex = ('2025-01-17', 'PREOPEN')
        self.pay = ('2025-02-20', 'CLOSE')
        self.eligible = self.m.Eligibility('evt', '0050', '1000',
            ('2025-01-16', 'CLOSE'), ('primary-synthetic-fixture',))

    def cash(self, **kw):
        args = dict(event_id='evt', code='0050', ex_at=self.ex, pay_at=self.pay,
                    per_share='2.7', evidence=('primary-synthetic-fixture',))
        args.update(kw)
        return self.m.CashTerms(**args)

    def bonus(self, **kw):
        args = dict(event_id='evt', code='0050', ex_at=self.ex,
                    deliver_at=('2025-02-20', 'CLOSE'),
                    tradable_at=('2025-02-21', 'PREOPEN'),
                    new_per_old='0.05', evidence=('primary-synthetic-fixture',))
        args.update(kw)
        return self.m.BonusTerms(**args)

    def test_cash_ex_creates_receivable_without_shares_or_free_cash(self):
        self.book.cash_dividend(self.cash(), self.eligible, self.ex)
        self.assertEqual(self.book.tradable('0050'), D('1000'))
        self.assertEqual(self.book.cash_claims_total, D('2700'))
        self.assertEqual(self.book.bank_cash, D('10000'))
        self.assertEqual(self.book.buying_power(('2025-02-21', 'CLOSE')), D('10000'))
        self.assertEqual(self.book.nav({'0050': '97.3'}), D('110000'))

    def test_payment_transfers_receivable_once_without_nav_inflation(self):
        self.book.cash_dividend(self.cash(), self.eligible, self.ex)
        before = self.book.nav({'0050': '97.3'})
        self.book.advance(self.pay)
        self.assertEqual(self.book.bank_cash, D('12700'))
        self.assertEqual(self.book.cash_claims_total, 0)
        self.assertEqual(self.book.nav({'0050': '97.3'}), before)
        self.book.advance(self.pay)
        self.assertEqual(self.book.bank_cash, D('12700'))

    def test_announced_payday_does_not_assume_preopen_credit(self):
        self.book.cash_dividend(self.cash(), self.eligible, self.ex)
        self.book.advance(('2025-02-20', 'PREOPEN'))
        self.assertEqual(self.book.buying_power(self.pay), D('10000'))
        self.book.advance(self.pay)
        self.assertEqual(self.book.buying_power(('2025-02-21', 'PREOPEN')), D('12700'))

    def test_missing_payment_clock_blocks_before_any_mutation(self):
        with self.assertRaisesRegex(ValueError, 'payment'):
            self.book.cash_dividend(self.cash(pay_at=None), self.eligible, self.ex)
        self.assertEqual(self.book.cash_claims_total, 0)
        self.assertEqual(self.book.bank_cash, D('10000'))

    def test_eligibility_is_fixed_before_ex_and_survives_sale(self):
        self.book.cash_dividend(self.cash(), self.eligible, self.ex)
        self.book.trade('s1', '0050', 'SELL', '1000', '97.3', '0.0035',
                        ('2025-01-17', 'CLOSE'), ('2025-01-21', 'CLOSE'))
        self.assertEqual(self.book.tradable('0050'), 0)
        self.assertEqual(self.book.cash_claims_total, D('2700'))

    def test_late_or_wrong_eligibility_rejected_atomically(self):
        for eligible in [self.m.Eligibility('evt', '0050', '1000', self.ex, ('src',)),
                         self.m.Eligibility('other', '0050', '1000', ('2025-01-16','CLOSE'), ('src',)),
                         self.m.Eligibility('evt', '9999', '1000', ('2025-01-16','CLOSE'), ('src',))]:
            with self.assertRaisesRegex(ValueError, 'eligibility'):
                self.book.cash_dividend(self.cash(), eligible, self.ex)
        self.assertEqual(self.book.cash_claims_total, 0)

    def test_duplicate_event_cannot_pay_twice(self):
        self.book.cash_dividend(self.cash(), self.eligible, self.ex)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.book.cash_dividend(self.cash(), self.eligible, self.ex)
        self.assertEqual(self.book.cash_claims_total, D('2700'))

    def test_missing_evidence_and_negative_nan_terms_rejected(self):
        for kw in [dict(evidence=()), dict(per_share='-1'), dict(per_share='NaN')]:
            with self.assertRaises(ValueError):
                self.book.cash_dividend(self.cash(**kw), self.eligible, self.ex)
        self.assertEqual(self.book.cash_claims_total, 0)

    def test_stock_bonus_is_pending_not_sellable_before_both_clocks(self):
        self.book.stock_bonus(self.bonus(), self.eligible, self.ex)
        self.assertEqual(self.book.tradable('0050'), D('1000'))
        self.assertEqual(self.book.pending_shares('0050'), D('50'))
        self.assertEqual(self.book.nav({'0050': '100'}), D('115000'))
        self.book.advance(('2025-02-20', 'CLOSE'))
        self.assertEqual(self.book.tradable('0050'), D('1000'))
        self.book.advance(('2025-02-21', 'PREOPEN'))
        self.assertEqual(self.book.tradable('0050'), D('1050'))
        self.assertEqual(self.book.pending_shares('0050'), 0)

    def test_no_sale_of_undelivered_bonus(self):
        self.book.stock_bonus(self.bonus(), self.eligible, self.ex)
        with self.assertRaisesRegex(ValueError, 'inventory'):
            self.book.trade('s1', '0050', 'SELL', '1050', '100', '0.0035',
                            ('2025-01-17','CLOSE'), ('2025-01-21','CLOSE'))
        self.assertEqual(self.book.tradable('0050'), D('1000'))

    def test_missing_or_impossible_delivery_clock_rejected(self):
        for kw in [dict(deliver_at=None),dict(tradable_at=None),
                   dict(tradable_at=('2025-02-19','CLOSE'))]:
            with self.assertRaisesRegex(ValueError, 'delivery|tradable'):
                self.book.stock_bonus(self.bonus(**kw), self.eligible, self.ex)
        self.assertEqual(self.book.pending_shares('0050'), 0)

    def test_fraction_is_separate_and_never_free_sellable_or_cash(self):
        e = self.m.Eligibility('evt','0050','101',('2025-01-16','CLOSE'),('src',))
        self.book.stock_bonus(self.bonus(), e, self.ex)
        self.book.advance(('2025-02-21','PREOPEN'))
        self.assertEqual(self.book.tradable('0050'), D('1005'))
        self.assertEqual(self.book.fractional_shares('0050'), D('0.05'))
        self.assertEqual(self.book.bank_cash, D('10000'))
        with self.assertRaisesRegex(ValueError, 'fraction'):
            self.book.nav({'0050':'100'})
        self.assertEqual(self.book.nav({'0050':'100'},fraction_values={'evt':'5'}), D('110505'))

    def test_four_for_one_split_preserves_value_and_creates_no_cash(self):
        t = self.m.SplitTerms('split','0050',self.ex,('2025-01-20','PREOPEN'),
                             ('2025-01-20','PREOPEN'),'4',('src',))
        self.book.split(t, self.ex)
        self.assertEqual(self.book.tradable('0050'), 0)
        self.assertEqual(self.book.pending_shares('0050'), D('4000'))
        self.assertEqual(self.book.nav({'0050':'25'}), D('110000'))
        self.book.advance(('2025-01-20','PREOPEN'))
        self.assertEqual(self.book.tradable('0050'), D('4000'))
        self.assertEqual(self.book.bank_cash,D('10000'))

    def test_split_over_pending_stock_requires_explicit_mapping(self):
        self.book.stock_bonus(self.bonus(),self.eligible,self.ex)
        t = self.m.SplitTerms('split','0050',('2025-01-20','PREOPEN'),
                             ('2025-01-21','PREOPEN'),('2025-01-21','PREOPEN'),'4',('src',))
        with self.assertRaisesRegex(ValueError, 'pending.*mapping'):
            self.book.split(t,('2025-01-20','PREOPEN'))
        self.assertEqual(self.book.tradable('0050'),D('1000'))

    def test_trade_cash_tplus2_and_dividend_claims_stay_separate(self):
        self.book.cash_dividend(self.cash(),self.eligible,self.ex)
        self.book.trade('s1','0050','SELL','100','100','0.0035',
                        ('2025-01-17','CLOSE'),('2025-01-21','CLOSE'))
        self.assertEqual(self.book.trade_cash_total,D('9965'))
        self.assertEqual(self.book.cash_claims_total,D('2700'))
        self.assertEqual(self.book.buying_power(('2025-01-21','CLOSE')),D('19965'))
        self.book.advance(('2025-01-21','CLOSE'))
        self.assertEqual(self.book.bank_cash,D('19965'))
        self.assertEqual(self.book.cash_claims_total,D('2700'))

    def test_unfunded_buy_cannot_use_unpaid_dividend(self):
        self.book.cash_dividend(self.cash(),self.eligible,self.ex)
        with self.assertRaisesRegex(ValueError,'fund'):
            self.book.trade('b1','0050','BUY','110','100','0.0035',
                            ('2025-01-17','CLOSE'),('2025-01-21','CLOSE'),
                            tradable_at=('2025-01-21','CLOSE'))
        self.assertEqual(self.book.trade_cash_total,0)

    def test_filled_buy_unsettled_shares_retained_as_owned_not_sellable(self):
        self.book.trade('b1','0050','BUY','10','100','0.0035',
                        ('2025-01-16','CLOSE'),('2025-01-20','CLOSE'),
                        tradable_at=('2025-01-20','CLOSE'))
        self.assertEqual(self.book.economic_shares('0050'),D('1010'))
        self.assertEqual(self.book.tradable('0050'),D('1000'))
        e=self.m.Eligibility('evt','0050','1010',('2025-01-16','CLOSE'),('src',))
        self.book.cash_dividend(self.cash(),e,self.ex)
        self.assertEqual(self.book.cash_claims_total,D('2727'))

    def test_trade_settlement_cannot_be_fabricated_tplus0(self):
        with self.assertRaisesRegex(ValueError,'settlement'):
            self.book.trade('s1','0050','SELL','10','100','0.0035',self.ex,self.ex)

    def test_trade_tplus2_uses_validated_calendar_instead_of_calendar_days(self):
        with self.assertRaisesRegex(ValueError,'T\\+2'):
            self.book.trade('s1','0050','SELL','10','100','0.0035',
                            ('2025-01-17','CLOSE'),('2025-01-20','CLOSE'))
        self.assertEqual(self.book.tradable('0050'),D('1000'))

    def test_trade_requires_bound_calendar_and_future_debits_remain_reserved(self):
        b=self.m.ShareBook('10000',{'0050':'1000'})
        with self.assertRaisesRegex(ValueError,'calendar'):
            b.trade('b1','0050','BUY','10','100','0.0035',
                    ('2025-01-16','CLOSE'),('2025-01-20','CLOSE'),
                    tradable_at=('2025-01-20','CLOSE'))
        self.book.trade('b1','0050','BUY','90','100','0.0035',
                        ('2025-01-16','CLOSE'),('2025-01-20','CLOSE'),
                        tradable_at=('2025-01-20','CLOSE'))
        self.assertEqual(self.book.buying_power(('2025-01-17','CLOSE')),D('968.5'))

    def test_action_id_cannot_overwrite_existing_buy_share_claim(self):
        self.book.trade('b1','0050','BUY','10','100','0.0035',
                        ('2025-01-16','CLOSE'),('2025-01-20','CLOSE'),
                        tradable_at=('2025-01-20','CLOSE'))
        e=self.eligible._replace(event_id='trade:b1')
        self.book.stock_bonus(self.bonus(event_id='trade:b1'),e,self.ex)
        self.assertEqual(self.book.pending_shares('0050'),D('60'))
        self.assertEqual(self.book.trade_cash_total,D('-1003.5'))

    def test_buy_id_cannot_overwrite_existing_action_share_claim(self):
        e=self.m.Eligibility('trade:b1','0050','101',('2025-01-16','CLOSE'),('src',))
        self.book.stock_bonus(self.bonus(event_id='trade:b1'),e,self.ex)
        self.book.trade('b1','0050','BUY','10','100','0.0035',
                        ('2025-01-17','CLOSE'),('2025-01-21','CLOSE'),
                        tradable_at=('2025-01-21','CLOSE'))
        self.assertEqual(self.book.pending_shares('0050'),D('15'))
        self.assertEqual(self.book.fractional_shares('0050'),D('0.05'))
        self.book.advance(('2025-02-21','PREOPEN'))
        self.assertEqual(self.book.tradable('0050'),D('1015'))

    def test_date_only_invalid_or_backwards_clock_rejected(self):
        for at in ['2025-01-17',('2025-02-30','CLOSE'),('2025-01-17','NOON')]:
            with self.assertRaises(ValueError):self.book.advance(at)
        self.book.advance(('2025-01-18','PREOPEN'))
        with self.assertRaisesRegex(ValueError,'rewind'):
            self.book.advance(self.ex)

    def test_total_return_or_adjusted_marks_cannot_double_count_dividend(self):
        self.book.cash_dividend(self.cash(),self.eligible,self.ex)
        with self.assertRaisesRegex(ValueError,'raw'):
            self.book.nav({'0050':'100'},price_basis='TOTAL_RETURN_ADJUSTED')

    def test_mark_required_for_all_economic_inventory(self):
        with self.assertRaisesRegex(ValueError,'mark'):
            self.book.nav({})


if __name__ == '__main__':
    unittest.main()
