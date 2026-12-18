#!/usr/bin/env python3
"""PC-784: certified upper bound on s = d ln T_U / d ln k_{F12->F123} by box partition.

1. Estimates the supremum of s at the analytically maximizing corner
   and checks monotonicity of s in every rate numerically on random points.
2. Builds a bisection tree by best-first greedy refinement: repeatedly split the leaf with
   the largest raw bound, along the rate axis whose split minimizes
   max(child bounds) + 0.1 * min(child bounds). The leaf bound mirrors the task's interval evaluation (task.md, "Certificate and
   scoring"): s_hi = dD_hi / (1 + vA_lo + vB_lo + dC_lo + dD_lo) before clipping at 1.
3. Writes partition.json. The official checker is the final judge (exact rationals).

Usage: python3 solve_pc784.py OUTDIR [max_leaves]
"""
import heapq
import json
import random
import sys
from collections import Counter

# log10(rate / s^-1) intervals, task.md table (Stigler et al. 2011, Table 2).
LOGS = {
    "U_to_F12": (5.30, 6.30),
    "U_to_F34": (5.30, 6.30),
    "U_to_F23": (5.10, 5.70),
    "F12_to_U": (-5.70, -4.30),
    "F34_to_U": (-4.60, -3.60),
    "F23_to_U": (-1.70, -1.10),
    "F12_to_F123": (4.80, 5.20),
    "F123_to_F12": (-0.17, -0.09),
    "F12_to_F1234": (4.60, 5.40),
    "F34_to_F1234": (5.40, 5.80),
}
AXES = list(LOGS)
MAX_DEPTH = 32


def s_point(k):
    """Sensitivity at one rate point, from the task.md formulas."""
    vA = k["U_to_F12"] / (k["F12_to_U"] + k["F12_to_F1234"])
    vB = k["U_to_F34"] / (k["F34_to_U"] + k["F34_to_F1234"])
    dC = k["U_to_F23"] / k["F23_to_U"]
    dD = vA * k["F12_to_F123"] / k["F123_to_F12"]
    return dD / (1 + vA + vB + dC + dD)


def leaf_bound(b):
    """Upper end of the interval enclosure of s on box b (dict axis -> (lo, hi))."""
    kUA, kUB, kUC = b["U_to_F12"], b["U_to_F34"], b["U_to_F23"]
    kAU, kBU, kCU = b["F12_to_U"], b["F34_to_U"], b["F23_to_U"]
    kAD, kDA = b["F12_to_F123"], b["F123_to_F12"]
    kAN, kBN = b["F12_to_F1234"], b["F34_to_F1234"]
    vA_lo = kUA[0] / (kAN[1] + kAU[1])
    vA_hi = kUA[1] / (kAN[0] + kAU[0])
    vB_lo = kUB[0] / (kBN[1] + kBU[1])
    dC_lo = kUC[0] / kCU[1]
    dD_lo = vA_lo * (kAD[0] / kDA[1])
    dD_hi = vA_hi * (kAD[1] / kDA[0])
    # Unclipped: the checker clips at 1, but the raw ratio is what the search must reduce.
    return dD_hi / (1 + vA_lo + vB_lo + dC_lo + dD_lo)


def split(b, axis):
    lo, hi = b[axis]
    mid = (lo + hi) / 2
    return {**b, axis: (lo, mid)}, {**b, axis: (mid, hi)}


UP_AXES = {"U_to_F12", "F12_to_F123", "F34_to_U", "F34_to_F1234", "F23_to_U"}


def true_sup():
    """Approximate the corner value. See observables_context.py for rigorous bounds."""
    from decimal import Decimal, localcontext
    xs = {a: (hi if a in UP_AXES else lo) for a, (lo, hi) in LOGS.items()}
    with localcontext() as ctx:
        ctx.prec = 60
        corner = {a: Decimal(10) ** Decimal(str(x)) for a, x in xs.items()}
        return xs, s_point(corner)


def monotonicity_check(n=20000, seed=1):
    """Sign of ds/dln k_a on random points; returns axis -> set of signs seen."""
    rng = random.Random(seed)
    signs = {a: set() for a in AXES}
    h = 1e-6
    for _ in range(n):
        x = {a: rng.uniform(*LOGS[a]) for a in AXES}
        k = {a: 10 ** x[a] for a in AXES}
        s0 = s_point(k)
        for a in AXES:
            k2 = dict(k)
            k2[a] = k[a] * (1 + h)
            d = s_point(k2) - s0
            if abs(d) > 1e-13 * abs(s0):
                signs[a].add(1 if d > 0 else -1)
    return signs


def build(max_leaves):
    root = {a: (10 ** lo, 10 ** hi) for a, (lo, hi) in LOGS.items()}
    # tree nodes: [axis or None, left, right]; leaves are mutable lists [None]
    root_node = [None]
    heap = [(-leaf_bound(root), 0, 0, root, root_node)]
    counter = 1
    frozen = []  # leaves at max depth
    counts = Counter()
    max_depth = 0
    nleaves = 1
    while nleaves < max_leaves and heap:
        negb, _, depth, box, node = heapq.heappop(heap)
        if depth >= MAX_DEPTH:
            frozen.append((-negb, box))
            continue
        best = None
        for a in AXES:
            l, r = split(box, a)
            bl, br = leaf_bound(l), leaf_bound(r)
            key = max(bl, br) + 0.1 * min(bl, br)  # see variants.py for alternatives
            if best is None or key < best[0]:
                best = (key, a, l, r, bl, br)
        _, a, l, r, bl, br = best
        ln, rn = [None], [None]
        node[:] = [a, ln, rn]
        counts[a] += 1
        max_depth = max(max_depth, depth + 1)
        heapq.heappush(heap, (-bl, counter, depth + 1, l, ln)); counter += 1
        heapq.heappush(heap, (-br, counter, depth + 1, r, rn)); counter += 1
        nleaves += 1
    worst = max([-h[0] for h in heap] + [f[0] for f in frozen])
    return root_node, nleaves, worst, counts, max_depth


def to_json(node):
    if node[0] is None:
        return None
    return [node[0], to_json(node[1]), to_json(node[2])]


def main():
    out = sys.argv[1]
    max_leaves = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    xs, s_star = true_sup()
    print("maximizing corner (log10 k):", {a: xs[a] for a in AXES})
    print(f"sup s (approx.) = {s_star:.15f}  (1 - sup s = {float(1 - s_star):.6e})")
    signs = monotonicity_check()
    print("finite-difference signs on 20000 random points ([] = unresolved):",
          {a: sorted(v) for a, v in signs.items()})
    tree, n, worst, counts, max_depth = build(max_leaves)
    print(f"greedy partition: {n} leaves, float bound {worst:.15f}, "
          f"gap to sup {worst - float(s_star):.3e}")
    print(f"splits (max depth {max_depth}): {dict(counts.most_common())}")
    import os
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "partition.json"), "w") as f:
        json.dump({"partition": to_json(tree)}, f, separators=(",", ":"))
    print("wrote", os.path.join(out, "partition.json"),
          os.path.getsize(os.path.join(out, "partition.json")), "bytes")


if __name__ == "__main__":
    main()
