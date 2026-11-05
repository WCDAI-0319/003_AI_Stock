import copy
import json
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
import reference_check as reference

class BindingTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(hasattr(reference,'validate_artifacts'),'independent artifact binding validator missing')
        self.panel=dict(dates=np.array(['2026-10-07','2026-10-08']),codes=np.array(['0050','1101']),close=np.ones((2,2)))
        self.account=dict(signal_date='2026-10-08',order_date='2026-10-12',trading_calendar=['2026-10-07','2026-10-08','2026-10-12'],calendar=['2026-10-07','2026-10-08','2026-10-12','2026-10-13','2026-10-14'])
        self.state=dict(payload=dict(schema='strategy160.state.v2',codes=['0050','1101'],code_identity='CODE',environment=reference.environment(),last_signal_date='2026-10-08',last_order_date='2026-10-12',market_prefix_sha256=reference.market_digest(self.panel),calendar_binding=dict(mode='EXPLICIT_TRADING_AND_SETTLEMENT_V1',trading_calendar=self.account['trading_calendar'],settlement_calendar=self.account['calendar'])))
        self.state['sha256']=reference.digest(self.state['payload'])
        self.decision=dict(schema='strategy160.decision.v1',dataset_type='USER_SUPPLIED',environment=reference.environment(),code_identity='CODE',signal_date='2026-10-08',order_date='2026-10-12',market_sha256=reference.market_digest(self.panel),account_sha256=reference.digest(self.account),calendar_mode='EXPLICIT_TRADING_AND_SETTLEMENT_V1',calendar_binding_sha256=reference.digest(self.state['payload']['calendar_binding']),settlement_due_date='2026-10-14',input_state_sha256=None,initialization='FRESH_CONTROLLER')
    def check(self):reference.validate_artifacts(self.panel,self.account,self.decision,self.state,'CODE')
    def test_valid_binding(self):self.check()
    def test_decision_date_only_corruption_rejected(self):
        self.decision['order_date']='2026-10-13'
        with self.assertRaisesRegex(ValueError,'binding'):self.check()
    def test_calendar_change_with_recomputed_capsule_digest_rejected(self):
        self.state['payload']['calendar_binding']['settlement_calendar']=self.account['calendar'][:-1]
        self.state['sha256']=reference.digest(self.state['payload'])
        with self.assertRaisesRegex(ValueError,'binding'):self.check()
    def test_bad_capsule_digest_rejected(self):
        self.state['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'digest'):self.check()

if __name__=='__main__':unittest.main()
