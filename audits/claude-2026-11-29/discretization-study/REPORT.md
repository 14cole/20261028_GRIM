# Discretization study: coated-boundary Nyström, corner-graded Galerkin, finite elements

Independent test of Codex's coated-boundary Nyström prototype (`codex/ghost-coated-nystrom-2026-11-29` at
`2508753`) and of two other discretizations, against shipping GHOST on `main` at `0ebf027`.
Production code is untouched; everything here lives in this directory.

## Decision

**No method offers a trustworthy improvement over shipping Dense and Compressed at the Standard accuracy target.**
At tighter accuracy the largest available gain is already in shipping code: GHOST's Automatic search, given a
1e-4 policy, comes within a factor of 1.0–2.0 in time of my hand-graded ladder. Corner grading adds a further,
smaller gain on top of that, with two failure modes (section 5, added after the first version of this report).

| Method | Decision | Why |
|---|---|---|
| Shipping Automatic search with a tighter policy than it exposes today | **Pursue first** | No new discretization. At 15 GHz with a 1e-4 policy: 8.6 s / 0.7 GiB on the wedge, where a uniform third-order ladder takes 236 s / 11.4 GiB. It cannot reach 1e-4 on small jobs that stay on the first-order path. |
| Corner-graded input on top of that search | **Pursue, restricted** to electrically large bodies with corners (the third-order path), behind a grading rule still to be found | With 12 layers at 15 GHz: 18–50% less time, 18–32% less memory and 3–14 times smaller error than ungraded Automatic at the same policy. Four layers made the Standard result worse; twelve layers at first order tripped the conditioning gate. |
| Nyström direct-trace prototype, plain solve | **Stop** as a production route | Accurate and fast on ordinary cases, but returns far fields wrong by 1–12 times peak at exact artificial resonances with a residual near 1e-14, in both polarizations, including with a lossy coating. Wall-time gain over Automatic is under 0.6 s and changes sign with frequency. |
| Nyström with off-boundary equations (the repair) | **Restrict** to research on one closed homogeneous coating around one conductor | Repairs every resonance I tested when the probes are generic. Fails silently when the fitted probes sit on a nodal line. Enabled always, it is slower than shipping Automatic on both frequencies. |
| Finite elements with a perfectly matched layer | **Stop** for this class of geometry | Correct, and immune to the artificial resonances, but 20–45 times slower and 17–33 times more memory than Automatic at the Standard target. |

**Correction to the first version of this report.** It compared corner grading with a uniform third-order ladder
and reported 9.4 s / 0.48 GiB against 245 s / 11.4 GiB. Those measurements stand, but the uniform ladder is not
what shipping GHOST would do: its Automatic search already refines locally. Against that search the gain from
grading is the smaller one in the table above.

**The single experiment most likely to change this recommendation** (the one named in the first version is done,
section 5): a grading rule applied inside Automatic's own refinement step, tested on corners at material
junctions, reentrant corners and thin layers, with the conditioning gate in the loop. If one rule is never worse
than no grading, the restriction can be lifted; if no such rule exists, grading should stay a manual option.

## What was tested

All runs: Linux container, 4-core Xeon 2.3 GHz, about 15 GiB memory limit, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
Windows and a 32 GB desktop were not available; nothing here was measured on them.

**Plan.** `PLAN.md` was committed (4a3084f) before I read Codex's findings or archives; it fixes the fixtures,
metric, stopping rule and acceptance criteria. Deviations are listed at the end.

**Fixtures** (`fixtures.py`, metres, straight edges exactly as submitted):

| Name | Geometry | Material |
|---|---|---|
| wedge | 5-sided conductor with a 37.2° corner inside a 6-sided coating, 0.213 × 0.062 m, gap 7.1–14 mm, no symmetry | ε 3.2 − 0.15j |
| wedge_magnetic | same | ε 2.4 − 0.1j, μ 1.5 − 0.2j |
| gap | same conductor, coating pulled in to a 0.5 mm gap | ε 3.2 − 0.15j |
| cylinder | 360-sided polygons on radii 40 and 50 mm, off-centre | ε 2.8 − 0.06j |
| shell / bare_core | wedge with ε = μ = 1 coating / the conductor alone | — |
| cavity, cavity_lossy | 60 × 40 mm conductor in an 84 × 60 mm coating, offset | ε 4 and ε 4 − 0.2j |

