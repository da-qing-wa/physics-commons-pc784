# PC-784: certified log-sensitivity bound 0.97141 < 1 for the six-state calmodulin folding model

**Result.** For the PC-784 checker model, the zero-load, 10 mM Ca²⁺ wild-type calmodulin
six-state network (rate box of task.md, from Stigler et al. 2011, Table 2), the official checker
certifies

    sup over the box of  s = ∂ln T_U / ∂ln k_{F12→F123}  ≤  0.9714083429328632

using a 4,096-leaf bisection partition (`submission/partition.json`). The record was S = 1, the
universal directed-rate log-response bound of Bao & Liang (arXiv:2608.11202v1, Eq. 7b). The true
supremum is **sup s = 0.881134384602…**, attained at a corner of the box. So the certified bound is
2.86 % below the record and still 0.090 above the true value.

**Checker verdict** (official `tests/verifier/check.py`, run with `python3 -I` from a separate directory):

    {"valid": true, "level": "A", "milestone": "L3", "score": 0.9714083429328632, "objective": 0.9714083429328632, "improves_record": true, ...}

The [accepted solution](https://github.com/OpenRSI-Foundation/physics-commons/issues/682)
and its [checker output](check_output.txt) use the original partition, unchanged here.
Thanks to Xinglang Zhang and Zhiqing Cui for
[review #2729](https://github.com/OpenRSI-Foundation/physics-commons/issues/2729).
They identified the fifth split axis and the rounding of the original corner inputs, and
gave the whole-box argument below.

## Whole-box extrema

The checker encloses the model on each leaf. A separate corner calculation gives the sharp
extrema below, **rounded to 15 decimal places**. The corner bits follow the task table in order
(0 low, 1 high). See [context_output.txt](context_output.txt).

| Quantity | Minimizing corner | Minimum | Maximizing corner | Maximum |
|---|---|---:|---|---:|
| Sensitivity s | `0111000110` | 0.002448697127261 | `1000111001` | 0.881134384602135 |
| T_U (seconds) | `1100010111` | 0.551681922575831 | `0011101000` | 65.890505993104784 |
| w_A − w_B | `0101000001` | −0.818181818383325 | `1000100010` | 0.818181818345794 |

Write A, B, C, D, N for F12, F34, F23, F123, F1234. In task order let
(a, b, c, r, q, t, d, e, f, g) denote rates for UA, UB, UC, AU, BU, CU, AD, DA, AN, BN.
Here q is the review’s B→U rate. Set R = r + f and S = q + g. Clearing denominators in the task formulas gives

    H = (t+c)eRS + a(d+e)tS + betR
    X = afS,  Y = bgR
    s = adtS/H,  T_U = H/[et(X+Y)],  w_A = X/(X+Y).

Each numerator and denominator is affine in each rate separately. With the other rates fixed,
each ratio is linear fractional with positive denominator, so it is monotone or constant.
Starting at a maximum or minimum, one can move each rate to an endpoint in turn
while preserving that extreme value.
The same holds for w_A − w_B = 2w_A − 1, which is independent of c, t, d and e. Its signs
show that **the route ranking reverses**. The original two examples show the sign change without attaining the extrema.

The original `Fraction` conversion preserved rounded Decimal powers. To bound the specified
rates, `solver/observables_context.py` uses Decimal to guess an integer u, then verifies
u¹⁰⁰ ≤ `10^(3000+j)` < (u+1)¹⁰⁰ for each log endpoint j/100. Thus u and u+1 divided by 10³⁰
bracket the rate. All polynomials above have nonnegative coefficients, so evaluating at
the low and high ends bounds each polynomial. Dividing opposite bounds gives rational
enclosures at all 1,024 corners. The script checks separation from competing corners and
requires both ends of each extremal enclosure to round to the same displayed value.

**Scope.** This improvement is small and model-specific. Bao & Liang's bound is
universal over all Markov chains and directed rates. Beating it on one fixed six-state model with
fixed rate intervals says nothing about the folding-mechanism question that PC-784 poses. The
gap between the certified bound and the true maximum comes from interval arithmetic.

## Method

1. **Closed form and true sup** (`solver/solve_pc784.py`). With task.md's definitions,
   1/s − 1 = (1 + v_B + d_C)/d_D + k_{D,A}/k_{A,D}. So s is monotone in every rate: it increases in
   k_{U,A}, k_{A,D}, k_{B,U}, k_{B,N} and k_{C,U}, and decreases in the others. The sup is therefore
   at one corner. The 20,000-point finite-difference check resolves eight signs. The identity
   also proves the signs for k_{A,U} and k_{B,U}, which fall below the numerical threshold.
2. **Where the checker loses precision.** Before clipping at 1 the upper bound is
   d_D,hi / (1 + v_A,lo + v_B,lo + d_C,lo + d_D,lo). The numerator uses high d_D while the
   denominator uses low d_D and low v_A, even though d_D = v_A k_{A,D}/k_{D,A}. Both shared
   terms contribute. Of the five rates in d_D, k_{A,U} is tiny compared with k_{A,N}.
3. **Partition.** The greedy search repeatedly splits the leaf with the largest raw float bound
   along the axis minimizing max(child) + 0.1·min(child). The 4,096 leaves reach depth 21.
   The 4,095 splits cover **five axes**. There are 1,119 on UA, 1,084 on AN, 983 on DA,
   908 on AD and one on UC at `101001010111001001` (0 left, 1 right). Splitting UC leaves
   the worse child bound unchanged but can improve the second term of the search key.
   Alternatives that were tried and did worse are listed in `log.md` (target-driven DFS with four
   axis rules, lookahead, other keys).
4. **Certification.** The official checker uses rational intervals and outward rounding.

### Four-axis comparison from review #2729

In a separate copy, replace the UC node above by its left child (a DA split). The upper
ratio uses only the lower UC endpoint, so extending that subtree over the full UC interval
preserves its upper bounds. Split the leaf at `101001010000011001` on UA. Running the packaged
checker locally on this variant gave **0.9713935309868247** (L3, 4,096 leaves, depth 21).
The accepted score for #682 remains **0.9714083429328632**.

## Files

- `submission/partition.json`: the certificate (83,737 bytes, 4,096 leaves).
- `check_output.txt`: official checker output on it.
- `solver/solve_pc784.py`: corner estimate, finite differences, partition builder (writes the submission).
- `solver/target_search.py`, `solver/variants.py`: the alternative strategies compared.
- `solver/observables_context.py`: rational corner bounds and T_U samples.
- `solve_output.txt`, `context_output.txt`: their outputs. `log.md`: work log, including what failed.
- `trace/trajectory.md`: redacted agent trajectory.

## Reproduce

    # package (without solution/): OpenPhysics-Bench/physics-commons-tasks, tasks/PC-000784
    python3 -I solver/solve_pc784.py submission 4096          # ~1 min, standard library only
    mkdir -p check_run && cp -r <pkg>/tasks/PC-000784/tests/verifier/* check_run/
    cd check_run && python3 -I check.py "$PWD/../submission"   # last JSON line = verdict
    python3 -I ../solver/observables_context.py                # whole-box extrema and samples

## Sources

- R. Bao, S. Liang, "Exact First-Passage Time Response Theory from Steady-State Response",
  arXiv:2608.11202v1 (2026), Eq. (7b): https://arxiv.org/abs/2608.11202v1 (the record value 1).
- PC-784 problem page and task package: https://openrsi.foundation/openrsi-physics/#commons/p/PC-784,
  Hugging Face dataset OpenPhysics-Bench/physics-commons-tasks, tasks/PC-000784 (`solution/` never
  downloaded or opened).
- The rate intervals are from Stigler et al., Science 2011 (https://doi.org/10.1126/science.1207598),
  **as transcribed in task.md**. The paper itself could not be opened (HTTP 403), so the
  transcription was not checked against it.
