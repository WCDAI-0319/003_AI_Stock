"""Entry-only risk budget; caller passes pre-funding parent intents."""
import math

def cap_intents(intents, holdings, marks, nav, risk, loss, phase):
    used = {}
    results, audit = [], []
    for original in intents:
        item = dict(original)
        i = int(item['index'])
        wanted = float(item['quantity'])
        if item['side'] != 'BUY':
            results.append(item)
            continue
        p = float(marks[i])
        ready = (phase == 'READY' and loss is not None and math.isfinite(loss)
                 and loss > 0 and math.isfinite(p) and p > 0 and nav > 0)
        remaining = None
        if ready:
            cap = math.floor(nav * risk / (p * loss))
            remaining = max(0., cap - float(holdings[i]) - used.get(i, 0.))
            allowed = min(wanted, remaining)
        else:
            allowed = wanted
        used[i] = used.get(i, 0.) + allowed
        item['quantity'] = item['qty'] = allowed
        if 'reserved_cash' in item:
            item['reserved_cash'] *= allowed / wanted if wanted else 0.
        results.append(item)
        audit.append(dict(index=i, phase=phase, wanted_qty=wanted, allowed_qty=allowed,
                          cut_qty=wanted-allowed, mark=p, remaining_qty=remaining))
    return results, audit
