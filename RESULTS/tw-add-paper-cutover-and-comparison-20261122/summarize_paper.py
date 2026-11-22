"""Create compact comparison tables and separate closed/open position records."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path


def write_table(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(rows)


def collect(replay, strategies):
    daily, orders, cycles, summary, decisions = [], [], [], [], []
    for arm in strategies:
        account = replay[arm]
        previous, peak, drawdown = 1e6, 1e6, 0.
        live, closed = {}, []
        totals = defaultdict(float)
        for settlement, plan in zip(account['days'], account['plans'], strict=True):
            date = settlement['date']
            position = settlement['positions']
            nav = float(settlement['nav'])
            peak = max(peak, nav)
            drawdown = min(drawdown, nav / peak - 1.)
            by_ticket = {f['ticket_id']: f for f in settlement['fills']}
            if len(by_ticket) != len(settlement['fills']):
                raise ValueError('unexpected multiple fills per ticket')
            for outcome, submitted in zip(settlement['tickets'], plan['tickets'], strict=True):
                ticket = outcome['ticket_id']
                fill = by_ticket.get(ticket)
                qty = int(fill['quantity']) if fill else 0
                orders.append(dict(arm=arm, signal=plan['signal'], date=date, due=plan['due'], ticket=ticket,
                                   code=submitted['code'], name=submitted['name'], side=submitted['side'],
                                   venue=submitted['venue'], limit=submitted['limit_price'],
                                   shares=int(submitted['quantity']), model_fill_shares=qty,
                                   model_price=fill['price'] if fill else None, model_status=outcome['status'],
                                   fee_twd=round(fill['fee'], 6) if fill else 0., broker_fill='UNKNOWN'))
            for fill in settlement['fills']:
                code = fill['code']
                if fill['side'] == 'BUY':
                    cycle = live.setdefault(code, dict(code=code, opened=date, units=0, buy_cost=0., net_cash=0.))
                    cycle['units'] += int(fill['quantity'])
                    cycle['buy_cost'] += fill['notional'] + fill['fee']
                    cycle['net_cash'] -= fill['notional'] + fill['fee']
                    continue
                cycle = live[code]
                cycle['units'] -= int(fill['quantity'])
                cycle['net_cash'] += fill['notional'] - fill['fee']
                if not cycle['units']:
                    closed.append(dict(arm=arm, **live.pop(code), closed=date, open_mark_twd=None))
            if {code: cycle['units'] for code, cycle in live.items()} != position:
                raise ValueError('cycle units do not match ending positions')
            fees = sum(f['fee'] for f in settlement['fills'])
            fills = len(by_ticket)
            partial = sum(t['status']=='PARTIAL' for t in settlement['tickets'])
            n_orders = len(plan['tickets'])
            totals['orders'] += n_orders
            totals['fill_tickets'] += fills
            totals['unfilled'] += n_orders-fills
            totals['partial'] += partial
            totals['fees'] += fees
            daily.append(dict(arm=arm, date=date, nav=round(nav, 6), pnl_twd=round(nav-previous, 6),
                              daily_return=round(nav/previous-1, 12), total_return=round(nav/1e6-1, 12),
                              cash_twd=round(float(settlement['bank_cash']), 6),
                              economic_cash_twd=round(float(settlement['economic_cash']), 6),
                              stock_twd=round(float(settlement['market_value']), 6), holdings=len(position),
                              tickets=n_orders, fills=fills, unfilled=n_orders-fills, partial=partial,
                              fee_twd=round(fees, 6), confirmed_power=round(plan['buying_power'], 6)))
            previous = nav
        if account['priority_trace']:
            trace, blocked = account['priority_trace']
            decisions.extend(dict(arm=arm, confirmed_twd=round(r['confirmed_twd'], 6),
                                  desired_twd=round(r['desired_twd'], 6), date=r['date'],
                                  competition=r['competition'], names=r['changed_names'],
                                  held_shift_twd=round(r['held_shift_twd'], 6),
                                  new_shift_twd=round(r['new_shift_twd'], 6), slots_blocked=len(blocked))
                             for r in trace)
        cycles.extend(closed)
        cycles.extend(dict(arm=arm, **cycle, closed=None,
                           open_mark_twd=settlement['marks'][code] * cycle['units'])
                      for code, cycle in live.items())
        wins = sum(row['net_cash'] > 0. for row in closed)
        summary.append(dict(arm=arm, end_nav=round(nav, 6), net_return=round(nav/1e6-1, 12),
                            max_drawdown=round(drawdown, 12), closed=len(closed), wins=wins,
                            win_rate=round(wins/len(closed), 12) if closed else None,
                            still_open=len(live), orders=int(totals['orders']),
                            fills=int(totals['fill_tickets']), unfilled=int(totals['unfilled']),
                            partial=int(totals['partial']), fees_twd=round(totals['fees'], 6),
                            ending_bank_cash=round(float(settlement['bank_cash']), 6),
                            ending_economic_cash=round(float(settlement['economic_cash']), 6),
                            actual_broker_fill='UNKNOWN'))
    return summary, daily, orders, cycles, decisions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('replay', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    replay = json.loads(args.replay.read_bytes())
    assembled = collect(replay, ('193', '193_011', 'control', 'ADD'))
    for name, rows in zip(('SUMMARY', 'DAILY', 'TICKETS', 'CYCLES', 'PRIORITY'), assembled, strict=True):
        write_table(args.destination/(name+'.csv'), rows)
    (args.destination/'SOURCE_EVIDENCE.json').write_text(
        json.dumps(replay['source_evidence'], ensure_ascii=False, sort_keys=True, indent=2)+chr(10),
        encoding='utf-8')


if __name__ == '__main__':
    main()
