# Independent review of GHOST 2-D draft PRs #74 – #76

Date: 2026-12-16. Host: Linux x86-64, 4 cores (AVX, AVX2, FMA), about 15 GiB, Python 3.13, NumPy 2.4.6,
SciPy 1.17.1, gcc 13.3, Zig 0.13.0 (PyPI `ziglang`). **Nothing was executed on Windows or macOS by me**; Windows
evidence is CI-log inspection, a byte-for-byte rebuild of the Windows far DLL on Linux, and disassembly of a
Windows scalar DLL built on Linux with the PR's own flags.

## 1. Revisions

| item | revision |
|---|---|
| main | `9031e3af37857db4cd78c330b57722d0f03885a4` |
| #74 coating core floor | `ec7755e8d591a6e2b213f35281096e5b3d3e2c72` (1 commit) |
| #75 scalar far kernel on Windows CI | `a289698a303408a75d404ee1076690c05ce48108` (2 commits) |
| #76 Linux source provenance | `aeb4f4d3108c4633cf81f8da30ee657643234958` (1 commit) |
| combined | throwaway octopus merge of the three onto main (clean), never pushed |

No product file was modified. `flip_core` (core-face sign without any screen) and `flip_both` (both coating faces)
are in-memory patches inside my scripts. All three PRs are still open drafts and unmerged at the time of writing.

## 2. Verdicts

| PR | verdict | reason |
|---|---|---|
| #74 | **Approve as an opt-in experiment** | The floor is mathematically well placed (section 4), implemented correctly, invariant to units and scale, and removes every weak-loss case I had flagged. Limits: one shared sign for all cores (F1), the egg class (F2). |
| #75 | **Approve** | The scalar library is really built, really loaded and really called (288 of 288 kernel calls); nine injected faults all fail the check; scalar equals vector bit for bit. |
| #76 | **Approve** | The new pointer is the first revision at which all four Linux sources and all four binaries match the manifest. No binary changed. |
| combined | **Compatible** | Clean merge, 189 tests in three flag configurations, 63/63 regression cases bit-identical to main by default. |

Required corrections before merge: **none**. Recommended order: #76, #75, #74 (independent; documentation and CI first).

## 3. Findings ranked by severity

| id | severity | PR | finding |
|---|---|---|---|
| F1 | Medium (documented design limit) | #74 | **One small core switches the fix off for every core in the same coating.** Two PEC cores in one coating, the large one exactly on its n = 0 resonance: with a second core of criterion value 0.22 or 0.56 the mode stays standard (condition 1.5e8, gate fails, field error 1.8e-3, identical to standard bit for bit); with a second core at 1.04, or none, it activates (condition 2.4e4, error 5.8e-6). The resonance belongs to the large core alone, so a per-loop sign would cure it. |
| F2 | Medium (pre-existing, unchanged) | #74 | **The egg class is still conditioned near 1e6 with `core`.** Real-permeability egg: 9.98e5 at P1 (gate passes by 0.2 %), 3.4e6 at P2, 5.4e6 at P3 (gate fails). The remaining compressed-versus-dense difference (1.05e-9, or 2.2e-10 with weighting) is conditioning amplification, not a defect of the compression or of the reference (section 6). Only the two-face sign removes it (5.7e3; 2.8e-12, 3e-13 with weighting). |
| F3 | Low | #74 | The floor is not what separates "helps" from "hurts" at moderate loss. In 48 shape/loss cases the core-face sign changes the P1 error by a factor 0.85–1.18 just below the floor and 0.17–1.17 above it. The ×1.5–2.4 penalties I reported earlier occur only at criterion values 0.015–0.46, all now excluded. The floor is therefore safe but conservative; it is justified by the resonance argument, not by the error data. |
| F4 | Low | #74 | The criterion uses the mesh polygon's perimeter, so activation is mesh dependent within about (π/n)²/6 of the threshold (2.5e-5 for 256 sides). The field jump when it switches is 1.2e-6 at P1 and 2e-7 at P2, below the discretisation error (8e-6, 8e-7), so this is harmless but can make a convergence study change formulation mid-way. Report `core_coating_used` per frequency (already done) and mention it in the documentation. |
| F5 | Info | #74 | Codex's "8.70e-5 → 6.52e-5" weak-loss case is not specified, so I could not reproduce that number. My own equivalents: every weak-loss case from the previous audit (criterion 0.015–0.46) is now bit-identical to standard (for example 1.1e-5 → 4.7e-6 on the near-touching core). |
| F6 | Info | #75 | The check proves *where* the loaded library came from, not *what* it is: if the shipped AVX library is copied over the scalar build inside the stage, the check still passes (my injected case). It cannot happen by accident because the shipped file is excluded from the stage and the compile step must succeed, but a one-line assertion that the staged hash differs from the manifest hash would close it. |
| F7 | Info | #75 | "Scalar" means the far-panel quadrature. The scalar builds contain no 256-bit instruction (0, against 2,540 in the shipped `.so` and 754 in the shipped DLL) but still contain the FMA scatter routine behind its run-time check (8 and 4 FMA instructions, same as shipped). A CPU without AVX has still not run any of this. |
| F8 | Info | #75 | `pip install ziglang==0.13.0` is pinned by version, not by hash. |
| F9 | Info | #76 | I could not byte-reproduce the Linux libraries: the manifest names Debian gcc 14.2.0-19 and I have Ubuntu gcc 13.3. I obtained a Debian trixie build image, but running its compiler was not permitted in my environment, so this remains open. Functionally my gcc 13.3 and clang builds equal the shipped far kernel on 33,000 calls. |
| F10 | Info | #76 | Only `ghost_far.dll` has a reproduction recipe in the Windows manifest; the other three Windows entries (and the three other Linux entries) carry no compiler record and were checked by hash, size, source hash and exports only. |
| F11 | Info | mine | Two slips in my own scripts during this review, both caught and rerun: an audit pass reused one polarisation's matrix for the other, and one two-core test geometry overlapped. A machine restart killed my background runs once; everything was resumed from its list. |