**Metric.** max over angles of |F − F_ref| divided by max |F_ref|, per polarization, on the stored complex amplitude.
It is phase-sensitive and finite at nulls; it gives no per-null dB guarantee.

**References and their uncertainty.** Each reference is Codex's prototype at high order and deep corner grading,
cross-checked against shipping GHOST at third order on two fine meshes. The uncertainty is the larger of the
primary's last refinement change and its distance from GHOST.

| Case | Angles | Uncertainty TE / TM |
|---|---|---|
| wedge 2.5 GHz | 360 | 1.1e-6 / 5.2e-7 |
| wedge 15 GHz | 180 | 2.6e-5 / 1.3e-5 (limited by the uniform GHOST cross-check; corner-graded GHOST agrees to 2.6e-7 / 4.0e-8) |
| wedge_magnetic 2.5 GHz | 180 | 2.7e-6 / 2.7e-6 |
| gap 2.5 GHz | 180 | 1.9e-6 / 3.8e-6 |
| shell against bare conductor, 2.5 / 15 GHz | 180 | 3.2e-7 / 1.7e-7 and 1.1e-6 / 4.3e-7 |
| cylinder (360-gon) | 180 | 6.6e-8 / 1.3e-7; the polygon differs from the exact circle series by 2.3e-4 / 1.9e-4 |

**Stopping rule** for every ladder: refine until two successive levels differ by less than the target in both
polarizations, at most three refinements, every level charged.

## 1. The Nyström prototype on ordinary fixtures

`study_nystrom.py`, `results/nystrom/`. Levels (order, corner depth) = (6,2), (8,3), (10,4), (12,6).

| Case | Level that meets 1e-3 | Unknowns | Error TE / TM | Level that meets 1e-4 | Error TE / TM |
|---|---|---|---|---|---|
| wedge 2.5 GHz | (8,3) | 1,024 | 2.8e-4 / 2.9e-4 | (12,6) | 1.1e-5 / 1.2e-5 |
| wedge 15 GHz | (8,3) | 1,888 | 4.3e-5 / 9.8e-5 | (10,4) | 1.2e-5 / 2.8e-5 |
| wedge_magnetic | (8,3) | 1,048 | 1.3e-4 / 1.7e-4 | (12,6) | 5.2e-6 / 7.2e-6 |
| gap 0.5 mm | (8,3) | 992 | 2.0e-4 / 2.9e-4 | (12,6) | 7.4e-6 / 1.2e-5 |
| shell against bare conductor, 2.5 GHz | (8,3) | 912 | 2.0e-4 / 2.2e-4 | (12,6) | 8.9e-6 / 9.1e-6 |
| shell against bare conductor, 15 GHz | (8,3) | 1,424 | 1.1e-4 / 8.0e-5 | (10,4) | 3.0e-5 / 2.3e-5 |

The prototype is accurate on every ordinary fixture, both polarizations, including the 0.5 mm gap and the
transparent shell. The stopping rule never accepted a field outside its target.

Two things the prototype needs before it could handle larger jobs:

- **Its mesher refines toward every vertex it is given, including collinear ones.** It has no other way to shorten
  an electrically long edge, so splitting edges to one wavelength at 15 GHz produced about 27,000 unknowns and an
  11 GiB matrix on my wedge, which was killed for memory. I replaced the meshing with one that grades only toward
  true corners (`methods.split_graded`); accuracy at 2.5 GHz is identical with a third fewer unknowns. All Nyström
  numbers in this report use my meshing with Codex's solver unmodified.
- It has no curved panels, so the smooth cylinder can only be run as a polygon with no grading.

## 2. Trying to break the repair

`study_resonance.py`, `study_outer.py`, `study_width.py`; cavity fixtures; order 8, depths 4 and 5.
Fitted probes: random, seed 2026 ("generic"), or moved onto a nodal line of the resonant mode ("nodal").
Validation probes: a separate random set, seed 7, never used in a solve. Reference: GHOST third order, two meshes.

