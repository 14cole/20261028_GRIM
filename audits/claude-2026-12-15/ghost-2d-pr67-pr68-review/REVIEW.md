# Independent review of GHOST 2-D PR #67 and PR #68

Date: 2026-12-15. Reviewer's host: Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
Nothing in this review was executed on Windows or macOS; Windows evidence is CI-log inspection only.

## 1. Revisions

| item | revision |
|---|---|
| pinned main | `68bc5833e5429c53d90d07a29dedf04edb6857b5` |
| PR #67 `ghost-2d/coating-potential` | `7216648c3c1c0d9c05f2e9f7204178e31134010a` |
| PR #68 `ghost-2d/integer-node-queries` | `721a7b1c00a7c297febef69b23e26cccf76bb960` |
| combined | throwaway octopus merge of both onto main (clean, 9 files, +286/−7), never pushed |

Product code was not modified. "Variants" below other than `standard` and `absorbing` are in-memory patches of
`combined_regions.couplings` made inside my own scripts (`scripts/c67.py`):
`flip_both` (both faces, regardless of eligibility), `flip_core` (PEC face only), `flip_outer` (outer face only).
`flip_both` reproduces the PR's `absorbing` mode bit for bit whenever the PR's eligibility test passes.

## 2. Verdicts

| PR | verdict | summary |
|---|---|---|
| #67 | **Approve as an opt-in experiment.** No correction required before merge. Do not enable automatically yet. | Mathematically sound, default path bit-identical to main, every Codex figure reproduced. It removes a real, previously unreported defect of the standard formulation (fictitious resonances for lossy coatings). The eligibility threshold is not the physically relevant quantity (finding F2). |
| #68 | **Approve.** | All valid inputs unchanged (36,000 queries, identical digest); the silent mis-selection on main is closed. Three small notes (F5–F7), none blocking. |
| combined | **Compatible.** | 176 tests pass (default and with all three flags); 63-case regression coverage bit-identical to main by default. |

Merge order: independent; either order. Suggested #68 first (pure hardening), then #67.

## 3. Findings ranked by severity

