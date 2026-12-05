"""Shared self-financing accounting in total-return units, never literal shares."""
import numpy as np

WEIGHT_TOL = 1e-10
CASH = 'CASH'

def canonical_weights(weights):
    values = {s: float(w) for s, w in weights.items()}
    if not values or any(not np.isfinite(w) or w < 0 for w in values.values()):
        raise ValueError('weights must be finite, nonnegative and nonempty')
    total = sum(values.values())
    if abs(total - 1) > WEIGHT_TOL:
        raise ValueError(f'weights sum to {total:.12g}, expected 1; normalise explicitly')
    return {s: w / total for s, w in values.items() if w > 0}

def execute(pre_equity, old_stock_values, target, bps):
    target = canonical_weights(target)
    if not np.isfinite(pre_equity) or pre_equity <= 0:
        raise ValueError('positive finite pretrade wealth required')
    if not np.isfinite(bps) or not 0 <= bps < 10000:
        raise ValueError('cost must be finite and in [0, 10000) bps')
    if CASH in old_stock_values or any(not np.isfinite(v) or v < 0 for v in old_stock_values.values()):
        raise ValueError('old stock values must be finite nonnegative stock positions')
    tol = WEIGHT_TOL * max(1., pre_equity)
    if sum(old_stock_values.values()) > pre_equity + tol:
        raise ValueError('old holdings exceed pretrade wealth')
    names = sorted((set(old_stock_values) | set(target)) - {CASH})
    rate = bps / 10000
    lo, hi = 0., float(pre_equity)
    for _ in range(80):
        mid = (lo + hi) / 2
        notional = sum(abs(target.get(s, 0) * mid - old_stock_values.get(s, 0)) for s in names)
        if mid + rate * notional > pre_equity:
            hi = mid
        else:
            lo = mid
    post = (lo + hi) / 2
    delta = {s: target.get(s, 0) * post - old_stock_values.get(s, 0) for s in names}
    buys = sum(max(v, 0) for v in delta.values())
    sells = sum(max(-v, 0) for v in delta.values())
    cost = rate * (buys + sells)
    cash = target.get(CASH, 0) * post
    stocks = {s: target[s] * post for s in names if target.get(s, 0) > 0}
    old_cash = pre_equity - sum(old_stock_values.values())
    if max(abs(post + cost - pre_equity), abs(sum(stocks.values()) + cash - post),
           abs(old_cash + sells - buys - cost - cash)) > tol:
        raise AssertionError('cash/holdings/cost accounting does not reconcile')
    return dict(post=post, cost=cost, buys=buys, sells=sells, cash=cash, stock_values=stocks,
                gross_turnover=(buys+sells)/pre_equity,
                half_l1=.5*sum(abs(target.get(s,0)-old_stock_values.get(s,0)/pre_equity) for s in names),
                half_l1_including_cash=.5*(sum(abs(target.get(s,0)-old_stock_values.get(s,0)/pre_equity)
                    for s in names)+abs(target.get(CASH,0)-old_cash/pre_equity)))
