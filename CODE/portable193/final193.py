"""Produce an explicit terminal, non-continuable observation-period state."""
import copy

def final_state(account, settlement, controller, market_sha256):
    if account['order_date']!='2026-11-30' or settlement['date']!='2026-11-30':raise ValueError('terminal session must be 2026-11-30')
    if controller['stage']!='POST_DECISION' or controller['last_order_date']!='2026-11-30' or controller['last_signal_date']!=account['signal_date']:raise ValueError('terminal controller binding mismatch')
    result=copy.deepcopy(account)
    result.update(signal_date='2026-11-30',order_date=None,positions=settlement['positions'],bank_cash=settlement['bank_cash'],trade_obligations=settlement['trade_obligations'])
    state=copy.deepcopy(controller)
    state.update(stage='FINAL_SETTLED',settled_date='2026-11-30',settled_market_sha256=market_sha256)
    decision={'schema':'strategy193.final.v1','status':'FINAL_NO_NEXT_PLAN','orders':[]}
    return result,decision,state
