#!/usr/bin/env python3
"""PC-784 whole-box extrema (see README for the corner proof) and float samples."""
import itertools, os, random, sys
from decimal import Decimal, getcontext
from fractions import Fraction
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_pc784 import AXES, LOGS
getcontext().prec = 60

def rate_bounds(x):
    """Use Decimal only to guess the grid cell, then prove it by integer powers."""
    j = Fraction(str(x)) * 100
    digits = 30
    scale = 10**digits
    u = int(scale * Decimal(10) ** Decimal(str(x)))
    if j.denominator != 1 or not u**100 <= 10**(100 * digits + j.numerator) < (u+1)**100:
        raise ArithmeticError(f"invalid rate bracket for {x}")
    return Fraction(u, scale), Fraction(u+1, scale)

def obs(k):
    vA = k["U_to_F12"] / (k["F12_to_U"] + k["F12_to_F1234"])
    vB = k["U_to_F34"] / (k["F34_to_U"] + k["F34_to_F1234"])
    zA, zB = vA * k["F12_to_F1234"], vB * k["F34_to_F1234"]
    dC = k["U_to_F23"] / k["F23_to_U"]
    dD = vA * k["F12_to_F123"] / k["F123_to_F12"]
    T = (1 + vA + vB + dC + dD) / (zA + zB)
    wA = zA / (zA + zB)
    return T, 2 * wA - 1, dD / (1 + vA + vB + dC + dD)

def polynomials(a, b, c, r, q, t, d, e, f, g):
    # Rate order and corner argument from Zhang and Cui, Physics Commons #2729.
    R, S = r + f, q + g
    total = (t+c)*e*R*S + a*(d+e)*t*S + b*e*t*R
    A, B = a*f*S, b*g*R
    return (a*d*t*S, total), (total, e*t*(A+B)), (A, A+B)

def corner_bounds(rates):
    # All polynomial coefficients are nonnegative. Bound each ratio outwards.
    low, high = zip(*rates)
    sensitivity, time, weight = [(n1/d2, n2/d1) for (n1, d1), (n2, d2)
                                 in zip(polynomials(*low), polynomials(*high))]
    return sensitivity, time, (2*weight[0]-1, 2*weight[1]-1)

def rounded(lo, hi):
    # Avoid a conversion through float, especially for the largest time.
    value = round(lo * 10**15)
    if value != round(hi * 10**15):
        raise ArithmeticError("ambiguous rounding")
    return f"{Decimal(value).scaleb(-15):.15f}"

box = [tuple(map(rate_bounds, LOGS[a])) for a in AXES]
corners = {bits: corner_bounds([axis[bit] for axis, bit in zip(box, bits)])
           for bits in itertools.product((0, 1), repeat=len(AXES))}
for i, name in enumerate(("s", "T_U (s)", "w_A - w_B")):
    # For the route gap, keep one representative per tie (c, t, d, e irrelevant).
    values = {bits: bounds[i] for bits, bounds in corners.items()
              if i != 2 or not any(bits[j] for j in (2, 5, 6, 7))}
    for choose in (min, max):
        bits = choose(values, key=values.get)
        lo, hi = values[bits]
        for other, (left, right) in values.items():
            if other != bits and (hi >= left if choose is min else lo <= right):
                raise ArithmeticError(f"unresolved {name} extremum")
        print(f"{name} {choose.__name__} at {''.join(map(str, bits))} (rounded): {rounded(lo, hi)}")

rng = random.Random(2)
Tr = []
for _ in range(20000):
    k = {a: 10 ** rng.uniform(*LOGS[a]) for a in AXES}
    Tr.append(float(obs(k)[0]))
print(f"T_U on 20000 random log-uniform points: [{min(Tr):.6g}, {max(Tr):.6g}] s")
mid = {a: 10 ** (sum(LOGS[a]) / 2) for a in AXES}
print(f"T_U at the log-midpoint of every interval: {float(obs(mid)[0]):.6g} s, s = {float(obs(mid)[2]):.6f}")