## 4. PR #74 — mathematical analysis of the criterion

Notation: time factor e^{+iωt}, coating wavenumber k with Im k < 0, PEC core D with outward normal n and perimeter L.
The standard coating potential fails exactly when the interior problem

    (Δ + k²) u = 0 in D,   ∂u/∂n = i k u on ∂D

has a non-zero solution. The PR's criterion is t = −Im(k)·L/(2π) ≥ 1.

**(a) Circle: the floor is the exact infimum of the resonance set.** For radius a the resonances are the zeros of
J_n(z) + i J_n′(z), z = ka. I located all 601 zeros with 0 < Re z < 70, −6.5 < Im z < 0, n ≤ 60 (SciPy, Newton) and
followed the lowest three families to n = 3000 with 30-digit arithmetic:

| order n | 0 | 1 | 5 | 10 | 60 | 100 | 500 | 1000 | 3000 |
|---|---|---|---|---|---|---|---|---|---|
| smallest −Im(ka) | 1.2796 | 1.4912 | 1.4128 | 1.2654 | 1.0807 | 1.0574 | 1.0196 | 1.0124 | 1.0059 |

No zero has −Im(ka) < 1, and the values decrease monotonically to 1 from above. The limit is exact: for grazing
(whispering-gallery) modes the Airy form of the Bessel functions gives z = n − a_s (n/2)^{1/3} − i + o(1), a_s the
zeros of Ai. So for a circular core the PR's floor excludes **no** resonance and is the tightest loss-only
criterion that does so. The three production test resonances sit at 1.819, 1.901 and 2.163.

**(b) General smooth cores: why the same number appears.** For grazing modes the Robin condition is a small
perturbation of the Dirichlet problem: u = (1/ik) ∂u/∂n on the wall is the Dirichlet condition on a wall moved
outward by the complex distance δ = i/k. Hadamard's formula for the Dirichlet eigenvalue under that displacement
and Rellich's identity ∮ (x·n)(∂u/∂n)² ds = 2k² ∫ u² give, to first order,

    −Im k = 1 / ⟨h⟩,   ⟨h⟩ = ∮ h (∂u/∂n)² ds / ∮ (∂u/∂n)² ds,   h = x·n (support function).

For the circle h = a, hence −Im(k) a → 1, which is the result in (a). Two consequences:
- −Im(k)·R_out ≥ 1 for every grazing resonance of a convex core, R_out the circumradius. Since L/(2π) ≤ R_out, the
  PR's test is the *stricter* of the two, so it could in principle exclude a real resonance of a core whose boundary
  flux concentrates at its far points.