| id | severity | new or pre-existing | finding |
|---|---|---|---|
| F1 | **High (accuracy), pre-existing on main** | pre-existing | The standard bounded-coating potential has true fictitious resonances for *lossy* coatings on a PEC core. At a resonance the dense P1 solution of a coated cylinder loses 1.5–2 digits and the condition estimate reaches 1e9. PR #67's sign removes them where it is active. |
| F2 | Medium | new (design of #67) | The eligibility rule `−2π Im k / Re k ≥ 1` does not track the defect. Resonances occur below the threshold (ε = 82.66 − 19.28i, ratio 0.72: not eligible, standard error 8.1e-4 vs 2.3e-5 off resonance) and the egg with μ = 2.5 real (ratio 0.52) fails the strict gate with a 20× larger error that `flip_both` would remove. The relevant quantity is attenuation across the core, `|Im k|·(core size)` ≈ 1.8–2.5, not attenuation per wavelength. |
| F3 | Low | new | At the threshold the result jumps by 3.6e-5 relative (P1, coated cylinder, dispersive table crossing the threshold at 1.005 GHz). The jump equals the P1 discretization error and vanishes under refinement (P3 references of the two formulations agree to 2e-8…1e-6), so it is not a physical discontinuity, but frequency sweeps will show a small step. |
| F4 | Low | new | Counterexample class for "conditioning improves, accuracy deteriorates": weak-loss or lossless coatings on smooth circular geometry. `flip_both` lowers the condition estimate 1.4–5× but raises the P1 error by up to 1.8× (e.g. 8.3e-6 → 1.5e-5). The PR never activates there (ineligible), so the shipped behaviour is unaffected; it matters only if eligibility is widened. |
| F5 | Low | #68 | `numpy.ma` masked arrays are accepted and the masked element is still used; `[[ ]]`-shaped empty input is accepted (harmless). |
| F6 | Low | #68 | A custom `__index__` that raises something other than TypeError/ValueError/OverflowError propagates that exception instead of IndexError. Arguably correct; noting for completeness. |
| F7 | Info | #68 | Python-list input of 40 IDs is slower (4.9–5.1 → 10.8–11.8 µs). Production callers pass integer arrays, for which timing is unchanged (3.5–3.8 µs; 20,000 IDs 87–89 → 86.5 µs). Full egg solve: 29.4–30.8 s main vs 30.3–32.1 s #68 (within noise; bit-identical output). |
| F8 | Info | #67 | The documentation's explanation (cancellation of the planar jump terms) is incomplete. The mechanism that matters is uniqueness of the complementary problem (section 4). |
| F9 | Info | pre-existing | Four-slab benchmark: 1.678e-10 (VV) / 1.91e-11 (HH) peak-relative vs dense LU, identical on main, #67, #68, combined and combined with the experiment enabled. Neither PR touches it. |
| F10 | Info | pre-existing | Counter-clockwise or mixed interface orientations of the coated cylinder are rejected by the geometry orientation check in every variant including standard on main, so "reversed definitions" cannot reach the new code. |

No regression was found in either PR. No threshold was relaxed in any of my checks.

## 4. Mathematical assessment (PR #67)

Conventions: time e^{+iωt}, G = i H0^(2)(kr)/4, passive Im k ≤ 0. Inside a bounded region GHOST represents
u = (S + γD)φ with γ = s/(ik), s = ±1 by side. PR #67 negates s for the coating region on both of its faces.

**Boundary conditions.** Both signs represent the same Helmholtz solutions in the coating; the transmission and PEC conditions
are enforced identically. The change is a different parametrisation of the same boundary-value problem, so at convergence
both give the same field. Verified: P3 references computed in the two formulations agree to 2e-8…1e-6 on smooth
shapes and 1.1e-7…6e-7 on the egg at P2 (1e-4…5e-4 on squares, where both are corner-limited).

**Uniqueness and fictitious resonances.** The indirect representation is injective iff the *complementary* problem
(the PEC core's interior filled with the coating medium, with Robin condition ∂u/∂n = λu fixed by γ) has only the
trivial solution. Green's identity gives −Im(k²)∫|u|² = Im(λ)∫_∂|u|². For passive media the left side is ≥ 0. With the
sign PR #67 selects, Im λ makes the right side ≤ 0, so u ≡ 0 for every passive k. With the standard sign both
sides have the same sign: unique when lossless (the classical Burton–Miller/Brakhage–Werner case) but **not** when
lossy; resonances then exist at complex-compatible (k, size) pairs.

**Modal confirmation (`scripts/theory67.py`, `raw/theory.json`).** For a circular core of radius a and density e^{inθ},
the core-face operator is proportional to A_n = J_n(ka) − iσ J_n'(ka).
- Standard sign (σ = −1): 211 exact zeros with passive k found for n ≤ 30, 0 < Re(ka) < 40, e.g. ka = 9.342 − 1.819i,
  12.499 − 1.961i, 15.650 − 2.072i, 18.799 − 2.163i (n = 0). Locus: Im(ka) ≈ −1.8…−2.5. The per-wavelength
  attenuation of these zeros ranges 0.69–1.22, straddling the PR threshold of 1.
- PR sign (σ = +1): no zeros; normalised strength 0.9–1.
- Outer face (B_n = H_n − iσH_n'): no zeros for either sign, but the standard sign is algebraically weak
  (0.004–0.04) and the PR sign strong (0.95–0.99). This explains the *broadband* 100–1000× conditioning gain;
  the core-face zeros explain the *narrowband* failures.

**Numerical confirmation of the resonances** (dense P1, 1024-gon coated cylinder a = 0.098 m, b = 0.14 m, analytic series reference):

| coating ε (μ = 1) | ratio | eligible | f/GHz | standard cond | standard error | PR-sign cond | PR-sign error |
|---|---|---|---|---|---|---|---|
| 19.903 − 8.0556i | 1.22 | yes | 1.000 | 9.2e8 | 8.5e-4 | 4.0e3 | 1.8e-5 |
| 26.943 − 9.7586i | 1.10 | yes | 1.000 | 1.6e9 | 2.4e-3 | 4.9e3 | 2.6e-5 |
| 82.662 − 19.278i | 0.72 | **no** | 1.000 | 1.9e9 | 8.1e-4 | (flip_core) 9.3e4 | (flip_core) 2.3e-5 |

Off resonance (±2 %) the standard error returns to 1.8e-5…2.6e-5; within ±1 % its condition estimate stays at 1e5–1e6.
`flip_outer` alone is resonant like standard; `flip_core` alone removes the resonance. Raw: `raw/r`, `raw/r2`, `raw/anaR*.json`.

**Near-null spaces.** None observed for the PR sign: condition estimates 1.8e3–2.7e4 across every eligible case
(P1–P3, 0.3–3 GHz, thin to thick, eccentric, star, square, egg).

**What is not proven.** Uniqueness of the outer-face parametrisation for non-circular shapes is argued only by the
circular modal result plus numerical evidence; I have no resonance construction or proof for non-circular cores.

## 5. Reproduction of Codex's figures (egg, 1 GHz, P1, 5,801 unknowns, ε = 9 − 1.5i, μ = 2.5 − 1.2i)

| quantity | Codex std → exp | mine std → exp |
|---|---|---|
| condition (first / second polarisation solve) | 2,474,852 → 3,224; 1,356,992 → 1,815 | 2,474,852 → 3,224; 1.36e6 → 1.81e3 |
| strict gate | fail → pass | fail (`ValueError: Quality gate failed: condition_est_max=2.47485e+06 exceeds limit 1e+06`) → pass |
| VV compressed vs dense | 4.98e-10 → 5.00e-13 | 4.984e-10 → 5.003e-13 |
| HH compressed vs dense | 1.38e-9 → 9.07e-13 | 1.380e-9 → 9.074e-13 |
| worst equilibrated all-row error | 1.176e-12 → 4.365e-13 | 1.1756e-12 → 4.3653e-13 |
| worst physical all-row error | 2.029e-13 → 2.444e-13 | 2.0293e-13 → 2.4444e-13 |
| vs refined P2 (max of VV, HH) | 4.8e-6 / 5.6e-6 → 1.2e-7 / 1.0e-7 | 5.6e-6 → 1.2e-7 |
| tests | 174 / 174 / 171 / 176 | 169 main, 174 #67 (default and experiment), 171 #68, 176 combined (default, experiment, all three flags); 0 skipped |

Not reproduced: the "columns above 1e-12: 9/144 → 0/144" count (my audit records per-batch maxima, which agree, not per-column counts).

## 6. Accuracy comparisons (PR #67)

P1 error against a same-polygon P3 reference (P2 for the egg), 1 GHz unless noted (`raw/anaC.json`, `raw/anaE.json`):

| case | eligible | standard | PR sign (flip_both) | flip_core | cond std → flip |
|---|---|---|---|---|---|
| cylinder, strong | yes | 1.1e-4 | 2.8e-6 | ≈ std | large gain |
| eccentric core, strong | yes | 8.4e-5 | 3.0e-6 | ≈ std | |
| near-touching eccentric, strong | yes | 5.2e-5 | 2.2e-6 | ≈ std | |
| star, strong | yes | 1.9e-4 | 6.8e-6 | ≈ std | |
| square, strong | yes | 1.5e-3 | 9.7e-5 | ≈ std | |
| eccentric 3 GHz, strong | yes | 8.1e-5 | 6.5e-7 | | |
| star 3 GHz / square 3 GHz, strong | yes | 2.6e-4 / 2.3e-3 | 2.0e-6 / 5.5e-5 | | |
| egg, ε 9−1.5i μ 2.5−1.2i | yes | 5.6e-6 | 1.2e-7 | 5.5e-6 | 2.5e6 → 3.2e3 |
| egg, ε 9−1.5i μ 2.5 | **no** | 5.5e-6 (gate fails, 6.6e6) | 2.5e-7 | | 6.6e6 → 5.7e3 |
| egg, ε 9−0.3i | no | 6.8e-6 (gate fails) | 1.5e-6 | | 1.4e6 → 2.7e4 |
| egg, lossless | no | 2.2e-4 (gate fails) | 2.3e-4 | | 3.4e6 → 3.0e5 |
| cylinder lossless / weak | no | 2.6e-5 / 3.3e-5 | **3.6e-5 / 4.4e-5** | ≈ std | 1.4–5× lower |
| eccentric lossless / weak | no | 8.3e-6 / 8.3e-6 | **1.5e-5 / 1.2e-5** | ≈ std | |
| star lossless | no | 3.5e-5 | 1.7e-5 | | |
| square lossless | no | 1.3e-3 | 3.1e-4 | | |
| thin square lossless / weak | no | 7.4e-4 / 7.4e-4 | 4.5e-5 / 4.9e-5 | | |

In every ineligible row the shipped `absorbing` mode is bit-identical to `standard` (the flip_both column there is my patch, not the PR).

Other physical checks:
- Analytic coated-cylinder series, 15 materials × 0.3/1/3 GHz × thin/thick (`raw/anaA.json`): errors are polygon-limited and equal across variants (≈1e-3 at 256 sides, 2e-5…7e-5 at 1024); condition lower by 1.3–65× when active.
- Bistatic P2, 8 incidences × 72 angles (cylinder, eccentric, star): scattered/extinction power = 1.000000 for lossless (deviation ≤ 1.2e-5), < 1 for lossy (0.44–0.89) and equal across variants to 6 digits; reciprocity error 1e-8…5e-6, 2–40× smaller with the PR sign.
- Dispersive table crossing the threshold (`raw/sw`): per-frequency activation is exactly `ratio ≥ 1`; `absorbing_coating_used` is True if any frequency used it; step at the switch 3.6e-5 vs P1 error 2.2e-5 (flip) / 3.4e-5 (standard) (F3).
- Plain single-interface dielectrics do not use these couplings (0 entries touched).

## 7. Solver integration (PR #67)

| check | result |
|---|---|
| default mode vs main | bit-identical fields on 63/63 coverage cases (#67 and combined); flag unset = `standard` |
| experiment on, ineligible geometry | bit-identical to main on 62/62 (all but the egg), incl. PEC-backed coating wedge (`type4`), nested dielectrics, sheets, IBC, multiple bodies; with projection check + direct flux: 62/62 identical to main with the same two flags |
| coverage cases that activate | only `egg_coat` (5.6e-6 change = the standard P1 error) |
| metadata | `absorbing_coating_used` absent in standard mode, True/False in absorbing mode; True if any frequency used it |
| dense / compressed / automatic | all pass strict gate; compressed vs dense 9.1e-13 (4.0e-13 with adaptive weighting / contact ordering / both) |
| projection validation, direct flux, all together, 4 threads, P2, P3, bistatic | pass; P2 compressed vs dense 3.2e-12; bistatic 1.6e-13; P3 (17,403 unknowns) gate passes, cond 1.6e4 |
| option freezing | value read once per scope: changing or corrupting the variable mid-scope has no effect; invalid value → `ValueError: GHOST_2D_COATING_POTENTIAL must be standard or absorbing.` |
| checkpoint identity | standard ≠ absorbing (case/space-insensitive); 3-D identity unaffected by the mode. Identities differ between main and #67 for every kind (source-dependent), so this is not specific to the new key |
| cancellation | preset abort raises `InterruptedError: Solve canceled by user.` in both modes |
| thresholds | none changed in the diff |

## 8. Efficiency (egg, compressed, fresh processes, alternating, 3 repeats, quiet machine)

| threads | mode | wall s | assembly s | factorization s | solve s | condition est. s | peak MiB | retained MiB | max rank / inverse | coefficients |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | standard | 29.5–30.5 | 23.8–24.3 | 2.1–2.2 | 1.06–1.16 | 1.7–1.8 | 443–444 | 100.0 + 98.1 | 42 / 72 | 11,440,765 |
| 1 | absorbing | 27.8–29.4 | 23.1–24.5 | 2.1–2.3 | 0.73–0.78 | 1.1–1.2 | 442–444 | 99.0 + 97.4 | 42 / 73 | 11,319,077 |
| 4 | standard | 27.6–28.4 | 20.9–21.9 | 2.5–2.8 | 0.9–1.1 | 1.7–2.0 | 525–551 | same | same | same |
| 4 | absorbing | 25.1–26.9 | 19.5–21.5 | 2.5–2.7 | 0.67–0.70 | 0.85–1.1 | 526–557 | same | same | same |

About 5 % faster overall (fewer refinement/condition iterations), 1 % less storage, same ranks and peak memory.
The benefit is accuracy and gate behaviour, not speed. Memory forecast vs measured was not compared.

## 9. PR #68 detail (`scripts/u68.py`, `raw/u`, `raw/u2`)

1,500 random meshes (820 fixed-width, 680 variable layouts), 24 valid input forms (signed/unsigned 8–64 bit, big-endian,
read-only, non-contiguous, reversed, Fortran slices, lists, tuples, ranges, object arrays, `__index__` objects,
NumPy scalars, top node, empty): 36,000 queries correct on main, #68 and combined with an identical digest.
About 55 invalid kinds per mesh (fractions, integer-valued floats, bools, mixed sequences, NaN/inf, complex, strings,
`Fraction`/`Decimal`, 2-D, negative, out-of-range, int64/uint64 overflow, narrow-integer top values):
main silently returns a mask for about 25 kinds (593 instances in the sample); #68 raises IndexError for all except
masked arrays and empty 2-D (F5) and the foreign-exception case (F6). Narrow integer overflow in `ids + 1` cannot occur
(widened to int64 first). Production callers (`compressed/fast_far.py`, `twod/operators.py`) pass integer arrays; full
coverage is bit-identical.

## 10. Windows CI (log inspection only; not executed by me)

| run | revision | tests per job | skipped | notes |
|---|---|---|---|---|
| 49568694078 | main 68bc583 | 169 OK ×2 | 0 | |
| 49569613897 | PR #67 (merge of 7216648) | 174 OK ×2 | 0 | five coating tests listed |
| 49570117011 | PR #68 (merge of 721a7b1) | 171 OK ×2 | 0 | two new tests listed |

All six jobs print `native_flux_used: true` (VV 6.387e-12, HH 4.660e-12). Excerpts in `ci/`.

## 11. Recommendations

Required before merge: none for either PR.

Recommended follow-ups (not blockers):
1. Record F1 as a known defect of the standard formulation and add a resonance regression (the three rows of section 4).
2. Replace or supplement the per-wavelength threshold. Candidate A: flip the **core face only** whenever Im k < 0; in my runs
   it removes every resonance and is never notably less accurate than standard. Candidate B: flip both faces when
   `|Im k|·(core extent)` exceeds a modest value (resonances start near 1.8). Both need the validation in section 6 repeated by Codex.
3. Keep `standard` as default and `absorbing` experimental until (2) is settled; automatic selection is justified
   afterwards for eligible closed PEC coatings — the evidence here (20–50× lower error, strict gate passing, no accuracy loss when eligible) supports it.
4. Correct the NUMERICAL_METHODS.md explanation to the complementary-uniqueness mechanism (F8).
5. #68: optionally reject `numpy.ma.MaskedArray`; optionally fast-path lists via `np.asarray` when all items are exact ints.
6. Further ideas: the outer-face sign also helps corners for lossless coatings (square 1.3e-3 → 3.1e-4), suggesting a
   corner-aware or thickness-aware choice; the same complement analysis should be applied to IBC-backed coatings and nested dielectric shells, which this PR does not touch.

## 12. Coverage gaps and weaknesses of this review

- No Windows or macOS execution. No GPU.
- Analytic reference only for concentric cylinders; asymmetric shapes rely on self-convergence (P3/P2) in two formulations.
- Resonances demonstrated only for circular cores; no proof for the outer face on general shapes.
- Largest case 17,403 unknowns (egg P3); no electrically large coating.
- Multiple coated bodies, IBC-backed coatings and open coatings were checked only for "unchanged" (ineligible), not for whether the idea could help them.
- Per-column backward-error counts and memory-forecast accuracy not checked.
- Timings on a shared 4-core container; 4-thread scaling is poor for both modes and not diagnostic.
- Two dense P2/P3 egg runs were lost once to an out-of-memory kill and rerun alone.

## 13. Reproduce

```
# worktrees: main, p67, p68, comb (octopus merge) under SCRATCH/t ; scripts in scripts/
python scripts/theory67.py theory.json
python scripts/gen67a.py                       # writes the run lists (la/lr/lr2/lc/le/ld/li)
bash scripts/trun.sh la.txt 3 out/a c67.py ; python scripts/anaA.py out/a anaA.json
bash scripts/trun.sh lr.txt 3 out/r c67.py ; bash scripts/trun.sh lr2.txt 3 out/r2 c67.py
bash scripts/trun.sh lc.txt 3 out/c c67.py ; python scripts/anaC.py out/c anaC.json
bash scripts/trun.sh le.txt 1 out/e c67.py ; python scripts/anaC.py out/e anaE.json 2     # 6-8 GiB each, run alone
bash scripts/trun.sh li.txt 1 out/i c67.py ; python scripts/anaI.py out/i out/e anaI.json
bash scripts/trun.sh lsw.txt 1 out/sw c67.py
bash scripts/trun.sh lcov.txt 2 out/cov ; python scripts/cov67.py out/cov covsum.json
bash scripts/trun.sh laud16.txt 1 out/aud aud63.py
python scripts/u68.py <tree>/tools/GHOST u68.json ; python scripts/k67.py <tree>/tools/GHOST k67.json
bash scripts/utall16.sh ; bash scripts/chainT.sh
```
Paths inside the committed lists are written as SCRATCH/… and REPO/…; substitute your own.