### Where the plain solve fails

Two families of artificial resonance exist, both at Dirichlet modes:

| Family | Wavenumber | Suppressed by coating loss? | Far field at the exact frequency (plain solve) |
|---|---|---|---|
| Conductor contour | coating | yes (ε 4 − 0.2j: nothing singular) | TE wrong by 1.8–2.9× peak; TM correct, but the conductor trace is wrong by about 1,000× |
| Outer contour | air | **no** | TE wrong by 0.9–12× peak; TM wrong by 2.2–4.7× peak |

My plan predicted the TE hazard at the conductor's Neumann modes. That was wrong: those frequencies are harmless
and both polarizations are singular at the Dirichlet modes. I had not planned the outer-contour family at all; I
added it after reading Codex's findings and confirmed it on my own fixture.

### Can a wrong field hide behind good-looking diagnostics?

Yes, for three of the four diagnostics. At the exact outer-contour mode (2,1), lossy coating, plain solve:

| Diagnostic | Value | Reveals the failure? |
|---|---|---|
| Relative matrix residual | 9e-15 | no |
| Far-field error, TM | 4.7× peak | — |
| Mesh-to-mesh change (depth 4 to 5), TM | 3.1e-2 | yes at these two levels; Codex shows it falls below 1e-3 a few levels later |
| Residual at the fitted probes, nodal placement (repair on) | 9e-8, with the far field still 1.8× wrong | **no** |
| Residual at the separate validation probes | 3.7–17 | **yes, every time** |

So a small residual and agreement at the fitted probes both coexist with a wrong complex field. Only the held-out
validation probes caught every failure in 488 scan rows. Nodal-line placement is not exotic: any symmetric probe
layout on a symmetric body is at risk.

### How often is the repair needed, and what does it cost?

- **Needed rarely.** The error of the plain solve falls off as 1/offset from the resonant frequency: about
  6e-11/offset for the outer family and 1.7e-9/offset for the conductor family (TE, lossless only). A 1e-3 error
  therefore needs the frequency within 6e-8 (outer) or 2e-6 (conductor) of a mode, as a fraction of the frequency.
  Using the Weyl mode count for my wedge, that is about 0.002% of frequencies at 15 GHz. This is an estimate from one
  rectangle, not a measurement on the wedge.
- **Never needed on my seven ordinary runs.** The repair changed the far field by at most 3e-7.
- **Cost when enabled.** The least-squares solve is 5–10 times slower than the LU solve it replaces (0.4 s against
  0.08 s at 1,024 unknowns; 1.3–1.5 s against 0.25 s at 1,888). For the complete job this is 1.7–3 times the wall
  time and 20–40% more memory (table in section 4).

### Codex's two controls

`reproduce_codex.py`, rebuilt from the dimensions in Codex's README with my own references and probes.

| Control | Codex, plain TE / TM | Mine, plain TE / TM | Mine, repaired TE / TM |
|---|---|---|---|
| Square conductor, vacuum shell, exact conductor mode | 1.970 / 0.000233 | 1.970 / 0.000232 | 2.6e-4 / 2.3e-4 |
| Same, ε 2.25 | 1.674 / 0.000289 | 1.674 / 0.000340 | 2.5e-4 / 3.4e-4 |
| Same, ε 2.25 − 0.0225j | 0.000354 / 0.000383 | 0.000244 / 0.000336 | 2.4e-4 / 3.4e-4 |
| 96-gon in rectangular vacuum interface, exact outer mode, against exact circle | 6.674 / 10.475 | 6.674 / 10.48 | 7.6e-4 / 8.7e-4 |
| Square conductor at the outer mode, vacuum / ε 2.25 / lossy | 2.31, 2.72 / 0.98, 2.77 / 1.00, 2.78 | 2.31, 2.72 / 0.98, 2.77 / 1.00, 2.78 | ≤ 2.6e-4 |

**No disagreement on the failures.** The small differences in the non-failing rows (for example 2.4e-4 against
3.5e-4) come from the references: mine is GHOST at third order, Codex's at second.

Where my conclusions differ from Codex's findings:

