#!/usr/bin/env python3
"""Compare split-key variants of the best-first greedy (solve_pc784.build) at 4096 leaves.
Usage: python3 variants.py OUTDIR"""
import heapq, json, math, os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_pc784 import AXES, LOGS, MAX_DEPTH, leaf_bound, split, true_sup

KEYS = {
    "minmax": lambda bl, br, b: (max(bl, br), bl + br),
    "sumlog": lambda bl, br, b: (math.log(bl) + math.log(br),),
    "max+0.5min": lambda bl, br, b: (max(bl, br) + 0.5 * min(bl, br),),
    "max+0.1min": lambda bl, br, b: (max(bl, br) + 0.1 * min(bl, br),),
    "max+0.02min": lambda bl, br, b: (max(bl, br) + 0.02 * min(bl, br),),
}

def build(key, max_leaves=4096):
    root = {a: (10 ** lo, 10 ** hi) for a, (lo, hi) in LOGS.items()}
    rootn = [None]; heap = [(-leaf_bound(root), 0, 0, root, rootn)]; c = 1; n = 1; frozen = []
    use = Counter(); maxd = 0
    while n < max_leaves and heap:
        nb, _, d, b, node = heapq.heappop(heap)
        if d >= MAX_DEPTH:
            frozen.append(-nb); continue
        best = None
        for a in AXES:
            l, r = split(b, a); bl, br = leaf_bound(l), leaf_bound(r)
            k = key(bl, br, b)
            if best is None or k < best[0]: best = (k, a, l, r, bl, br)
        _, a, l, r, bl, br = best
        ln, rn = [None], [None]; node[:] = [a, ln, rn]; use[a] += 1; maxd = max(maxd, d + 1)
        heapq.heappush(heap, (-bl, c, d + 1, l, ln)); heapq.heappush(heap, (-br, c + 1, d + 1, r, rn)); c += 2; n += 1
    worst = max([-h[0] for h in heap] + frozen)
    return rootn, worst, use, maxd

def tojson(nd):
    return None if nd[0] is None else [nd[0], tojson(nd[1]), tojson(nd[2])]

if __name__ == "__main__":
    out = sys.argv[1]; res = {}
    for name, key in KEYS.items():
        tree, w, use, maxd = build(key)
        res[name] = (w, tree)
        print(f"{name:12s} bound {w:.6f}  max depth {maxd}  splits {dict(use)}", flush=True)
    name = min(res, key=lambda k: res[k][0])
    os.makedirs(out, exist_ok=True)
    json.dump({"partition": tojson(res[name][1])}, open(os.path.join(out, "partition.json"), "w"), separators=(",", ":"))
    print("best", name, res[name][0])
