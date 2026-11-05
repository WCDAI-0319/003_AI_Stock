import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from strategy160.loader import calculations
from strategy160.runtime import account_view,run,digest
from fixtures import example


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.panel,self.account=example(self.root/'input')
        self.kernel=calculations().kernel

    def tearDown(self):self.tmp.cleanup()

    def test_real_account_requires_declared_trading_calendar(self):
        a=copy.deepcopy(self.account);a['dataset_type']='USER_SUPPLIED'
        with self.assertRaisesRegex(ValueError,'trading_calendar'):
            account_view(a,self.panel,self.kernel)

    def test_settlement_only_dates_do_not_become_order_sessions(self):
        a=copy.deepcopy(self.account);a['dataset_type']='USER_SUPPLIED'
        signal=a['signal_date'];future=[d for d in a['calendar'] if d>signal]
        a['calendar']+=['2024-01-04','2024-01-05']
        a['calendar']=sorted(set(a['calendar']))
        a['order_date']=future[1]
        a['trading_calendar']=[d for d in a['calendar'] if d not in [future[0],future[2]]]
        try:v=account_view(a,self.panel,self.kernel)
        except ValueError as exc:self.fail('separate valid calendars rejected: '+str(exc))
        self.assertEqual(v['due'],a['calendar'][a['calendar'].index(a['order_date'])+2])
        self.assertNotEqual(v['due'],a['trading_calendar'][a['trading_calendar'].index(a['order_date'])+2])

    def test_skipping_real_trading_day_rejects_even_with_settlement_tail(self):
        a=copy.deepcopy(self.account);a['trading_calendar']=a['calendar'].copy()
        a['calendar']+=['2024-01-04','2024-01-05'];a['calendar']=sorted(set(a['calendar']))
        a['order_date']=a['trading_calendar'][-2]
        with self.assertRaisesRegex(ValueError,'next session'):
            account_view(a,self.panel,self.kernel)

    def test_invalid_explicit_calendar_never_falls_back_to_market_dates(self):
        for value in [[],['bad'],[self.account['signal_date']]*2]:
            a=copy.deepcopy(self.account);a['trading_calendar']=value
            with self.assertRaisesRegex(ValueError,'calendar|next session'):
                account_view(a,self.panel,self.kernel)

    def first_state(self):
        _,state=run(self.root/'input/market.npz',self.root/'input/account.json')
        path=self.root/'state.json';path.write_text(json.dumps(state));return path,state

    def test_calendar_revision_rejected_on_continuation(self):
        path,_=self.first_state();_,a=example(self.root/'input',rows=261)
        a['calendar'].remove('2023-06-01')
        (self.root/'input/account.json').write_text(json.dumps(a))
        with self.assertRaisesRegex(ValueError,'calendar'):
            run(self.root/'input/market.npz',self.root/'input/account.json',path)

    def test_unbound_old_state_and_calendar_mode_switch_rejected(self):
        path,state=self.first_state();_,a=example(self.root/'input',rows=261)
        old=copy.deepcopy(state);old['payload'].pop('calendar_binding',None)
        old['payload']['schema']='strategy160.state.v1';old['sha256']=digest(old['payload'])
        path.write_text(json.dumps(old))
        with self.assertRaisesRegex(ValueError,'state'):
            run(self.root/'input/market.npz',self.root/'input/account.json',path)
        path.write_text(json.dumps(state));a['trading_calendar']=a['calendar'].copy()
        (self.root/'input/account.json').write_text(json.dumps(a))
        with self.assertRaisesRegex(ValueError,'calendar'):
            run(self.root/'input/market.npz',self.root/'input/account.json',path)

    def test_state_emits_calendar_binding_and_allows_append_only(self):
        path,state=self.first_state()
        self.assertIn('calendar_binding',state['payload'])
        self.assertEqual(state['payload']['schema'],'strategy160.state.v2')
        example(self.root/'input',rows=261)
        decision,new=run(self.root/'input/market.npz',self.root/'input/account.json',path)
        self.assertEqual(decision['initialization'],'CONTINUATION')
        self.assertEqual(new['payload']['calendar_binding']['mode'],'SYNTHETIC_V1_SHARED_CALENDAR')