- Codex writes that the viable lead is the augmented formulation. My nodal-probe result shows the augmented solve
  can itself return a wrong field with a fitted-probe residual of 1e-7, so it also needs held-out validation and a
  fallback before it is a lead. Codex flags the possibility; I measured it.
- Codex reports prevalence as unknown. My width measurement puts it at a few parts per hundred thousand of
  frequencies on a body this size.
- Codex's speed advantage at the tight target is measured against a uniform GHOST ladder. Against a corner-graded
  GHOST ladder it disappears at 2.5 GHz (section 4).

## 3. Two other discretizations

### Corner-graded meshes in GHOST's Galerkin code

`study_hp.py`, `results/hp/`. Each submitted edge is written as collinear primitives: uniform pieces of a fifth of
a coating wavelength, with the two end pieces halved repeatedly toward the corner. The curve is unchanged. GHOST
already adds a few corner panels itself (74 primitives become 101 panels); this goes much further.

**What changes in the representation:** nothing in kind. The unknown is still GHOST's piecewise-polynomial surface
density with its Galerkin testing; only the element sizes near corners shrink geometrically, so the corner
singularity is resolved by small elements instead of by refining everywhere. GHOST cannot vary the polynomial
order per element, so this is grading at fixed order, not full hp.

Wedge at 2.5 GHz, error against the reference (TE; TM is similar):

| Mesh | Order | Unknowns | Error |
|---|---|---|---|
| Uniform, 20 points per wavelength | 3 | 1,404 | 6.2e-5 |
| Uniform, 80 points per wavelength | 3 | 5,256 | 3.6e-6 |
| Graded, 4 layers | 3 | 891 | 4.3e-6 |
| Graded, 8 layers | 3 | 1,371 | 1.2e-7 |
| Graded, 8 layers | 2 | 914 | 2.0e-5 |
| Graded, any depth | 1 | 218–596 | 2.3e-3 (stalls: first order cannot resolve the smooth part at this spacing) |

At 15 GHz: graded third order with 8 layers reaches 2.6e-7 with 2,943 unknowns in 5.0 s; uniform third order at 20
points per wavelength reaches 7.5e-5 with 7,737 unknowns in 35 s.

Failures found:

- **GHOST does not return** on a steeper grading (ratio 0.17) at first order: no result within 240 s where the
  neighbouring cases take under 1 s, at both frequencies. Second and third order on the same meshes are fine.
  This is a shipping-code hang on a valid geometry and worth a separate look.
- Very deep steep grading produced pieces below GHOST's 1e-9 m node tolerance, which GHOST correctly rejected.

### Finite elements with a perfectly matched layer

`fem.py`, `study_fem.py`, `results/fem/`. My own solver: second-order triangles, scattered-field formulation,
Cartesian absorbing layer, far field from a volume integral.

**What changes in the representation:** the unknown is the field itself throughout the coating and a truncated
block of surrounding air, not a density on the boundaries. There is no Green function, so no artificial interior
resonance; the price is meshing the air and an extra truncation error.

- **Exterior truncation, varied independently of the interior mesh** (cylinder, fixed element size): error is
  insensitive to the layer's design reflection below 1e-5 and to layer thickness between 0.3 and 1.0 wavelengths,
  but rises to 4e-3 at 0.15 wavelengths and to 0.18 at a reflection of 0.1. The air gap matters more: 0.2 / 0.35 /
  0.6 wavelengths give 1.3e-3 / 9.8e-4 / 3.8e-4.
- **Corners need grading here too:** wedge at 12 points per wavelength, 7.0e-3 ungraded against 8.2e-4 graded.
- **Accuracy reached:** 1.1e-4 on the wedge with 138,000 unknowns in 72 s; 2.5e-4 on the 0.5 mm gap; shell against
  bare conductor 2.2e-4.
- **At the exact conductor resonances of the lossless cavity** it returns 6e-4 to 9e-4 in both polarizations,
  where the plain Nyström solve is wrong by 1.8–2.9× peak.

## 4. The complete job

`job.py`, `run_jobs.sh`, `score_jobs.py`; `results/jobs/`. One fresh process per job, wedge fixture, 180 angles,
two threads, geometry in to final complex fields out, every rejected level charged. Wall time includes imports.
**Each job was run once**; differences of a few tenths of a second are within run-to-run noise.

