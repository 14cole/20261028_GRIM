# Equivalent-source collocation for 2D coated and interacting scatterers

## Decision

Keep a research path for *explicit smooth geometry*. Confocal equivalent-source contours gave a useful result on exact lossy dielectric ellipses, including a slender 6:1 ellipse at 15 GHz. Keep Galerkin for general submitted line-segment geometry. The same equivalent-source representation lost accuracy on an asymmetric coated polygon and failed the held-out interface check even on a 128-sided faceted ellipse. Inferring smooth contours from an arbitrary vertex sequence changes the model.

These experiments extend the earlier single-dielectric MFS study with multiple interacting bodies, two-medium PEC-core coatings, two source-placement rules, a controlled smooth-versus-faceted experiment, a frequency and slenderness stress, and a locked four-geometry holdout. MFS denotes the method of fundamental solutions. The production tree used for all new Galerkin runs is main at 394f7826bd80e69c71cd0d749424bcf45331c0be. Research and evidence only.

## Equations and screening

In each constant material region the field is a finite sum of cylindrical waves H₀⁽²⁾(k|x−s|) from fictitious sources outside that region. An incident plane wave is added in exterior air. We enforce field and weighted normal-derivative continuity across each material interface, and the PEC Neumann condition for TE or Dirichlet condition for TM. With exp(+iωt), k = k₀ sqrt(εr μr); the derivative weight is 1/εr for TE or 1/μr for TM. Both polarizations and all 180 monostatic angles at 2° intervals use GHOST's physical convention. For exterior source weights a, the bare far field is −4i Σ a exp(+ik₀ d·s). No field normalization was fitted to a reference.

For generic fixtures, the source positions are radially scaled from the contour about an interior point. On an exact ellipse with semi-axes a,b we also test confocal source rings. Let c = sqrt(a²−b²), u₀ = atanh(b/a). An ellipse of coordinate u has semi-axes c cosh(u), c sinh(u). The exterior scattered field uses sources at (1−δ)u₀; the interior field uses (1+δ)u₀. Focal points are preserved. The unscaled homogeneous equations are enforced by least squares on a column-normalized matrix using SVD, discarding singular values below 1e−13 of the largest. The normalization makes field and derivative residuals dimensionless using the incident amplitude and k₀. Only exterior source weights enter the exterior far field.

A research comparison passes when the maximum complex far-field difference is at most 1e−3 of the reference peak for *each* channel and all held-out boundary mismatches are at most 1e−3 of the incident-field scale. The two tests measure different quantities. Held-out sampling uses a different angular shift and more points than fitting. On polygons it also approaches to 1e−5 of an edge length from corners. These finite checks are empirical diagnostics. Analytic local singular fields and quadrature safeguards in the general-purpose Galerkin solver are different mechanisms.

## Results

The main scan plus the higher-count slender follow-up contains 100 fresh-process, single-thread, two-polarization solves. Thirty-four passed both criteria. No held-out pass in this scan had a far field above the threshold. The dataset contains correlated perturbations and post-scan follow-ups, so this count supplies no reliability bound.

| Geometry | Tested | Far field within 1e−3 | Also passes held-out boundary check |
|---|---:|---:|---:|
| PEC + lossy dielectric disks, 10 mm gap, 5 GHz | 8 | 7 | 5 |
| Same pair, 0.25 mm gap | 8 | 6 | 2 |
| Circular PEC core + 15 mm lossy dielectric shell, 5 GHz | 8 | 6 | 5 |
| Same outer radius, 0.25 mm shell | 8 | 7 | 5 |
| Literal asymmetric coated polygon, 2.5 GHz | 8 | 0 | 0 |
| Exact rotated, translated 1.86:1 dielectric ellipse, 5 GHz | 6 | 5 | 2 |
| Its literal 64-chord version | 6 | 0 | 0 |
| Its literal 128-chord version | 6 | 2 | 0 |
| Exact 1.86:1 ellipse at 15 GHz | 18 | 10 | 8 |
| Exact 6:1 ellipse at 15 GHz, including six follow-ups | 24 | 9 | 7 |

