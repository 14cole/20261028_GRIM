# Survey: discretizations other than panel Galerkin, and certificates that need no second mesh

Baseline: main 0ebf027, unchanged. Plan: `PLAN.md` (written first). Host: Linux container, 4 cores, about
15 GiB, 2 BLAS threads for jobs. **Windows and a physical 32 GB desktop untested.** All prototypes are Python,
conductors only unless stated, and none is production code.
Metric everywhere: max over 180 monostatic angles of |F - F_ref| / max |F_ref|, per polarization.

## Decisions

| Candidate | Decision | Why |
|---|---|---|
| High-order Nyström on corner-graded Gauss panels (collocation, not Galerkin) | **Pursue, as a second engine for conductors and as an independent check** | Same cost as the shipping solver at 1e-4, 10 to 100 times more accurate for a few seconds more, and correct on the resonant slot where both enriched Galerkin routes published wrong. Not yet shown for coatings, junctions or TE with a true combined field. |
| Cross-method agreement (Galerkin field against a Nyström field) as the acceptance test | **Pursue** | On the one confirmed wrong publication it measures the error almost exactly (1.33e-3 against a true 1.27e-3) for 1.6 s. One case. |
| Least-squares Trefftz with corner-clustered sources (mesh-free) | **Stop for the product; keep as a TM reference tool** | TM converges to 1e-7; TE does not get below 4e-2 on either body. |
| Energy balance (optical theorem) on the solver's own bistatic output | **Red flag only** | Follows the TE error, including its non-monotone behaviour at the slot, but underestimates the true error by up to 570 times in TM. |
| Bistatic reciprocity | **Red flag only** | Same behaviour, weaker. |
| Interior extinction residual | **Not a certificate; keep as a resonance detector** | Underestimates the far-field error by up to 10,000 times; jumps from 1e-11 to 2.5 at an interior resonance. |
| Nyström pair change as its own certificate | **Only if order and depth both change** | Then the finer field's error was at most 0.44 of the change in 16 pairs. With depth alone it hid a 7.2e-5 error behind a 3.4e-7 change. |

No method here supplies an error bound. The only checks that did not understate an error were comparisons
between two different discretizations.

## 1. Nyström for conductors (`nystrom_pec.py`, `job.py`, `score_jobs.py`)

Gauss-Legendre panels half a wavelength long, the two panels at each corner halved `depth` times, layer
potentials from Codex's `layers` routine. TM: second-kind combined-field equation. TE: direct second-kind
equation plus interior extinction rows, solved by least squares. Reference per case: the (order 16, depth 20)
solve; it agrees with the next finest to 2e-9 .. 2e-6 and with my independent shipping-solver references to
2.4e-8 (notch) and 8.1e-7 (twin at 4.4 GHz). This is also a second-code confirmation of the reference behind
the P2/P3 counterexample.

Complete jobs, fresh process, wall time from interpreter start, peak RSS. "S" is shipping Automatic with the six
limits; "B" is the P2/P3 research route.

| Case | Job | Unknowns | Wall | Peak RSS | Error TE / TM |
|---|---|---|---|---|---|
| notch, 3 GHz | S at 1e-3 | 174 | 0.9 s | 148 MiB | 4.0e-4 / 1.7e-4 |
| | S at 1e-4 | | 0.9 s | 149 MiB | refused |
| | B at 1e-4 | 375 | 1.2 s | 163 MiB | 7.2e-5 / 4.8e-5 |
| | Nyström (6, 6) | 438 | 0.9 s | 87 MiB | 5.3e-5 / 6.4e-5 |
| | Nyström (8, 8) | 744 | 2.2 s | 122 MiB | 6.5e-6 / 7.7e-6 |
| | Nyström (8, 12) | 1064 | 4.0 s | 176 MiB | 3.2e-7 / 3.7e-7 |
| twin (0.30 mm slot), 4.4 GHz | S at 1e-3 and 1e-4 | | 0.9 s | 150 MiB | refused |
| | B at 1e-3 | 438 | 1.7 s | 159 MiB | **1.3e-3** / 2.1e-5 (wrong) |
| | B at 1e-4 | | 1.6 s | 160 MiB | refused |
| | Nyström (6, 6) | 672 | 1.6 s | 115 MiB | 5.8e-5 / 5.1e-6 |
| | Nyström (8, 8) | 1152 | 4.6 s | 194 MiB | 4.9e-6 / 3.8e-7 |
| notch, 15 GHz | S at 1e-3 | 764 | 2.2 s | 170 MiB | 9.2e-5 / 4.1e-5 |
| | B at 1e-4 | 1554 | 4.1 s | 311 MiB | 1.4e-5 / 1.2e-5 |
| | Nyström (6, 6) | 672 | 1.5 s | 113 MiB | 1.5e-5 / 1.9e-5 |
| | Nyström (8, 12) | 1376 | 6.3 s | 244 MiB | 9.6e-8 / 1.1e-7 |
| twin, 15 GHz | S at 1e-3 | 602 | 1.8 s | 160 MiB | 3.6e-4 / 5.8e-5 |
| | B at 1e-4 | 1236 | 3.0 s | 241 MiB | 3.1e-5 / 1.3e-5 |
| | Nyström (6, 6) | 828 | 2.2 s | 135 MiB | 9.4e-5 / 4.3e-6 |
| | Nyström (8, 12) | 1872 | 12.2 s | 383 MiB | 7.2e-5 / 5.1e-8 |
| | Nyström (12, 16) | 3576 | 76.9 s | 1124 MiB | 2.3e-6 / 5.6e-9 |