Standard target (1e-3):

| GHz | Method | Wall s | Peak RSS MiB | Achieved error TE / TM | Final unknowns |
|---|---|---|---|---|---|
| 2.5 | Nyström, plain | 1.30 | 137 | 2.8e-4 / 2.9e-4 | 1,024 |
| 2.5 | Shipping Dense | 1.43 | 165 | 3.1e-4 / 2.9e-4 | 684 |
| 2.5 | Corner-graded GHOST ladder | 1.53 | 176 | 5.6e-5 / 3.6e-5 | 654 |
| 2.5 | **Shipping Automatic** | 1.81 | 166 | 3.1e-4 / 2.9e-4 | 684 |
| 2.5 | Nyström, repair always on | 2.25 | 168 | 2.8e-4 / 2.9e-4 | 1,024 |
| 2.5 | Shipping Compressed | 2.70 | 158 | 3.1e-4 / 2.9e-4 | 684 |
| 2.5 | Finite elements | 37.2 | 2,857 | 5.6e-4 / 4.6e-4 | 40,641 |
| 15 | Shipping Dense | 2.25 | 278 | 2.6e-4 / 2.4e-4 | 1,386 |
| 15 | **Shipping Automatic** | 2.42 | 280 | 2.6e-4 / 2.4e-4 | 1,386 |
| 15 | Nyström, plain | 2.79 | 301 | 4.3e-5 / 9.8e-5 | 1,888 |
| 15 | Shipping Compressed | 5.72 | 265 | 2.6e-4 / 2.4e-4 | 1,386 |
| 15 | Corner-graded GHOST ladder | 6.16 | 437 | 7.4e-5 / 4.2e-5 | 2,235 |
| 15 | Nyström, repair always on | 6.43 | 413 | 4.3e-5 / 9.8e-5 | 1,888 |
| 15 | Finite elements | 106 | 9,122 | 5.5e-4 / 3.1e-4 | 168,984 |

Against my pre-set bar (at least 25% less wall time or peak memory than Automatic at an error of 1e-3 or better):
the plain Nyström solve clears it on wall time at 2.5 GHz only (28%, 0.5 s on a single run) and is slower at
15 GHz. Nothing clears it at both frequencies. The largest phase-sensitive discrepancy of shipping Automatic is
3.1e-4 (TE, 2.5 GHz), with a reference uncertainty of 1e-6.

Tight target (1e-4). Shipping has no mode at this accuracy (its "tight" policy is 1%), so the baseline is a uniform
third-order ladder:

| GHz | Method | Wall s | Peak RSS MiB | Achieved error TE / TM | Final unknowns |
|---|---|---|---|---|---|
| 2.5 | **Corner-graded GHOST ladder** | 2.40 | 190 | 4.3e-6 / 1.9e-6 | 891 |
| 2.5 | Uniform GHOST ladder | 5.81 | 557 | 2.3e-5 / 1.3e-5 | 2,676 |
| 2.5 | Nyström, plain | 7.87 | 568 | 1.1e-5 / 1.2e-5 | 2,760 |
| 2.5 | Nyström, repair always on | 17.0 | 805 | 1.1e-5 / 1.2e-5 | 2,760 |
| 15 | Nyström, plain | 6.56 | 545 | 1.2e-5 / 2.8e-5 | 2,700 |
| 15 | **Corner-graded GHOST ladder** | 9.41 | 476 | 3.1e-6 / 1.5e-6 | 2,487 |
| 15 | Nyström, repair always on | 19.7 | 771 | 1.2e-5 / 2.8e-5 | 2,700 |
| 15 | Uniform GHOST ladder | 245 | 11,367 | 2.6e-5 / 1.3e-5 | 15,354 |

### Memory: measured against projected

Measured: everything in the tables above, on a host limited to about 15 GiB.

