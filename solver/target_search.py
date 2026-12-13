#!/usr/bin/env python3
"""Target-driven partition for PC-784: for a target t, split each box until its certified
bound (same leaf formula as solve_pc784.leaf_bound) is <= t; bisect on t so the tree fits in
4096 leaves and depth 32. Several axis-choice rules are compared.

Usage: python3 target_search.py OUTDIR
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_pc784 import AXES, LOGS, MAX_DEPTH, leaf_bound, split, true_sup  # noqa: E402

MAX_LEAVES = 4096


def dd_logwidth(b, a):
    """Contribution of axis a to ln(dD_hi/dD_lo) or to ln(dC) spread."""
    lo, hi = b[a]
    if a == "F12_to_F1234":
        u = b["F12_to_U"]
        return math.log((hi + u[1]) / (lo + u[0]))
    return math.log(hi / lo)


def rule_minmax(b, t):
    best = None
    for a in AXES:
        l, r = split(b, a)
        key = (max(leaf_bound(l), leaf_bound(r)), leaf_bound(l) + leaf_bound(r))
        if best is None or key < best[0]:
            best = (key, a)
    return best[1]


DD_AXES = ["U_to_F12", "F12_to_F123", "F123_to_F12", "F12_to_F1234"]
DC_AXES = ["U_to_F23", "F23_to_U"]


def rule_width(b, t):
    """Split the dD axis with the largest log-width, unless a dC split lets one child pass."""
    for a in DC_AXES:
        l, r = split(b, a)
        if leaf_bound(r if a == "U_to_F23" else l) <= t:
            return a
    return max(DD_AXES, key=lambda a: dd_logwidth(b, a))


def rule_excess(b, t):
    """Minimize the summed log-excess of the two children over the target."""
    best = None
    for a in AXES:
        l, r = split(b, a)
        e = sum(max(0.0, math.log(leaf_bound(c) / t)) for c in (l, r))
        if best is None or e < best[0]:
            best = (e, a)
    return best[1]


def rule_lookahead(b, t, depth=2):
    """Pick the axis minimizing the leaf count of a depth-limited lookahead tree."""
    def cost(box, d):
        if leaf_bound(box) <= t:
            return 1
        if d == 0:
            return 1 + 8 * math.log(leaf_bound(box) / t) / 0.01  # crude remaining-cost proxy
        return min(cost(split(box, a)[0], d - 1) + cost(split(box, a)[1], d - 1)
                   for a in DD_AXES + DC_AXES)
    return min(DD_AXES + DC_AXES,
               key=lambda a: cost(split(b, a)[0], depth - 1) + cost(split(b, a)[1], depth - 1))


def build(t, rule, cap=MAX_LEAVES):
    """Return (tree, leaves) or (None, leaves>cap) if the budget or depth is exceeded."""
    root = {a: (10 ** lo, 10 ** hi) for a, (lo, hi) in LOGS.items()}
    count = [0]

    def rec(b, depth):
        if leaf_bound(b) <= t:
            count[0] += 1
            if count[0] > cap:
                raise OverflowError
            return None
        if depth >= MAX_DEPTH:
            raise OverflowError
        a = rule(b, t)
        l, r = split(b, a)
        return [a, rec(l, depth + 1), rec(r, depth + 1)]

    try:
        tree = rec(root, 0)
    except OverflowError:
        return None, cap + 1
    return tree, count[0]


def search(rule, lo=0.8812, hi=1.0, iters=22):
    best = None
    for _ in range(iters):
        mid = (lo + hi) / 2
        tree, n = build(mid, rule)
        if tree is None:
            lo = mid
        else:
            hi = mid
            best = (mid, tree, n)
    return best


def main():
    out = sys.argv[1]
    rules = {"minmax": rule_minmax, "width": rule_width, "excess": rule_excess}
    if len(sys.argv) > 2 and sys.argv[2] == "lookahead":
        rules["lookahead"] = rule_lookahead
    _, s_star = true_sup()
    results = {}
    for name, rule in rules.items():
        res = search(rule)
        if res is None:
            print(f"{name:10s} no tree <= 1 within budget")
            continue
        t, tree, n = res
        results[name] = res
        print(f"{name:10s} target {t:.6f}  leaves {n}  gap to sup {t - float(s_star):.4e}",
              flush=True)
    name = min(results, key=lambda k: results[k][0])
    t, tree, n = results[name]
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "partition.json")
    with open(path, "w") as f:
        json.dump({"partition": tree}, f, separators=(",", ":"))
    print(f"best rule {name}: target {t:.6f}, {n} leaves; wrote {path} "
          f"({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