- With the standard whispering-gallery weight (∂u/∂n)² ∝ κ^{2/3}, an ellipse gives −Im(k)·L/(2π) → 4E(m)K(m)/π² ≥ 1
  (1.058, 1.284, 1.522 for aspect 2, 5, 10; equality only for the circle). Under that weight the perimeter is the
  right length for ellipses. *This weight is an assumption I did not confirm numerically at high order.*

**(c) Independent numerical search on non-circular cores** (`scripts/theory74.py`; no GHOST code). I discretised
(½ + K′ − ikS)φ = 0 by a Nyström method with logarithmic splitting, using the H0^(2) kernel (the H0^(1) kernel has
spurious roots at the zeros of H_n^(1)), scaled every curve to perimeter 2π so that the criterion reads −Im k ≥ 1,
and searched 0.3 ≤ Re k ≤ 12, −4 ≤ Im k < 0. Validation on the circle: every root found equals a Bessel root to
1.8e-14. Besides Newton searches from every local minimum and from a regular lattice of starts in the strip below
the floor, I scanned the smallest singular value over the whole strip −Im k ≤ 1.

| core shape (perimeter 2π) | 2A/L | roots found | smallest −Im k (floor = 1) | roots below the floor | strip minimum of σ_min (0.07 from a true root) |
|---|---|---|---|---|---|
| circle | 1.000 | 15 | 1.2796 (exact 1.27960) | 0 | 0.077 (0.004–0.016) |
| ellipse 2:1 | 0.841 | 23 | 1.2780 | 0 | 0.067 (0.003–0.010) |
| ellipse 5:1 | 0.447 | 6 | 2.1009 | 0 | 0.046 (0.002–0.003) |
| kite (concave) | 0.681 | 16 | 2.1336 | 0 | 0.055 (0.001–0.003) |
| egg (asymmetric) | 0.916 | 23 | 1.3169 | 0 | 0.060 (0.002–0.010) |
| three-lobed star (concave) | 0.794 | 19 | 1.5504 | 0 | 0.064 (0.003–0.009) |
| peanut (concave waist) | 0.783 | 18 | 1.3929 | 0 | 0.081 (0.004–0.010) |
| rounded rectangle 2:1 (|x/2|⁴+|y|⁴=1) | 0.821 | 20 | 1.3288 | 0 | 0.077 (0.004–0.010) |

(96 quadrature points, 144 for the rounded rectangle. A 10:1 ellipse and a five-lobed star were started but not finished.)

No resonance below the floor was found for any shape; the strip minimum of the smallest singular value is 15–50
times larger than its value 0.07 away from a true root, so a missed root inside the strip is unlikely in this window.

**(d) Cross-validation in GHOST.** The lowest root of the 2:1 ellipse, k = 8.53496888713 − 1.27803410725i for
perimeter 2π, was mapped to a 0.10 × 0.05 m core at 1 GHz (ε = 27.273953985 − 8.355401700i, criterion value 1.278)
inside an off-centre, rotated coating. Without any tuning:

| polygon | frequency (GHz) | standard condition | standard field error | `core` condition | `core` error |
|---|---|---|---|---|---|
| 1024 sides | 0.990 | 1.9e5 | 3.9e-7 | 6.5e4 | 3.8e-7 |
| 1024 sides | 0.998 | 7.6e5 | 5.2e-7 | 6.5e4 | 3.8e-7 |
| 1024 sides | **1.000** | **8.7e8** (gate fails) | **6.3e-4** | 6.5e4 | 3.8e-7 |
| 1024 sides | 1.002 | 7.6e5 | 5.5e-7 | 6.5e4 | 3.8e-7 |
| 1024 sides | 1.010 | 1.9e5 | 4.0e-7 | 6.5e4 | 3.8e-7 |

(errors against the two-face solution on the same polygon; 512 sides gives 1.1e8 and 1.3e-3 at 1.000 GHz). The
resonance is where my independent calculation puts it, GHOST's `core` mode is active there and removes it.

**(e) Is the perimeter the right length?** For the grazing limit of an ellipse the candidate lengths give:

| aspect | L/(2π) (PR) | √(A/π) | 2A/L | minor semi-axis |
|---|---|---|---|---|
| 1 | 1.000 | 1.000 | 1.000 | 1.000 |
| 2 | 1.058 | 0.971 | 0.890 | 0.686 |
| 5 | 1.284 | 0.859 | 0.574 | 0.384 |
| 10 | 1.522 | 0.744 | 0.364 | 0.235 |

