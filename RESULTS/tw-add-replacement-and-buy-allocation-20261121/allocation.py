"""Allocate confirmed pre-open B0 cash across eligible whole-share buy intents."""

from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from math import isfinite, tanh
from pathlib import Path
from runpy import run_path


ZERO, ONE, TWENTY = Decimal(0), Decimal(1), Decimal(20)
BOARD_LOT = 1000
HOLDING_LIMIT = 15


def buy_reservation(quantity, rounded_limit, fee):
    """Return limit notional plus B0 commission at the two venue minimums."""
    price, fee = Decimal(str(rounded_limit)), Decimal(str(fee))
    return _reservation(quantity, price, price * fee)


def _venue_cost(quantity, price, commission, minimum):
    if not quantity:
        return ZERO
    return quantity * price + max(minimum, quantity * commission)


def _reservation(quantity, price, commission):
    boards, odd = divmod(quantity, BOARD_LOT)
    return (_venue_cost(boards * BOARD_LOT, price, commission, TWENTY)
            + _venue_cost(odd, price, commission, ONE))


def _venue_quantity(cash, price, commission, minimum):
    if cash <= minimum:
        return 0
    return int(min((cash - minimum) // price, cash // (price + commission)))


@lru_cache(maxsize=1)
def _original_round_price():
    root = Path(__file__).resolve().parents[2]
    source = root / "CODE/c1_execution_activation_20261014/engine_activation.py"
    return run_path(str(source))["round_price"]


@dataclass(frozen=True)
class _Buy:
    key: int
    cap: int
    price: Decimal
    commission: Decimal
    weight: Decimal

    def cost(self, quantity):
        return _reservation(quantity, self.price, self.commission)

    def affordable(self, cash):
        if self.cost(self.cap) <= cash:
            return self.cap
        # Buying one more share can remove an odd ticket at a board boundary.
        # Find the largest affordable board block, then search its odd tail.
        boards = min(self.cap // BOARD_LOT,
                     _venue_quantity(cash, self.price * BOARD_LOT,
                                     self.commission * BOARD_LOT, TWENTY))
        board_shares = boards * BOARD_LOT
        odd_cash = cash - self.cost(board_shares)
        odd = min(self.cap - board_shares, BOARD_LOT - 1,
                  _venue_quantity(odd_cash, self.price, self.commission, ONE))
        return board_shares + odd


def _weight(order, rule, score):
    if rule == "PROP":
        demand = Decimal(str(order["reserved_cash"]))
        if not demand.is_finite() or demand <= ZERO:
            raise ValueError("positive desired reservation required for PROP")
        return demand
    if rule == "WEIGHT" and isfinite(score):
        return Decimal(str(1 + 0.5 * tanh(score)))
    return ONE


def _targets(orders, cash, maximum):
    """Share cash by weight and redistribute any capped amounts."""
    weights = sum((order.weight for order in orders), ZERO)
    for order in sorted(orders, key=lambda buy: maximum[buy.key] / buy.weight):
        value = min(maximum[order.key], cash * order.weight / weights)
        yield order, value
        cash -= value
        weights -= order.weight


def _fund(orders, amounts, cash):
    if not orders or cash <= ZERO:
        return cash
    spent = {order.key: order.cost(amounts[order.key]) for order in orders}
    capacity = {order.key: order.cost(order.cap) for order in orders}
    active = orders
    while active and cash > ZERO:
        available = {order.key: capacity[order.key] - spent[order.key] for order in active}
        deficits = {}
        for order, target in _targets(active, cash, available):
            k = order.key
            quantity = order.affordable(spent[k] + target)
            reservation = order.cost(quantity)
            cash -= reservation - spent[k]
            deficits[k] = spent[k] + target - reservation
            amounts[k], spent[k] = quantity, reservation

        feasible = [order for order in active
                    if order.affordable(spent[order.key] + cash) > amounts[order.key]]
        if len(feasible) == len(active):
            # All orders in the previous split can still use some of the cash.
            # Resolve indivisible remainders by cash shortfall, then B0 priority.
            for order in sorted(feasible, key=lambda buy: (-deficits[buy.key], buy.key)):
                k = order.key
                amounts[k] = order.affordable(spent[k] + cash)
                cash -= order.cost(amounts[k]) - spent[k]
            break
        active = feasible
    return cash


def allocate(desired, qty, money, fee, codes, rule, scores, caps=None, *, round_price=None):
    """Return integer share quantities keyed by original BUY order position.

    PROP weights use B0's original desired cash. EQUAL assigns equal dollars,
    and WEIGHT uses 1 + 0.5*tanh(score), with an unknown score neutral at 1.
    Supply only confirmed cash, pre-open positions, and causal scores/caps.
    A nonfinite or None cap blocks that symbol when a cap array is supplied.
    An optional engine round_price callback receives (raw limit, "BUY", code).
    """
    if rule not in ("PROP", "EQUAL", "WEIGHT"):
        raise ValueError("unknown allocation rule")
    cash, fee = Decimal(str(money)), Decimal(str(fee))
    if not cash.is_finite() or not fee.is_finite() or fee < ZERO:
        raise ValueError("finite buying power and nonnegative finite fee required")
    amounts = {k: 0 for k, order in enumerate(desired) if order["side"] == "BUY"}
    if cash <= ZERO or not amounts:
        return amounts

    slots = max(0, HOLDING_LIMIT - sum(holding >= 1 for holding in qty))
    known_indices = set()
    held, entrants = [], []
    for k in amounts:
        original = desired[k]
        i = int(original["index"])
        if i in known_indices:
            raise ValueError("B0 desired BUY orders must have unique indices")
        known_indices.add(i)
        held_position = qty[i] >= 1
        if not held_position and not slots:
            continue
        raw_cap = original["quantity"] if caps is None else caps[i]
        if raw_cap is None or not isfinite(raw_cap) or raw_cap < 1:
            continue
        cap = min(int(raw_cap), int(original["quantity"]))
        if cap < 1:
            continue
        raw_price = float(original["limit_price"])
        if not isfinite(raw_price) or raw_price <= 0:
            continue
        if round_price is None:
            round_price = _original_round_price()
        price = Decimal(str(round_price(raw_price, "BUY", codes[i])))
        if not price.is_finite() or price <= ZERO:
            continue
        score = scores[i] if rule == "WEIGHT" and scores is not None else float("nan")
        order = _Buy(k, cap, price, price * fee, _weight(original, rule, score))
        if order.cost(1) <= cash:
            (held if held_position else entrants).append(order)

    offset = 0
    while True:
        admitted = entrants[offset:offset + slots]
        offset += len(admitted)
        held.extend(admitted)
        cash = _fund(held, amounts, cash)
        slots -= sum(amounts[order.key] > 0 for order in admitted)
        if not slots or not admitted or offset == len(entrants) or cash == ZERO:
            return amounts
        held = [order for order in held if amounts[order.key] > 0]
