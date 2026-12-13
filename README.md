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

Full line: `check_output.txt`. The checker's other enclosures (hulls over the leaves):

| quantity | checker enclosure | context (not certified) |
|---|---|---|
| T_U (s) | [0.516915, 67.5467] | 1024 corners: [0.5517, 65.89]; log-midpoint 5.674 |
| w_A − w_B | [−0.818182, +0.818182] | exact corner values +0.818181818197 and −0.818181818184 |
| s | [0.002357, 0.971408] | true sup 0.881134 |

The route weights admit **no uniform ranking**. At two admissible corners, w_A − w_B has opposite
signs (exact rational evaluation in `solver/observables_context.py`), so the final entry via F12 or
via F34 dominates depending on the rates.

**Scope; please read.** This improvement is small and model-specific. Bao & Liang's bound is
universal over all Markov chains and directed rates. Beating it on one fixed six-state model with
fixed rate intervals says nothing about the folding-mechanism question that PC-784 poses. The
certified number is also limited by the checker's interval arithmetic, not by the physics (see
Method).

## Method

1. **Closed form and true sup** (`solver/solve_pc784.py`). With task.md's definitions,
   1/s − 1 = (1 + v_B + d_C)/d_D + k_{D,A}/k_{A,D}. So s is monotone in every rate: it increases in
   k_{U,A}, k_{A,D}, k_{B,U}, k_{B,N} and k_{C,U}, and decreases in the others. The sup is therefore
   at one corner, evaluated in exact rationals (10^x to 60 digits): 0.881134384602135. A random
   gradient-sign check on 20,000 points confirms the signs. Note that d_C (10^6.2 … 10^7.4) is
   comparable to d_D (≤ 1.2×10⁷), which is why sup s is well below 1.
2. **Where the checker loses.** On a leaf the checker bounds s by
   d_D,hi / (1 + v_A,lo + v_B,lo + d_C,lo + d_D,lo). Every term is an exact extremum except that
   d_D appears twice. The overestimate is therefore set by the spread of d_D = k_{U,A} k_{A,D} /
   ((k_{A,U}+k_{A,N}) k_{D,A}) over the leaf, which spans four rate axes. Splitting the d_C axes
   cannot help the worst leaves, which sit at d_C's minimum.
3. **Partition.** Best-first greedy on a floating-point mirror of that leaf bound: repeatedly split
   the leaf with the largest unclipped bound, along the axis minimizing max(child) + 0.1·min(child),
   until there are 4,096 leaves. The resulting tree splits only the four d_D axes, with max depth 21.
   Alternatives that were tried and did worse are listed in `log.md` (target-driven DFS with four
   axis rules, lookahead, other keys: 0.9715–1.0008). The gap falls slowly with leaf count
   (256 → 1.24, 1024 → 1.066, 4096 → 0.9714), because each leaf near the maximizing corner needs a
   d_D spread of about 1–2 % across four axes.
4. **Certification** is entirely by the official checker (exact rationals, outward rounding).

## Files

- `submission/partition.json`: the certificate (83,737 bytes, 4,096 leaves).
- `check_output.txt`: official checker output on it.
- `solver/solve_pc784.py`: true sup, monotonicity check, partition builder (writes the submission).
- `solver/target_search.py`, `solver/variants.py`: the alternative strategies compared.
- `solver/observables_context.py`: route-reversal corners and sampled T_U (context only).
- `solve_output.txt`, `context_output.txt`: their outputs. `log.md`: work log, including what failed.
- `trace/trajectory.md`: redacted agent trajectory.

## Reproduce

    # package (without solution/): OpenPhysics-Bench/physics-commons-tasks, tasks/PC-000784
    python3 -I solver/solve_pc784.py submission 4096          # ~1 min, standard library only
    mkdir -p check_run && cp -r <pkg>/tasks/PC-000784/tests/verifier/* check_run/
    cd check_run && python3 -I check.py "$PWD/../submission"   # last JSON line = verdict
    python3 -I ../solver/observables_context.py                # context numbers

## Sources

- R. Bao, S. Liang, "Exact First-Passage Time Response Theory from Steady-State Response",
  arXiv:2608.11202v1 (2026), Eq. (7b): https://arxiv.org/abs/2608.11202v1 (the record value 1).
- PC-784 problem page and task package: https://openrsi.foundation/openrsi-physics/#commons/p/PC-784,
  Hugging Face dataset OpenPhysics-Bench/physics-commons-tasks, tasks/PC-000784 (`solution/` never
  downloaded or opened).
- The rate intervals are from Stigler et al., Science 2011 (https://doi.org/10.1126/science.1207598),
  **as transcribed in task.md**. The paper itself could not be opened (HTTP 403), so the
  transcription was not checked against it.