Projected, not measured: the uniform third-order ladder at 15 GHz used 11.4 GiB for 15,354 unknowns, about three
dense matrices' worth. On that scaling a 32 GB desktop holds roughly 26,000 unknowns, so a 1e-4 uniform job on a
body about 1.7 times larger than my wedge at 15 GHz would not fit Dense. The corner-graded ladder's unknown count
grows with perimeter in wavelengths (about 2,500 here), which projects to a body roughly ten times larger before
Dense reaches the same limit. Neither projection was run, and neither accounts for Windows commit behaviour.

## 5. Follow-up: grading in front of Automatic, and a mixed-material body

`mixed.py`, `study_mixed_reference.py`, `job_auto.py`, `run_jobs_auto.sh`, `score_jobs_auto.py`;
`results/mixed_ref/`, `results/jobs_auto/`, `results/jobs_auto_summary.json`. Production code is unchanged: the
"wrapper" only rewrites the input edges as collinear primitives graded toward every corner and junction, each
keeping GHOST's wavelength-based density, and calls the shipping certified entry point.

**Mixed-material fixture.** The wedge conductor in the same outer contour, with the coating cut at x = 0 into
ε 3.2 − 0.15j on the left and ε 2.4 − 0.1j, μ 1.5 − 0.2j on the right (four junctions where three media meet),
plus a separate triangular rod of ε 5 − 0.3j. Run at scale 1 (2.5 and 15 GHz) and scale 2 (15 GHz).

**Reference.** No second code here handles three media. The reference is GHOST at third order on two graded
meshes (element size and depth both changed; they agree to 2e-7 or better), cross-checked against GHOST's
uniform meshes, which sets the stated uncertainty: 4.4e-6 / 1.9e-6 (scale 1, 2.5 GHz), 1.3e-5 / 2.8e-6 (scale 1,
15 GHz), 2.8e-5 / 1.0e-5 (scale 2, 15 GHz), TE / TM. With the same medium on both sides of the cut the fixture
reproduces the Nyström-backed wedge reference to 2.3e-7 / 4.0e-8, which checks the junction conventions.
This is weaker than the two-code references of sections 1–4.

**What Automatic does today.** Small jobs (both 2.5 GHz cases) stay on a first-order mesh pair because GHOST
judges them too small to repay higher-order quadrature. Larger jobs (all 15 GHz cases) use a second-order
candidate checked by a third-order solve, with local refinement of marked primitives.

Standard target, shipping Automatic, input graded with 0 / 4 / 8 layers (wall s, peak RSS MiB, worst-polarization error):

| Case | 0 layers (as shipped) | 4 layers | 8 layers |
|---|---|---|---|
| wedge 2.5 GHz | 1.4 s, 166, 3.1e-4 | 1.6 s, 172, 2.1e-4 | 1.9 s, 183, 1.5e-5 |
| wedge 15 GHz | 2.4 s, 278, 2.6e-4 | 4.2 s, 380, 5.5e-4 | 2.7 s, 297, 1.0e-4 |
| mixed, scale 1, 2.5 GHz | 2.1 s, 203, 1.6e-4 | 2.6 s, 219, 1.3e-4 | 3.8 s, 302, 4.4e-6 |
| mixed, scale 1, 15 GHz | 3.6 s, 409, 4.9e-4 | 6.9 s, 539, **1.3e-3** | 5.2 s, 504, 5.6e-5 |
| mixed, scale 2, 15 GHz | 12.2 s, 1,052, 1.8e-4 | 18.2 s, 1,300, 6.5e-4 | 9.9 s, 926, 9.2e-5 |

Grading is not monotonic through Automatic: four layers were slower and less accurate than none in every 15 GHz
case, once past 1e-3. Eight layers were 2–40 times more accurate at between 19% less and 84% more time.
At the Standard target the as-shipped run is fastest in four of five cases.

1e-4 target (`methods.TIGHT_POLICY`; shipping exposes nothing tighter than 1%):