Reading:
- At the 1e-4 level the two solvers cost about the same (1 to 4 s). The Nyström prototype is unoptimized
  Python with a dense least-squares solve; the shipping solver is compiled. I would not claim a speed advantage
  at this accuracy.
- Beyond 1e-5 the Nyström solver pulls away: 1e-6 to 1e-7 in 4 to 6 s on three of four cases. The shipping
  solver has no route there on small jobs.
- On the resonant slot (twin, 4.4 GHz) it is correct at every setting; the shipping pair refuses and the
  P2/P3 route published 1.3e-3.
- Its weak case is twin at 15 GHz in TE: stuck at 7e-5 until order 12 (77 s, 1.1 GiB). Cost grows as the cube
  of the unknowns; the two finest settings (up to 364 s, 2.8 GiB) are reference runs, not job candidates.

Interior resonances (`resonance.py`, rectangle 0.10 x 0.06 m at its first interior mode, 2.9134 GHz):

| Offset from the mode | TE plain | TE with extinction rows | TM first kind | TM combined field |
|---|---|---|---|---|
| -1e-3, -1e-5, +1e-5, +1e-3 | 1.05e-7 | 1.05e-7 | 8.8e-8 | 8.5e-8 |
| exactly on it | **1.7** (condition 6e14) | 1.05e-7 | 8.8e-8 (condition 1.3e12) | 8.5e-8 (condition 21) |

The plain TE equation fails only within 1e-5 of the mode, and both repairs hold. The TE repair uses 32 interior
points; the earlier study showed that points on nodal lines defeat this kind of repair, so the proper fix is a
combined-field TE equation (it needs the hypersingular operator, which the borrowed quadrature does not have).

Not shown: coatings and dielectrics (the earlier study found the coated Nyström prototype accurate but
resonance-prone), material junctions, curved panels, large bodies with a fast or compressed solver.

## 2. Cross-method agreement as the acceptance test

For the confirmed wrong publication (twin, 4.4 GHz, 20 points per wavelength, P2/P3 route):

| | TE | TM |
|---|---|---|
| Galerkin field minus Nyström (6, 6) field | 1.33e-3 | 1.6e-5 |
| True error of the Galerkin field | 1.27e-3 | 2.1e-5 |
| True error of the Nyström (6, 6) field | 5.8e-5 | 5.1e-6 |

The same holds for the fine-second-order route (1.14e-3 against 1.09e-3). The Nyström solve took 1.6 s. A
mesh pair inside one method shares its error; two methods with different bases, quadrature and equations did
not. This is one body. It would need the same wrong-publication count as the policy reviews before any claim.

## 3. Least-squares Trefftz (`trefftz.py`, `trefftz_study.py`)

Outgoing Hankel sources clustered toward each corner inside the body plus rings of interior sources; boundary
conditions fitted by least squares on clustered boundary points; no mesh and no singular integrals.