A value below 1 means a criterion built on that length would switch the fix **off** at a real resonance. Area radius,
hydraulic radius and minimum width all fail for elongated cores; the perimeter does not. Among simple measures the
perimeter is the correct choice, and it is exact for the circle. (The circumradius would be the rigorous lower bound
but activates much earlier for elongated cores, where no benefit was seen.)

**(f) What the criterion is not.** It is a necessary-loss screen for the *core* resonance only. It says nothing
about the outer face (F2), it is not a predictor of accuracy (F3), and it is applied to all loops jointly (F1).

## 5. PR #74 — numerical accuracy and physical convergence

All runs dense unless stated, 1 GHz, same-polygon references at P3 in two formulations (their agreement is listed).

**Implementation checks.**

| check | result |
|---|---|
| activation = (t ≥ 1) in 48 shape/loss cases, and field equals standard below / unscreened core-face sign above, bit for bit | 48/48 |
| 51 cases of the previous audit re-run: weak-loss cases (t = 0.015–0.78) now bit-identical to the old standard; resonances and strong loss bit-identical to the old `core` | 51/51 |
| scale: geometry ×1000 with frequency ÷1000, and ×0.001 with ×1000, at t = 0.999 and 1.001 | same activation, fields equal to 2e-14 – 1e-13 after normalisation |
| units: same body entered in inches | same activation, fields equal to 3e-14 – 5e-14 |
| threshold: t = 0.9999 inactive, 1.0001 active (frequency sweep on two shapes, P1 and P2) | 24/24 |
| resonance unit test at 192 / 256 / 384 sides | errors ≤ 7.6e-4 / 4.2e-4 / 1.8e-4 against the limit 1e-3: margin now 2.4×, error ∝ 1/n² (faceting) |

**Continuity across the threshold** (eccentric circle and 5:1 ellipse; "jump" is the difference between the two
formulations at the switching frequency):

| shape | jump P1 | P1 discretisation error (standard / core-face) | jump P2 | conditions P1 (standard / core-face) |
|---|---|---|---|---|
| eccentric circle | 1.3e-6 | 8.2e-6 / 7.9e-6 | 2.0e-7 | 5.2e3 / 3.0e3 |
| 5:1 ellipse | 1.2e-6 | 1.06e-5 / 1.17e-5 | 2.2e-7 | 5.8e3 / 5.6e3 |

**Shape sweep** (256 points per curve; P1 worst-angle error against the P3 two-face reference; ratio = core-face / standard):

| core / coating | t = 0.30 | 0.70 | 0.95 | 1.05 | 1.50 | 3.00 | two-face / standard at t ≥ 0.7 |
|---|---|---|---|---|---|---|---|
| eccentric circle | 1.18 | 0.93 | 0.96 | 0.96 | **0.17** | 0.97 | 0.05 – 0.68 |
| 5:1 ellipse | 1.08 | 1.11 | 1.11 | 1.10 | 1.05 | 1.01 | 0.22 – 0.47 |
| 10:1 ellipse | 1.17 | 1.02 | 1.02 | 1.02 | 1.02 | 1.01 | 0.23 – 1.00 |
| kite (concave) | 0.96 | 1.01 | 1.02 | 1.02 | 0.97 | 1.02 | 0.22 – 0.54 |
| thin coating, circle | 0.95 | 0.90 | 0.85 | 0.83 | 0.68 | 1.17 | 0.35 – 0.50 |
| thin coating, ellipse | 0.98 | 0.98 | 0.98 | 0.98 | 0.98 | **0.32** | 0.21 – 1.01 |
| rectangle (corners) | 0.98 | 0.98 | 0.99 | 0.99 | 0.99 | 1.00 | 0.17 – 0.34 |
| star (concave) | 1.02 | 0.99 | 0.99 | 0.99 | 1.00 | 0.93 | 0.23 – 0.44 |

Absolute P1 errors are 1e-6 – 1.4e-4 (rectangle largest, corner limited). The two bold entries are near-resonances
of the standard form (conditions 1.1e5 and 3.6e4) that `core` removes; elsewhere `core` is neutral to within 18 %.
Worst eligible case: thin circular coating at t = 3 (6.3e-6 → 7.4e-6). The P3 references of the two formulations
agree to 1.3e-8 – 1.7e-7 on smooth shapes, 4e-7 – 9e-7 on the star and 0.8e-5 – 1.6e-5 on the rectangle, which
bounds what these tables can resolve. Conditioning with `core` is never higher than standard (0.03 – 0.99×).

