#!/usr/bin/env python3
"""Context numbers for PC-784 (not part of the certificate):
- exact w_A - w_B at two admissible corner points (route-ranking reversal);
- T_U at the 1024 corners and on random points (sampled range, not certified)."""
import itertools, os, random, sys
from decimal import Decimal, getcontext
from fractions import Fraction
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_pc784 import AXES, LOGS
getcontext().prec = 60

def rate(x):
    return Fraction(Decimal(10) ** Decimal(str(x)))

def obs(k):
    vA = k["U_to_F12"] / (k["F12_to_U"] + k["F12_to_F1234"])
    vB = k["U_to_F34"] / (k["F34_to_U"] + k["F34_to_F1234"])
    zA, zB = vA * k["F12_to_F1234"], vB * k["F34_to_F1234"]
    dC = k["U_to_F23"] / k["F23_to_U"]
    dD = vA * k["F12_to_F123"] / k["F123_to_F12"]
    T = (1 + vA + vB + dC + dD) / (zA + zB)
    wA = zA / (zA + zB)
    return T, 2 * wA - 1, dD / (1 + vA + vB + dC + dD)

def point(choice):
    return {a: rate(LOGS[a][c]) for a, c in zip(AXES, choice)}

# Route reversal: favour F12 (kUA hi, kAN hi, kUB lo, kBN lo) and the opposite.
hiA = {a: 0 for a in AXES}; hiA.update({"U_to_F12": 1, "F12_to_F1234": 1})
hiB = {a: 0 for a in AXES}; hiB.update({"U_to_F34": 1, "F34_to_F1234": 1, "U_to_F12": 0})
for name, ch in (("F12-favouring corner", hiA), ("F34-favouring corner", hiB)):
    T, g, s = obs(point([ch[a] for a in AXES]))
    print(f"{name}: w_A - w_B = {float(g):+.12f}, T_U = {float(T):.6g} s")
Ts = [float(obs(point(c))[0]) for c in itertools.product((0, 1), repeat=len(AXES))]
print(f"T_U over the 1024 corners: [{min(Ts):.6g}, {max(Ts):.6g}] s")
rng = random.Random(2)
Tr = []
for _ in range(20000):
    k = {a: 10 ** rng.uniform(*LOGS[a]) for a in AXES}
    Tr.append(float(obs(k)[0]))
print(f"T_U on 20000 random log-uniform points: [{min(Tr):.6g}, {max(Tr):.6g}] s")
mid = {a: 10 ** (sum(LOGS[a]) / 2) for a in AXES}
print(f"T_U at the log-midpoint of every interval: {float(obs(mid)[0]):.6g} s, s = {float(obs(mid)[2]):.6f}")