- **Interacting bodies.** The PEC radius is 12 mm and the dielectric radius is 9 mm. The pair axis is rotated, the pair is translated, and the dielectric has εr = 3.2−0.14i and μr = 1.15−0.03i. At a 10 mm gap, 144 unknowns gave TE and TM discrepancies 9.46e−12 and 4.03e−11 against the independent cylindrical T-matrix (order 48), with maximum boundary mismatch 1.46e−5. At a 0.25 mm gap that same source count and placement left a 1.03e−2 boundary mismatch. Moving to 360 unknowns gave differences 2.62e−9 and 4.07e−14 against T-matrix order 64, with mismatch 6.17e−5. These tests cross-check the separate multipole implementation; the independent raw reference arrays are copied into refs/.
- **Thin coatings.** Circular core and annulus with 50 mm outer radius, εr = 2.6−0.12i and μr = 1.15−0.04i. Both a 15 mm and a 0.25 mm shell met the two criteria at 144 unknowns with δ = 0.30. The reference comes from an independent separated-variable solution validated against radial ODE integration in the prior coated study. The 0.25 mm shell is 1/240 of a free-space wavelength at 5 GHz. These cases retain perfectly concentric smooth interfaces.
- **Sharp coated polygon.** The literal ten-sided outer/eight-sided conducting core is asymmetric and eccentric. For the best tested radial source case (360 unknowns), TE error was about 13% of peak, TM 0.31% and the boundary mismatch 1.11. Shipping Standard Automatic on these same boundaries reported 0.0328% TE and 0.0280% TM against the fine P1 reference. The 64- versus 128-subdivisions-per-edge reference spread was at most 1.36e−5 of peak. Shipping took 1.63 s from input read through export / 117 MiB peak versus MFS 1.40 s / 118 MiB for its inaccurate field.
- **Smooth versus literal surfaces.** For the original ellipse at 5 GHz (semi-axes 27 and 14.5 mm, rotated 0.43 rad and off-center), smooth radial sources with 128 unknowns gave discrepancies of 2.95e−7 and 1.76e−7 against the smooth extrapolant; held-out mismatch 7.75e−4. On the actual 128 chords, 192 unknowns left a best discrepancy of 9.58e−4 TE and 2.93e−4 TM; the worst held-out mismatch was 5.27e−2. Shipping Standard on the same 128-chord geometry took 1.30 s / 113 MiB and differed from the P2 reference by 1.35e−5 / 9.04e−6. P2 and P3 references on this literal polygon agreed within 2.81e−6. Reinterpreting the 128-chord polygon as the exact design ellipse *by itself* shifts TE by 0.155% and TM by 0.256% of peak.
- **Higher frequency and slenderness.** At 15 GHz on the 1.86:1 ellipse, 48 sources per region (96 total), confocal δ = 0.55, gave discrepancy below 2.4e−7 and maximum held-out residual 4.65e−4 (0.102 s / 61 MiB). At 15 GHz on an 84 mm long, 6:1 dielectric ellipse (4.2 wavelengths across), all nine standard radial placements failed, with best field discrepancies 6.34% TE and 4.55% TM. The additional confocal δ = 0.85 test with 96 sources per region gave far fields within 2.2e−7 of the extrapolant and held-out residual 1.55e−4, 0.44 s / 75 MiB. Seven of 15 confocal tests passed versus zero of nine radial tests on the slender shape. These source-count and offset choices were investigated after seeing earlier results.
- **Reference precision.** For the exact smooth ellipses the independent reference uses fixed-order Galerkin on 128-, 256- and 512-sided inscribed polygons, comparing the last two second-order Richardson extrapolants. At 5 GHz their maximum change was 6.82e−7; at 15 GHz it was 3.77e−6 (ordinary ellipse) and 2.18e−6 (slender). Discrepancies below these levels demonstrate agreement within observed reference uncertainty. They cannot establish absolute physical accuracy of a few parts in 1e7. This is an empirical uncertainty measure; exact analytic references are available for the concentric circular shells.
- **Conditioning.** Increasing offset or source count can greatly increase the column-normalized condition number while improving fields. The narrow-gap 360-unknown cases at offsets 0.12 and 0.30 passed, at condition numbers around 3e5 and 3e11. On the 15 GHz ordinary ellipse many inaccurate low-order fits had condition numbers below 1e4. Neither this representation's raw condition number nor its fitted residual is a general accuracy policy. Held-out checks were charged to all MFS times.

## Locked four-geometry follow-up

After identifying the benefit of confocal placement, we wrote HOLDOUT_PLAN.md before running four new ellipses (SHA-256 87ef56ec8f411fc84109d0ce76f66ac7b6377ca792299cdc7857cc28bb96fa12). The candidate uses δ = 0.75 and a fixed size rule: N is the next multiple of 16 above or equal to max(32, 16+2.5|k_internal|a, 12/(0.75u₀)). It fits 2N points per contour and tests 3N disjoint points. Each job has 2N source unknowns per polarization. Publish once only when every held-out mismatch is at most 1e−3. There is no retry. At the 1e−3 far-field target, four of four published and all four met the independent reference check. This test was designed and executed by the same investigator after the source-placement scan. It is prospective evidence on four single ellipses; it supplies no general error guarantee.