| Case | Automatic, 0 layers | Automatic, 12 layers | My graded Dense ladder | Uniform third-order ladder |
|---|---|---|---|---|
| wedge 2.5 GHz | **refused**: first-order pair cannot certify | 2.5 s, 238, 7.5e-6 | 2.3 s, 191, 4.3e-6 | 5.2 s, 558, 2.3e-5 |
| wedge 15 GHz | 8.6 s, 707, 2.4e-5 | 7.0 s, 554, 2.5e-6 | 8.5 s, 462, 3.1e-6 | 236 s, 11,378, 2.6e-5 |
| mixed, scale 1, 2.5 GHz | 2.3 s, 203, **1.6e-4, certified** | **refused**: condition estimate 1.5e6 over the 1e6 gate | 3.6 s, 304, 4.0e-6 | 4.0 s, 403, 4.5e-5 |
| mixed, scale 1, 15 GHz | 29.4 s, 1,273, 2.8e-5 | 14.8 s, 1,038, 2.0e-6 | 14.4 s, 887, 4.6e-6 | 88.6 s, 6,356, 3.3e-5 |
| mixed, scale 2, 15 GHz | 51.5 s, 3,126, 7.0e-6 | 34.1 s, 2,118, 2.1e-6 | 48.7 s, 2,334, 4.1e-6 | 192 s, 3,129, 2.8e-5 (Compressed) |

Findings:

- **Shipping Automatic at a 1e-4 policy already removes most of the cost of the uniform ladder** on the larger
  jobs: 28 times faster and 16 times less memory on the wedge at 15 GHz.
- **Grading on top helps the larger jobs.** Twelve layers: 18%, 50% and 34% less time; 22%, 18% and 32% less
  memory; errors 3–14 times smaller. Eight layers certified but with errors of 5.6e-5 to 9.9e-5, barely inside
  the target.
- **Small jobs are the weak spot, with or without grading.** On the first-order path Automatic refused the wedge
  at 2.5 GHz, certified the mixed body at 1.6e-4 against a 1e-4 policy (its 1.5-fold refinement comparison
  under-reads the error there), and with twelve layers was stopped by its own conditioning gate.
- **Where uniform Dense no longer fits.** The uniform ladder on the scale-2 body ends at 22,480 unknowns. Dense
  at that size was not run: at three matrices' worth it projects to about 24 GiB, over this host's 15 GiB limit.
  Compressed did it in 192 s and 3.1 GiB. Graded Dense reached a seven times smaller error in 49 s and 2.3 GiB;
  graded Compressed in 75 s and 0.96 GiB; Automatic with twelve layers in 34 s and 2.1 GiB.
- Every job ran once, with two threads. Differences under about 20% between single runs are not established.

## Deviations from the plan

- The plan says the coating is 4–14 mm thick; the fixture's minimum gap is 7.1 mm.
- The TE resonance hazard was mispredicted (Neumann modes), and the outer-contour family was added after reading
  Codex's findings. Both are stated in section 2.
- The smooth cylinder is a 360-gon, not a 1,440-gon, because the prototype treats every vertex as a corner.
- The resonance scans in `results/resonance` used the prototype's own meshing; all later runs use mine. On the
  small cavity the two meshes differ little.
- The 360-angle check is the wedge at 2.5 GHz: its reference and the whole graded-mesh study use 360 angles.
- My first Nyström job timings charged study-only diagnostics (a singular-value decomposition and a second
  operator assembly). They are kept in `results/jobs_first_nystrom/`; the tables use the corrected reruns.
- Timings are single runs with two threads on a shared host.

## Reproduce

```bash
pip install triangle scikit-fem            # finite-element study only
export GRIM_ROOT=/path/to/checkout-of-0ebf027 OPENBLAS_NUM_THREADS=2
python study_reference.py                  # results/ref
python study_resonance.py results/resonance
python study_outer.py results/outer
python study_width.py
python study_hp.py results/hp
python study_fem.py results/fem && python study_fem_resonance.py
python study_nystrom.py results/nystrom
python reproduce_codex.py results/codex_controls
bash run_jobs.sh && python score_jobs.py   # one job at a time; the 15 GHz uniform ladder needs 12 GiB
python study_mixed_reference.py            # results/mixed_ref
bash run_jobs_auto.sh && python score_jobs_auto.py
```

Raw complex fields are in the `.npz` files beside each `rows.json`; per-run timings are in `rows.json`,
`results/jobs/*.json` and `results/jobs_summary.json`. `vendor/codex_coated.py` is Codex's solver, unmodified.