**The two-face sign** (outside this PR; Codex's diagnostic table): my sweep agrees in direction and adds scope.
For t ≥ 0.7 it is 2–5 times more accurate than either alternative at P1 on every shape, with conditions 6e2 – 2e3
(standard 3e3 – 1e5). At t = 0.30 it is mixed (0.26 – 0.93× on five shapes, but eccentric circle ×1.6, 10:1 ellipse ×2.3, thin ellipse ×1.1
relative to standard), and at t = 0.015–0.15 (previous audit) ×2–3 worse. So it also needs a loss floor; the same
perimeter measure with a threshold near 0.7–1 would be consistent with these data. Limitations of both Codex's
table and mine: fixed faceting, the P3 reference is itself one of the formulations being compared (I list the
agreement of two references), and only the circle has an analytic reference.

**Order convergence.** On the three analytic resonances `core` gives 2–6e-5 (P1), 3–6e-7 (P2) and agrees with the
two-face P3 solution to 4–5e-8; standard stalls at 1.5–4.6e-6 and fails the gate at every order (unchanged from
the previous audit; re-run on this tree, bit-identical). In the shape sweep P2 errors are 5e-7 – 1.6e-6 for standard
and `core` alike and 2.5e-7 – 5.7e-7 for the two-face sign.

## 6. PR #74 — the remaining asymmetric-egg discrepancy

Egg, 5,636 unknowns, 1 GHz, ε = 9 − 1.5i, μ = 2.5; criterion value 5.80 (core perimeter 4.415 m), so `core` is
active. Every compressed solution was checked on every row of the dense matrix, and the dense solution itself was
then improved by two steps of iterative refinement with the residual formed in 80-bit arithmetic
(`scripts/aud74.py`). Codex's figures reproduce to all printed digits.

| formulation, compression | condition | equilibrated error | columns > 1e-12 | solution error (compressed) | field VV / HH vs refined dense | dense LU's own field error |
|---|---|---|---|---|---|---|
| standard | 6.56e6 | 5.2e-13 | 0/144 | 2.5e-10 | 4.7e-10 / 3.8e-10 | 2.3e-12 |
| standard, weighted | 6.56e6 | 4.9e-14 | 0/144 | 2.1e-10 | 1.8e-10 / 5.0e-11 | 2.3e-12 |
| `core` | 9.98e5 | 1.48e-12 | 67/144 | 3.6e-10 | 1.05e-9 / 4.0e-10 | 3.0e-12 |
| `core`, weighted | 9.98e5 | 1.7e-13 | 0/144 | 7.6e-11 | 2.2e-10 / 6.4e-11 | 3.0e-12 |
| two-face (patch) | 5.67e3 | 3.5e-13 | 0/144 | 9.5e-12 | 2.8e-12 / 1.0e-12 | 8e-16 |
| two-face, weighted | 5.67e3 | 3.9e-14 | 0/144 | 1.4e-12 | 3.2e-13 / 1.6e-13 | 8e-16 |
| `core`, weak egg (ε = 9 − 0.3i, t = 1.16) | 1.20e6 | 9.0e-13 | 0/144 | 3.1e-10 | 5.5e-10 / 5.6e-10 | 7.6e-13 |

Separation of the error sources for the `core` row:

| source | size | evidence |
|---|---|---|
| physical discretisation (P1 vs P2 reference) | 5e-6 | previous audit, unchanged |
| floating-point rounding of the dense reference | 3e-12 | dense LU against its extended-precision refinement |
| linear-solve / compression residual on the true matrix | 1.9e-13 (physical), 1.5e-12 (equilibrated) | all-row audit |
| amplification by conditioning | ×240 – 480 from equilibrated residual to solution error at condition 1e6 – 7e6 (×4,300 for standard with weighting, whose residual falls but whose solution error does not); ×27 – 35 at 5.7e3 | table above |
| resulting field difference | 1e-9 (2e-10 weighted) | table above |

Conclusions. (1) The dense reference is not the limit: it is accurate to 3e-12. (2) The compressed solve is
behaving as designed: its residual on the true matrix is 1–2e-13. (3) The 1e-10 field-comparison target cannot be
guaranteed by residuals of that size when the condition is near 1e6; it would need an equilibrated residual near
5e-14, which weighted compression reaches only marginally and which standard with weighting (4.9e-14) still converts into
1.8e-10. Standard, on the same footing, also misses the target (4.7e-10, 1.8e-10 weighted): this is not a property
of `core`. (4) The quantity that fixes it is the condition number: the two-face sign meets the target by a factor 35
without weighting and 300 with it, at the same storage and rank. As a further sensitivity probe, one random
relative perturbation of 2e-13 on every dense matrix entry moved the VV field by 1.0e-10 (`core`), 2.1e-10
(standard) and 5.7e-12 (two-face). (The HH field reacted far more strongly to that unstructured perturbation in all
three formulations, 5e-5, 7e-7 and 1.4e-6; the compressed solver's errors are structured and do not show this. I
did not investigate it further.)

Recommendation: do not relax the 1e-10 target for this case and do not tune compression to chase it; record it as a
conditioning limitation of the core-only form on the egg class and pursue the two-face form.

## 7. Cost: time, memory, storage, ranks

Egg (real permeability), compressed solver, 1 thread, two repeats on a quiet machine (best shown; repeats within 10 %).
Field error is against the P3 two-face compressed solution.

| order | unknowns | formulation | condition | gate | wall s | peak MiB | operator store MiB | max rank | inverse rank | field error |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | 5,636 | standard | 6.56e6 | fail | 30.6 | 494 | 240.4 | 65 | 100 | 5.4e-6 |
| P1 | 5,636 | `core` | 9.98e5 | pass | 30.0 | 494 | 238.6 | 63 | 100 | 5.0e-6 |
| P1 | 5,636 | two-face | 5.67e3 | pass | 30.5 | 497 | 241.0 | 65 | 101 | 2.5e-7 |
| P2 | 11,272 | standard | 2.09e7 | fail | 75.2 | 1,045 | 567.6 | 62 | 108 | 5.7e-7 |
| P2 | 11,272 | `core` | 3.36e6 | fail | 77.5 | 1,038 | 562.9 | 60 | 108 | 1.4e-7 |
| P2 | 11,272 | two-face | 2.66e4 | pass | 73.9 | 1,045 | 569.0 | 61 | 109 | 1.4e-8 |
| P3 | 16,908 | standard | 3.28e7 | fail | 125.0 | 1,577 | 935.1 | 57 | 111 | 3.7e-8 |
| P3 | 16,908 | `core` | 5.37e6 | fail | 130.4 | 1,566 | 926.9 | 55 | 109 | 1.6e-8 |
| P3 | 16,908 | two-face | 4.03e4 | pass | 134.8 | 1,582 | 937.8 | 58 | 112 | reference |

- #74 against main: fields bit-identical at P1, P2 and P3 for both standard and `core` (the egg is eligible, t = 5.80);
  wall times 30.6 / 75.2 / 125.0 s against 31.6 / 73.5 / 131.7 s on main (noise). The perimeter test itself is a
  single pass over the core panels.
- The three formulations cost the same: time within 8 %, peak memory within 1 %, storage within 1.2 %, ranks within 3.
  Stage times at P1 (standard / `core` / two-face): panel integration 15.1 / 14.9 / 15.5 s, factorisation 3.1 / 2.8 / 3.1 s,
  condition estimate 1.9 / 2.1 / 1.3 s.
- Weighted compression at P1 adds 3.5–4.4 s (12–15 %) and 3.9–4.3 MiB for every formulation.
- All three formulations converge physically with order; `core` is 1.1×, 4× and 2.3× closer to the reference than
  standard at P1, P2, P3, and the two-face form is 20–40× closer at P1 and P2. Only the two-face form passes the
  strict gate at every order.

## 8. PR #75 — forced-scalar far kernel

| question | evidence |
|---|---|
| Is the scalar path really exercised? | The staged library is built with `-DGHOST_NO_AVX`; I counted kernel calls during the nine tests: 288 calls, 288 accepted by the native library (none fell back to NumPy). Disassembly: 0 instructions on 256-bit registers in the scalar `.so` and in a Windows scalar DLL I built on Linux with the script's exact Zig flags; 2,540 and 754 in the shipped ones. |
| Can the shipped DLL satisfy the check by accident? | No. The shipped far library is excluded from the staged copy, the compile step runs with `check=True`, and the verifier compares the loaded file with the compiler output by file identity. Forcing the loader to the shipped path fails the check (injected). Deliberately overwriting the staged build with the shipped file passes (F6). |
| File identity on Windows | `Path.samefile` compares volume and file index, so 8.3 short names and long names of the same temp file match. CI log: loaded from `…\Temp\tmp…\ghost_backend\twod\assembly\native\ghost_far.dll`. Not executed by me. |
| Failure handling (injected in a private copy of the script, Linux) | compile error → exit 1; missing `ghost_far_flux_p1` → exit 1; missing `ghost_far_block` → exit 1; library deleted after the build → exit 1; loader pointed at the shipped library → exit 1; native table library removed (forces a skip) → exit 1; test file not found → exit 1; kernel output perturbed by 1e-9 → exit 1; unmodified → exit 0, 9 tests. |
| Scalar = vector numerically | 33,000 kernel calls: scalar build vs shipped library, 0 differ. Refusal path 72/72. |
| Production unchanged | The diff adds one script and one workflow step; no library, manifest or backend file changes. Default regression 63/63 bit-identical on the combined tree. |
| Windows CI (logs) | run 49672199413: both jobs 188 tests OK; the projection-0 job also installs `ziglang 0.13.0`, prints "Loaded scalar panel kernel" from the temp directory and runs 9 tests OK, 0 skipped. |

## 9. PR #76 — native provenance

`scripts/v76.py` checks, for both manifests, every binary's size and SHA-256, every source's SHA-256 in the tree
and at the manifest's `source_commit`, the ELF exports, needed libraries and symbol versions, and the PE exports
and COFF timestamps.

| check | main | #76 |
|---|---|---|
| 4 Linux binaries: size and hash | 4/4 | 4/4 |
| 4 Linux sources match the tree | 4/4 | 4/4 |
| 4 Linux sources match the tree at `source_commit` | 3/4 (`far.c` differs at `4f97977`) | 4/4 at `69aade1f` |
| 4 Linux binaries identical at `source_commit` | 0/4 | 4/4 |
| ELF exports, needed libraries, symbol versions as declared | 4/4 | 4/4 |
| 4 Windows binaries: size, hash, source hash, exports, COFF timestamp 0 | 4/4 | 4/4 |
| binaries changed by the PR | — | none |

`69aade1f` is an ancestor of main, so the pointer is durable; the old pointer `4f97977` is not an ancestor of it.
`ghost_far.dll` rebuilt from the #76 tree with Zig 0.13.0 through the repository's `reproduce_windows_far`:
SHA-256 `1bf5122f…70ba`, identical. The added paragraph in `DISTRIBUTION.md` is accurate: the pointer names a
revision containing the listed sources, and the per-library hashes identify exact inputs and outputs. Linux byte
reproduction: not done (F9). Windows CI run 49671304056: 188 tests OK in both jobs (logs).

## 10. Combined integration

| check | result |
|---|---|
| merge | clean (one fast-forward plus two trivial merges; no file touched by two PRs) |
| unit suites (Linux, mine) | main 188, #74 189 (also with `core`), #75 188, #76 188, combined 189; combined with `core` + compact sampling + projection check + direct flux 189; combined with `absorbing` 189; 0 skipped, 0 failures |
| regression, default flags, combined vs main | 63/63 bit-identical |
| regression, #74 default vs main | 18/18 bit-identical |
| `core` on #74 vs `core` on main (18 cases) | 17 identical; the PEC-backed coating wedge (weak loss) is now screened out and equals standard |
| `core` on #74 vs standard (18 cases) | 17 identical; only the egg changes (3.4e-7, legitimate activation) |
| all experimental flags, combined vs main with projection check + direct flux | 17/18 identical, the egg as above |
| manifests on the combined tree | all checks pass |
| experimental combinations on the egg, combined vs main | 10/10 bit-identical: `core` or `absorbing` with compact sampling + projection check + direct flux + weighted (or both) compression, standard with contact compression, and `core` with tight coating accuracy, each on the complex-permeability egg and the weak-loss egg (t = 1.16) |

Windows CI (logs only): #74 run 49671267621, 189 tests OK ×2; #75 run 49672199413, 188 OK ×2 plus the scalar step;
#76 run 49671304056, 188 OK ×2; 0 skipped; `native_flux_used: true` in every job.

## 11. Counterexamples and limitations found

1. Shared sign across cores (F1): reproduced with two cores, bit-identical to standard, condition 1.5e8.
2. Egg class (F2): `core` leaves the condition near 1e6 and fails the gate at P2 and P3.
3. No resonance below the floor was found for the circle (proved), ellipses up to 5:1 and the six further shapes
   in section 4(c). The first-order bound allows −Im(k)·L/(2π) as low as L/(2πR_out) for a hypothetical mode whose
   boundary flux sits at the far points of an elongated core; I found none, but the search window is finite.
4. No case was found where an eligible `core` is more than 18 % worse than standard.
5. The criterion ignores Re k. That is correct for the resonance set of the circle (the infimum is 1 at every order)
   but it means very lossy, electrically small cores (t ≥ 1 with |k|L small) are also switched; none of my cases
   showed harm there, and I did not test |k|L < 1.

## 12. Recommendations for computational efficiency

1. **Make the two-face sign the next experiment, gated by the same perimeter measure.** On the egg it costs the same
   storage, rank and time as `core`, lowers the condition from 1e6 to 5.7e3 at P1, passes the gate at P2 and P3, and
   meets the 1e-10 audit target without weighted compression (which costs 4 MiB and 12–15 % time). On eight other shapes
   it halves or better the P1 error for t ≥ 0.7. It needs a loss floor (worse below t ≈ 0.3).
2. **Decide the sign per closed loop** rather than per region pair, or at least per connected component, to remove F1.
3. **Use weighted compression only when the condition estimate is high** (say above 1e5): at 5.7e3 the unweighted
   two-face solve is already 35 times inside the target.
4. **Scale the dense-comparison target with the condition estimate** in audits (target ≈ condition × residual × a
   fixed factor), keeping 1e-10 as the requirement for well-conditioned formulations. This is a reporting change,
   not a relaxation: the egg with `core` would still be flagged, but as a conditioning finding.
5. #75's staged build takes about 4 s on Linux; no cost concern.

## 13. Not independently tested

- Any execution on Windows, macOS, a GPU, or a CPU without AVX.
- Byte reproduction of the four Linux libraries and of the three Windows libraries other than `ghost_far.dll`.
- Codex's specific "8.70e-5 → 6.52e-5", "3.76e-3 → 8.65e-4" and "1.45e-3 → 5.63e-5" cases (geometry not given); I
  tested my own shapes instead.
- Resonances of non-circular cores beyond Re k·L/(2π) = 12 and beyond the shapes listed; the κ^{2/3} weight in 4(b).
- Cores with corners in the resonance search (the Nyström method needs smooth curves); the rectangle was tested in
  GHOST for accuracy only.
- More than two cores; cores in different coatings (the layout supports one coated body).
- The strong HH sensitivity to unstructured matrix noise noted in section 6.
- Timings are from a shared 4-core container (two repeats).

## 14. Reproduce

```
# worktrees main, p74, p75, p76, comb under SCRATCH/t ; scripts in scripts/ ; list paths use SCRATCH/...
python scripts/theory74.py thA.json part=A ; python scripts/theory74.py thB.json part=B n=96 remax=12
python scripts/gen74.py SCRATCH
bash scripts/trun.sh l74s.txt 3 out/s c74.py ; python scripts/ana74s.py out/s ana74s.json
bash scripts/trun.sh l74t.txt 3 out/t c74.py ; python scripts/ana74t.py out/t ana74t.json
bash scripts/trun.sh l74c.txt 1 out/c c67.py ; bash scripts/trun.sh l74r.txt 1 out/r c74.py
bash scripts/trun.sh laud74.txt 1 out/aud aud74.py ; python scripts/ana74a.py out/aud ana74a.json
bash scripts/trun.sh l74q.txt 1 out/q c74.py ; bash scripts/trun.sh l74x.txt 2 out/x c74.py
python scripts/n75.py <p75>/tools/GHOST n75.json ; python <p75>/tools/GHOST/scripts/check_twod_scalar_far.py
gcc -fPIC -O3 -std=c99 -ffp-contract=off -DGHOST_NO_AVX -shared far.c -o far_scalar.so -lm
python scripts/t72.py <tree>/tools/GHOST far_scalar.so a.json ; python scripts/t72cmp.py shipped.json a.json
python scripts/v76.py <tree>/tools/GHOST <repo> v76.json
bash scripts/trun.sh lcov18.txt 2 out/cov ; python scripts/cov18.py out/cov cov18.json ; bash scripts/utall18.sh
```
Raw evidence: `raw/` (per-run JSON in `s`, `t`, `c`, `r`, `aud`, `cov`, `q`, `x`; summaries `ana74*.json`,
`cov18.json`, `thA.json`, `thB*.json`, `n75.json`, `v76_*.json`, `ut/`), CI job list in `ci/jobs.csv`.