| Body | Sources per corner | Unknowns | TM error | TM held-out residual | TE error | Time |
|---|---|---|---|---|---|---|
| notch, 3 GHz | 30 | 500 | 1.4e-4 | 5.3e-3 | 2.3e-1 | 2.6 s |
| | 60 | 998 | 9.0e-6 | 3.4e-4 | 1.0e-1 | 10 s |
| | 90 | 1519 | 3.5e-6 | 7.3e-5 | 6.2e-2 | 25 s |
| twin, 4.4 GHz | 30 | 786 | 1.1e-6 | 2.3e-5 | 7.1e-2 | 6.5 s |
| | 60 | 1570 | 8.9e-8 | 4.8e-6 | 6.1e-2 | 29 s |

- TM: converges, and the held-out boundary residual stayed 12 to 54 times above the true error on every row,
  so it is a conservative indicator there. It is slower than both other solvers at equal accuracy.
- TE: does not converge usefully. On smooth data the same fit reaches 1e-10, so the code is right; the Neumann
  problem at sharp corners is the obstacle. Down-weighting the corners lowers the residual and gives a wrong
  field (error near 1), because the fit then admits the non-physical corner singularity.

## 4. Certificates on the shipping solver's own output (`certificates.py`)

Shipping bistatic solve (first order only; the bistatic entry point does not take higher orders), 36 incidence
angles, 360 observation angles, six densities per body. Energy balance: integral of |f|^2 against -2 pi Re
f(forward), verified to nine digits on an accurate solution.

| Body | Polarization | True error over energy defect | True error over reciprocity defect |
|---|---|---|---|
| twin, 4.4 GHz | TE | 1.3 to 9.4 | 18 to 80 |
| | TM | 34 to 570 | 21 to 310 |
| notch, 3 GHz | TE | 0.8 to 7.5 | 3 to 25 |
| | TM | 8 to 18 | 18 to 280 |
| dielectric pentagon, 5 GHz | TE and TM | 2.4 to 4.5 | 6 to 15 |

- The energy defect does follow the TE error on the slot body, including the non-monotone step (error 1.2e-2
  at 14 points per wavelength, 3.7e-2 at 20; defect 4.6e-3 and 1.1e-2).
- It is not a bound and not calibratable: the ratio spans 0.8 to 570. Errors that conserve energy are invisible
  to it. It applies only to lossless bodies and needs a bistatic pattern per incidence.

Interior extinction (measured on the Nyström solutions, where the field inside a conductor can be evaluated):
true error over extinction residual ran from 0.15 to 10,856. It is a resonance detector, not an accuracy check.

## 5. Not tested, from the literature

- Collocation boundary elements with the existing low-order bases: cheaper assembly, but they lose the
  Galerkin far-field superconvergence; no reason to expect a gain.
- Singular-function enrichment of the Galerkin basis at corners: keeps the existing engine; addresses corner
  error but not the slot.
- Recursively compressed inverse preconditioning (RCIP) for Nyström at corners: removes the corner unknowns
  that dominate my Nyström counts (depth 12 on a five-corner body is 120 of 133 panels). The natural next step
  if the Nyström engine is pursued.
- Kernel-split or expansion-based close-evaluation quadrature: would address the slow TE convergence across
  the 0.30 mm slot at 15 GHz.
- Volume methods and time-domain methods: the earlier finite-element test already lost on cost for this class.

## 6. The experiment most likely to change these recommendations

A Nyström solve for a coated conductor and for a body with a material junction, with a resonance-free
formulation, scored the same way. If it holds there, the Nyström engine is a candidate second solver for the
whole product scope and the cross-method check becomes generally available. If junctions or coatings break it,
it stays a conductor-only verification tool.

## 7. Limits

- Conductors only (plus one dielectric body in section 4). Four cases, two bodies.
- Single timing runs. Nyström and Trefftz are unoptimized Python; the shipping solver is compiled.
- The Nyström reference is the same code at a finer setting; independent confirmation exists only at 3 and
  4.4 GHz.
- The plan's test for "better" asked for an own error indicator that refuses every field outside target. No
  candidate met that part.

## Reproduce

```
export GRIM_ROOT=<export of 0ebf027> PYTHONPATH=../../claude-2026-11-29/discretization-study/vendor OPENBLAS_NUM_THREADS=2
python trefftz_study.py; python certificates.py; python nystrom_pec.py; python resonance.py
python job.py nystrom <order> <depth> <notch|twin> <GHz> results/jobs/<name>
python job.py ghost <S|B> <notch|twin> <GHz> <target> results/jobs/<name>
python score_jobs.py        # results/jobs_scored.json, cross-method table
```
Results: `results/*.json`; published fields of every job in `results/jobs/*.npz`.
