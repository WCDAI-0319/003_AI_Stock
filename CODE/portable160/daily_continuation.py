"""Connect one independently sourced model session to the frozen controller.

This is an offline calculation boundary. Callers must first authenticate and
date the supplied market, corporate-action and calendar sources. It neither
fetches data nor publishes a workbook or an account checkpoint.
"""
import copy
import json
import tempfile
from pathlib import Path

from daily_settlement import settle_session
from strategy160.runtime import digest, read_market, run


def continue_session(account, prior_decision, state_path, market_path,
                     trading_calendar, settlement_calendar,
                     trade_actions, next_actions):
    """Settle the prior orders and plan the next trading day once.

    All inputs describe one already observed, qualified session. The lists of
    action codes must have independently verified coverage for their dates.
    The controller validates the historical market and calendar prefixes.
    """
    if trade_actions is None or next_actions is None:
        raise ValueError('dated corporate-action coverage is required')
    if prior_decision.get('schema') != 'strategy160.decision.v1':
        raise ValueError('invalid prior strategy decision')
    day = prior_decision['order_date']
    if prior_decision['account_sha256'] != digest(account):
        raise ValueError('prior decision and account differ')
    if account['order_date'] != day or prior_decision['signal_date'] != account['signal_date']:
        raise ValueError('prior decision date differs from account')
    state = json.loads(Path(state_path).read_text(encoding='utf8'))
    payload = state['payload']
    if (state.get('sha256') != digest(payload)
            or payload.get('schema') != 'strategy160.state.v2'
            or payload.get('last_order_date') != day
            or payload.get('last_signal_date') != account['signal_date']
            or payload.get('market_prefix_sha256') != prior_decision['market_sha256']
            or payload.get('code_identity') != prior_decision['code_identity']):
        raise ValueError('prior controller state does not match order date')
    panel = read_market(market_path)
    if str(panel['dates'][-1]) != day or str(panel['dates'][-2]) != account['signal_date']:
        raise ValueError('market must append precisely the settled session')
    if trading_calendar != sorted(set(trading_calendar)) or day not in trading_calendar:
        raise ValueError('invalid trading calendar')
    index = trading_calendar.index(day)
    if index + 1 >= len(trading_calendar):
        raise ValueError('next trading date is unavailable')
    next_day = trading_calendar[index + 1]
    codes = panel['codes'].astype(str).tolist()
    required = set(account['positions']) | {item['code'] for item in prior_decision['orders']}
    bars = {}
    for code in required:
        if code not in codes:
            raise ValueError('held or ordered code missing from market')
        column = codes.index(code)
        bars[code] = {key: float(panel[key][-1, column])
                      for key in ('open', 'high', 'low', 'close', 'volume')}
        bars[code]['reference'] = float(panel['close'][-2, column])
    result = settle_session(account, prior_decision['orders'], bars, day,
                            settlement_calendar, trade_actions)
    next_account = copy.deepcopy(account)
    next_account.update(signal_date=day, order_date=next_day,
                        positions=result['positions'], bank_cash=result['bank_cash'],
                        trade_obligations=result['trade_obligations'],
                        calendar=list(settlement_calendar),
                        actions_today=list(next_actions))
    if 'trading_calendar' in account:
        next_account['trading_calendar'] = list(trading_calendar)
    elif trading_calendar != settlement_calendar:
        raise ValueError('synthetic calendar axes differ')
    with tempfile.TemporaryDirectory(prefix='paper-continuation-') as directory:
        account_path = Path(directory) / 'account.json'
        account_path.write_text(json.dumps(next_account, ensure_ascii=False), encoding='utf8')
        decision, next_state = run(market_path, account_path, state_path)
    if decision['initialization'] != 'CONTINUATION' or decision['input_state_sha256'] != state['sha256']:
        raise ValueError('controller did not continue the supplied state')
    return {'settlement': result, 'account': next_account,
            'decision': decision, 'next_state': next_state}