| Case | Axes ratio / GHz | Total source unknowns | Max far-field discrepancy vs extrapolant | Worst reference spread | Held-out mismatch | Fresh process s / peak MiB |
|---|---|---:|---:|---:|---:|---:|
| w1 | 1.48 / 3.8 | 64 | 2e-07 | 1.62e-06 | 1.59e-06 | 0.574 / 58.0 |
| w2 | 4.27 / 11 | 160 | 9.18e-07 | 9.87e-06 | 0.000919 | 0.706 / 69.6 |
| w3 | 1.28 / 14.2 | 160 | 2.3e-06 | 3.48e-05 | 1.87e-10 | 0.596 / 69.4 |
| w4 | 8.00 / 8 | 256 | 8.49e-08 | 6.44e-07 | 3.51e-05 | 1.296 / 86.4 |

The low-loss 14.2 GHz case had εr = 5.2−1e−5i. We did not deliberately tune it to a known resonance. The 4.27:1 case at 11 GHz nearly refused, with a 9.19e−4 held-out mismatch. All four reference spreads were below 0.2 times the target. A wider scan over exact resonance and arbitrary shape remains open.

## Cost and eligibility

For the 5 GHz exact-design ellipse, the 128-source MFS and GHOST using a 256-sided inscribed polygon/P2 both reached the 1e−3 far-field comparison against the smooth reference. The latter's discrepancy was 3.87e−4 TE and 6.41e−4 TM. We ran three new repetitions of each at fixed settings selected from the scan. MFS received the exact analytic curve and exported a research NPZ with both fields and validation residuals. GHOST read the literal .geo, ran its public specified-mesh solver, and wrote its regular .grim plus a small comparison NPZ. Both costs include all angles and both polarizations. Startup is measured by a fresh parent/child timer, peak RSS uses Linux getrusage. Hardware contention and differing startup/import and output paths matter.

| Median of 3 | In-process computation through output | Fresh process launch through exit (range) | Fresh process peak RSS |
|---|---:|---:|---:|
| MFS on the exact smooth ellipse | 0.204 s | 0.669 s (0.570–0.897 s) | 64.7 MiB |
| GHOST on 256 inscribed chords/P2 | 3.041 s | 3.800 s (2.682–4.164 s) | 137.9 MiB |

The *fixed-setting, smooth-model* end-to-end ratio was 5.7× with a 53% lower process peak. This measures a possible specialized curve path under an externally known design shape. Costs exclude discovering that curve from arbitrary input, selecting the passing settings in the scan, stepwise Galerkin certification, the production GUI and a physical desktop. On the **same 128-chord input**, the six MFS jobs took up to several seconds and none passed both acceptance checks. The reference-policy holdout charged the actual one-shot cost for every candidate; each returned a result on its first try. No persistent solve cache or training set is involved.

A defensible next test for confocal MFS would start from declared CAD ellipse primitives, independently test tightly spaced multiple ellipses/layers and scan genuine low-loss resonances at withheld frequencies. A comparison to a purpose-built elliptic modal/T-matrix solver on the same analytic curve could show that equivalent sources are an unnecessary intermediate. If exact elliptic contours are rare in user workloads, the optimization has low payoff despite these numbers. Handling arbitrary smooth curves requires a source placement rule based on that curve's continuation domain, and a separate reliability study. A line-only file stays a line-only model. No other groups' UI or backends were changed. Windows and the physical 32 GiB machine were not tested here.

## Files and reproduction

Use the Linux dependencies pinned by 394f782 and its checkout as ROOT. Commands below run from this directory and create or replace the result sets. All scripts select one numerical thread. fixtures/asymmetric.json is the literal prior test boundary; fixtures/asymmetric_auto.geo is its public input. ellipse_spec.py and holdout_cases.py specify the smooth fixtures. All corresponding shipping .geo, .grim, field NPZ, process timings and memory data are retained. Each MFS NPZ has both raw complex fields and the per-angle maximum held-out mismatches. summary.json contains the per-case scan, condition values and comparisons. The fit and independent check matrices deliberately use different points. refs/coated_reference.py is the previously ODE-validated circular annulus reference; refs/asymmetric_s64.npz and asymmetric_s128.npz are archived GHOST fixed-edge fields. The paired T-matrix arrays were copied from the sibling multipole runs (ordinary-5-l48.npz, close-5-l64.npz). verify.py independently recomputes array comparisons and validates saved metrics.

```sh
export PYTHON=/path/to/release-venv/bin/python
export ROOT=/path/to/394f782
./run_suite.sh
./run_controls.sh "$ROOT"
./run_stress.sh "$ROOT"
./run_slender_followup.sh
./run_repeats.sh "$ROOT"
./run_holdout.sh "$ROOT"
"$PYTHON" summarize.py
"$PYTHON" verify.py
```

Relevant theory on MFS stability and its dependence on singularity and source locations is presented by Barnett and Betcke. The tests here extend to exterior dielectric transmission, interfaces, multiple bodies and two polarizations; the numerical placement rule and acceptance outcomes above are measurements. [Barnett and Betcke, J. Comput. Phys. 227 (2008)](https://doi.org/10.1016/j.jcp.2008.04.008)
