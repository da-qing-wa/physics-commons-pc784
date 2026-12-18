# PC-784 work log (2026-12-13)

All commands were run from the project root unless noted. `check_run/` holds a copy of
`pkg/tasks/PC-000784/tests/verifier/`.

## 1. Setup
- `gh issue list --repo OpenRSI-Foundation/physics-commons --state all --search "PC-784"` returned
  four unrelated fuzzy matches (#260, #10, #475, #181). There is no PC-784 submission.
- Downloaded the package with `huggingface_hub.snapshot_download(..., allow_patterns=["tasks/PC-000784/**"],
  ignore_patterns=["tasks/PC-000784/solution/**"])`. The `solution/` folder was never downloaded or opened.
- Read task.md (same as instruction.md) and check.py in full.

## 2. Baseline and red-team (official checker, `python3 -I check.py <abs dir>` in check_run/)
- `{"partition": null}` → L2, objective 1.0. The raw leaf ratio is >1, so the checker's clip to 1 applies.
- borderline_unit_bound → L2 (1.0). The other five red-team cases → L0 with the expected messages
  (missing half, extra keys/numbers, duplicate key, nonfinite number, out-of-range axis).

## 3. Where the overestimate comes from
check.py computes, per leaf, s_hi = dD_hi / (1 + vA_lo + vB_lo + dC_lo + dD_lo), clipped at 1.
The upper numerator uses dD_hi, but the denominator uses dD_lo and vA_lo. Both matter
because dD contains vA. The separate vA term is small near the maximum.

**Correction to my brief's orientation note.** The brief said d_D dominates, with d_C etc.
around 1e2–1e3, so that sup s ≈ 1 − 1e-5. That is wrong: d_C = k_{U,F23}/k_{F23,U} ranges over
10^6.2 … 10^7.4, comparable to d_D (≤ 1.17e7). In fact sup s ≈ 0.881.

## 4. True supremum (`solver/solve_pc784.py`)
- Monotonicity: write 1/s − 1 = (1 + vB + dC)/dD + vA/dD, where vA/dD = k_{D,A}/k_{A,D} does not
  depend on kUA, kAU or kAN. Hence s increases in kUA, kAD, kBU, kBN and kCU, and decreases in
  kAU, kAN, kDA, kUB and kUC. A numerical check of the gradient sign on 20,000 random log-uniform
  points agrees for all 8 axes with a visible effect. kAU and kBU change s by <1e-13 relative and
  show no sign numerically; the analytic argument covers them.
- Maximizing corner (log10 k): U→F12 6.3, U→F34 5.3, U→F23 5.1, F12→U −5.7, F34→U −3.6,
  F23→U −1.1, F12→F123 5.2, F123→F12 −0.17, F12→N 4.6, F34→N 5.8.
- **sup s = 0.881134384602135** (rounded, originally evaluated using 60-digit Decimal powers), so 1 − sup s = 0.1189.

## 5. Partition search
Float mirror of the checker's leaf bound; best-first: split the leaf with the largest bound.
- v0: ranked leaves by the clipped bound min(1, ·). Every split ties at 1, so the search made no
  progress (bound 1.0 at 4096 leaves). **Failed**. Fixed by ranking on the unclipped ratio.
- Key = (max child, sum) ["minmax"], unclipped: 256 leaves → 1.2405, 1024 → 1.0657, 4096 → 0.971550.
- Target-driven DFS with bisection on the target (`solver/target_search.py`, 22 bisection steps):
  - minmax: 0.971550 (the same tree as best-first);
  - "width" (split the dD axis with the largest log-width): could not reach ≤ 1 within 4096. **Failed**;
  - "excess" (summed log-excess): 0.984016;
  - 2-step lookahead: 0.979639.
- Key variants in best-first (`solver/variants.py`): sumlog 1.000766, max+0.5·min 0.996307,
  max+0.1·min **0.971408**, max+0.02·min 0.971524. The submitted tree splits kUA, kAD, kDA, kAN
  and once on kUC. Its maximum depth is 21 (limit 32).
- Scaling: the gap to the true sup falls slowly with the leaf count. Near the corner a leaf needs a
  total log-width in dD of ≈1–2 % across four axes, so closing the gap toward 0.881 would take far
  more than 4096 leaves under the checker's linear-midpoint bisection.

## 6. Final
- `OMP_NUM_THREADS=4 python3 -I solver/solve_pc784.py submission 4096` (key max + 0.1·min) →
  `submission/partition.json` (83,737 bytes, 4096 leaves). Output in solve_output.txt.
- Official checker (check_run/, `python3 -I check.py <abs>/submission`, 0.35 s) → **L3, objective
  0.9714083429328632**, improves_record true. Full line in check_output.txt.
- Checker enclosures (hull over leaves): T_U ∈ [0.516915, 67.5467] s;
  w_A − w_B ∈ [−0.818182, 0.818182]; s ∈ [0.002357, 0.971408].

## 7. Original context numbers (commit `76bb103`)
- Approximate values at two admissible corners using rounded rate inputs: w_A − w_B = +0.818181818197 (kUA, kAN high; kUB, kBN low)
  and −0.818181818184 (the opposite). The route ranking **reverses** inside the box, so no uniform
  ranking holds; the checker's enclosure is tight to about 1e-10.
- T_U over the 1024 corners ∈ [0.5517, 65.89] s; on 20,000 random points ∈ [0.822, 53.34] s; at the
  log-midpoint of every interval 5.674 s (s = 0.1189 there). This is consistent with the "about 5 s"
  in task.md.

## 8. Sources
- arXiv:2608.11202v1 (Bao & Liang), read via https://arxiv.org/html/2608.11202v1. Eq. (7b) is
  ∂lnτ_kl/∂lnW_mn ≤ ϕ_mn(τ_nm − (τ_kn−τ_km)(τ_nk−τ_nl)/τ_kl) ≤ 1, which applies when increasing W_mn
  increases the MFPT. This is the record value 1.
- Stigler et al., Science 2011, https://doi.org/10.1126/science.1207598: **could not be opened**
  (science.org returned HTTP 403). The rate table was taken as transcribed in task.md.

## 9. Review follow-up (2026-12-18)

- In [#2729](https://github.com/OpenRSI-Foundation/physics-commons/issues/2729), Xinglang Zhang
  and Zhiqing Cui identified the UC split and the precision issue. Converting a rounded power
  to a fraction preserves only that approximation. The original trajectory records the initial claims.
- Regenerated the original partition byte for byte and reproduced `check_output.txt`. The updated
  `solve_output.txt` reports split counts. The rational corner check in `solver/observables_context.py`
  reproduces all six rounded extrema in the review. See `context_output.txt` and the README.
- Tested the reviewers' four-axis variant separately with the packaged checker. It gave L3 and
  0.9713935309868247 locally. The accepted partition and verdict are unchanged.
