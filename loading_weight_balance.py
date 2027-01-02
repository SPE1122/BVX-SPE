"""Contiguous alternatives for equal payload utilization; no reordering."""
from itertools import product
from bisect import bisect_left
from itertools import accumulate


def imbalance(weights, capacities):
    ratios = [w/c for w,c in zip(weights, capacities)]
    return max(ratios)-min(ratios)


def balanced_counts(weights, capacities, original_counts, limit=5):
    n, k = len(weights), len(capacities)
    if k < 2 or n < k or any(c <= 0 for c in capacities):
        return []
    prefix = [0.] + list(accumulate(weights))
    total, total_capacity = prefix[-1], sum(capacities)
    if total <= 0 or total > total_capacity+.01:
        return []
    def loads(cuts):
        ends = (0, *cuts, n)
        return [prefix[b]-prefix[a] for a,b in zip(ends,ends[1:])]
    original = tuple(accumulate(original_counts))[:-1]
    baseline = imbalance(loads(original), capacities)
    # Already within 10 percentage points of payload utilization.
    if baseline < .10:
        return []
    targets = [total*c/total_capacity for c in accumulate(capacities)]
    near = [max(1,min(n-1,bisect_left(prefix,t))) for t in targets[:-1]]
    candidates = set()
    # Keep work bounded even with many decks. Try common offsets plus
    # local alternatives near each weighted boundary.
    for delta in (0,-1,1,-2,2,-3,3):
        candidates.add(tuple(i+delta for i in near))
    if k <= 4:
        candidates.update(product(*(range(i-2,i+3) for i in near)))
    candidates = [c for c in candidates
                  if all(a<b for a,b in zip((0,*c),(*c,n)))
                  and all(w<=cap+.001 for w,cap in zip(loads(c),capacities))
                  and imbalance(loads(c),capacities) < baseline-.01]
    candidates.sort(key=lambda c: (imbalance(loads(c),capacities),
                                   max(w/cap for w,cap in zip(loads(c),capacities)),c))
    return [tuple(b-a for a,b in zip((0,*c),(*c,n))) for c in candidates[:limit]]
